<?php

namespace Tests\Postgres;

use App\Auth\ProveedorCertificados;
use App\Models\Fuente;
use App\Models\Indicador;
use App\Models\Localidad;
use App\Models\Observacion;
use App\Models\Usuario;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\DB;
use Tests\Support\FirebaseSimulado as F;

class LoteA2Test extends PostgresTestCase
{
    use RefreshDatabase;

    private string $lote;

    protected function setUp(): void
    {
        $lote = getenv('TOPWEB_A2_LOTE_DIR');
        if (! is_string($lote) || $lote === '') {
            $this->markTestSkipped('Monte un lote A2 en solo lectura y defina TOPWEB_A2_LOTE_DIR.');
        }
        if (! is_dir($lote)) {
            $this->fail('TOPWEB_A2_LOTE_DIR está definida, pero no apunta a una carpeta de lote existente.');
        }
        if (
            getenv('TOPWEB_PRUEBAS_PG') !== '1'
            || getenv('DB_CONNECTION') !== 'pgsql'
            || getenv('DB_HOST') !== 'db-pruebas'
            || getenv('DB_DATABASE') !== 'consulta_pruebas'
            || (getenv('DB_URL') !== false && getenv('DB_URL') !== '')
        ) {
            $this->fail('LoteA2Test exige exclusivamente la base PostgreSQL efímera db-pruebas/consulta_pruebas, sin DB_URL.');
        }

        $this->lote = rtrim($lote, DIRECTORY_SEPARATOR);
        parent::setUp();

        config(['services.firebase.project_id' => F::PROYECTO]);
        $this->app->instance(ProveedorCertificados::class, new F);
        $usuario = new Usuario([
            'firebase_uid' => 'uid-admin-a2',
            'nombre' => 'Administración de prueba',
            'correo' => 'admin-a2@ejemplo.test',
        ]);
        $usuario->rol = Usuario::ROL_ADMINISTRADOR;
        $usuario->save();
    }

    public function test_manifiesto_y_archivos_coinciden_con_t02_versionado(): void
    {
        $catalogo = $this->archivoLote('catalogo-20-localidades.csv');
        $coordenadas = $this->archivoLote('coordenadas-20-localidades.csv');
        $zip = $this->archivoLote('source/iter_11_cpv2020_csv.zip');
        $manifestPath = $this->archivoLote('manifest.json');
        $manifest = json_decode(file_get_contents($manifestPath), true, flags: JSON_THROW_ON_ERROR);

        $this->assertSame(
            'd8e060db9a11d7cdf78a761bfd7732c8b7643d592b0a885919baef7a7de2179c',
            $manifest['source_sha256']
        );
        $this->assertSame($manifest['source_sha256'], hash_file('sha256', $zip));
        $this->assertArrayNotHasKey('sha256', $manifest['zip_members']);
        $this->assertCount(3, $manifest['zip_members']);
        $this->assertSame('copied_from_versioned_t02', $manifest['outputs'][0]['origin']);
        $this->assertSame('derived_from_iter_zip', $manifest['outputs'][1]['origin']);
        $this->assertSame(hash_file('sha256', $catalogo), $manifest['outputs'][0]['sha256']);
        $this->assertSame(hash_file('sha256', $coordenadas), $manifest['outputs'][1]['sha256']);
        $this->assertSame(60, $manifest['outputs'][0]['rows']);
        $this->assertSame(20, $manifest['outputs'][1]['rows']);
        $this->assertContains($manifest['git_dirty'], [true, false, null]);
        $this->assertTrue($manifest['git_revision'] === 'UNKNOWN' || preg_match('/^[a-f0-9]{40}$/', $manifest['git_revision']) === 1);

        $versionados = getenv('TOPWEB_DATASET_DIR') ?: base_path('../docs/semana-1');
        $this->assertSame(
            file_get_contents($versionados.'/catalogo-20-localidades.csv'),
            file_get_contents($catalogo),
            'A2 debe copiar T02 sin modificar las observaciones.'
        );
        $this->assertSame(
            file_get_contents($versionados.'/coordenadas-20-localidades.csv'),
            file_get_contents($coordenadas),
            'Las coordenadas derivadas deben coincidir con las coordenadas revisadas.'
        );
    }

    public function test_carga_lote_a2_es_idempotente_y_conserva_conteos_y_coordenadas(): void
    {
        $this->assertSame(0, $this->cargarLote());
        $this->assertSame(['fuentes' => 2, 'indicadores' => 3, 'localidades' => 20, 'observaciones' => 60], $this->conteos());

        $celaya = Localidad::firstWhere('clave_oficial', '110070001');
        $this->assertSame(['20.5215239', '-100.8135731'], [$celaya->latitud, $celaya->longitud]);

        $this->assertSame(0, $this->cargarLote());
        $this->assertStringContainsString('sin cambio: {"fuentes":2,"indicadores":3,"localidades":20,"observaciones":60}', Artisan::output());
        $this->assertSame(['fuentes' => 2, 'indicadores' => 3, 'localidades' => 20, 'observaciones' => 60], $this->conteos());
    }

    public function test_archivo_con_fila_duplicada_se_rechaza_sin_escritura_parcial(): void
    {
        $this->assertSame(0, $this->cargarLote());
        $antes = $this->conteos();
        $catalogo = $this->archivoLote('catalogo-20-localidades.csv');
        $lineas = file($catalogo, FILE_IGNORE_NEW_LINES);
        $duplicado = tempnam(sys_get_temp_dir(), 'a2-duplicado-');
        file_put_contents($duplicado, implode("\n", [...$lineas, end($lineas)])."\n");

        try {
            $resultado = Artisan::call('datos:cargar-t02', [
                '--catalogo' => $duplicado,
                '--coordenadas' => $this->archivoLote('coordenadas-20-localidades.csv'),
                '--permitir-host-remoto' => true,
            ]);
            $this->assertSame(2, $resultado);
            $this->assertStringContainsString('duplicado', Artisan::output());
            $this->assertSame($antes, $this->conteos());
        } finally {
            unlink($duplicado);
        }
    }

    public function test_csv_de_coordenadas_en_catalogo_de_observaciones_se_rechaza(): void
    {
        $resultado = Artisan::call('datos:cargar-t02', [
            '--catalogo' => $this->archivoLote('coordenadas-20-localidades.csv'),
            '--coordenadas' => $this->archivoLote('coordenadas-20-localidades.csv'),
            '--permitir-host-remoto' => true,
        ]);

        $this->assertSame(2, $resultado);
        $this->assertStringContainsString('encabezado inválido', Artisan::output());
        $this->assertSame(['fuentes' => 0, 'indicadores' => 0, 'localidades' => 0, 'observaciones' => 0], $this->conteos());
    }

    public function test_importador_admin_rechaza_coordenadas_y_duplicados_sin_modificar_observaciones(): void
    {
        $this->assertSame(0, $this->cargarLote());
        $antes = $this->snapshotObservaciones();

        $coordenadas = $this->enviarCsv($this->archivoLote('coordenadas-20-localidades.csv'));
        $coordenadas->assertUnprocessable()->assertJsonPath('details.0.codigo', 'ENCABEZADO_INVALIDO');
        $this->assertSame($antes, $this->snapshotObservaciones());

        $localidad = Localidad::firstWhere('clave_oficial', '110070001');
        $indicador = Indicador::firstWhere('clave', 'POBTOT');
        $fuente = Fuente::firstWhere('codigo', 'INEGI_CENSO_2020');
        $filaNueva = $this->filaImportacion(
            $localidad->clave_oficial,
            $localidad->nombre,
            $indicador->clave,
            2010,
            $indicador->unidad,
            5,
            'DISPONIBLE',
            $fuente->codigo
        );
        $duplicadoEnArchivo = $this->subirCsv("{$filaNueva}\n{$filaNueva}\n");
        $duplicadoEnArchivo->assertUnprocessable()->assertJsonPath('details.0.codigo', 'DUPLICADO_EN_ARCHIVO');
        $this->assertSame($antes, $this->snapshotObservaciones());

        $existente = Observacion::query()->where('periodo', 2020)->firstOrFail();
        $filaExistente = $this->filaImportacion(
            $existente->localidad->clave_oficial,
            $existente->localidad->nombre,
            $existente->indicador->clave,
            $existente->periodo,
            $existente->indicador->unidad,
            $existente->valor,
            $existente->estado,
            $existente->fuente->codigo
        );
        $duplicadoEnBase = $this->subirCsv("{$filaExistente}\n");
        $duplicadoEnBase->assertUnprocessable()->assertJsonPath('details.0.codigo', 'DUPLICADO_EN_BD');
        $this->assertSame($antes, $this->snapshotObservaciones());
    }

    private function cargarLote(): int
    {
        return Artisan::call('datos:cargar-t02', [
            '--catalogo' => $this->archivoLote('catalogo-20-localidades.csv'),
            '--coordenadas' => $this->archivoLote('coordenadas-20-localidades.csv'),
            // En la suite aislada, db-pruebas es el host de PostgreSQL efímero.
            '--permitir-host-remoto' => true,
        ]);
    }

    private function archivoLote(string $relative): string
    {
        $path = $this->lote.'/'.$relative;
        $this->assertFileExists($path);

        return $path;
    }

    private function enviarCsv(string $path): \Illuminate\Testing\TestResponse
    {
        $archivo = new UploadedFile($path, basename($path), 'text/csv', null, true);

        return $this->call(
            'POST',
            '/api/v1/admin/importaciones/observaciones',
            [],
            [],
            ['archivo' => $archivo],
            $this->transformHeadersToServerVars([
                'Authorization' => 'Bearer '.F::token(['sub' => 'uid-admin-a2']),
                'Content-Type' => 'multipart/form-data; boundary=prueba',
                'Accept' => 'application/json',
            ])
        );
    }

    private function subirCsv(string $contenido): \Illuminate\Testing\TestResponse
    {
        $path = tempnam(sys_get_temp_dir(), 'a2-admin-');
        file_put_contents($path, "clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente\n".$contenido);
        try {
            return $this->enviarCsv($path);
        } finally {
            if (is_file($path)) {
                unlink($path);
            }
        }
    }

    private function filaImportacion(string ...$valores): string
    {
        return implode(',', array_map(
            fn (string $valor) => '"'.str_replace('"', '""', $valor).'"',
            $valores
        ));
    }

    private function snapshotObservaciones(): string
    {
        return md5(json_encode(DB::table('observaciones')->orderBy('id')->get()));
    }

    private function conteos(): array
    {
        return [
            'fuentes' => Fuente::count(),
            'indicadores' => Indicador::count(),
            'localidades' => Localidad::count(),
            'observaciones' => Observacion::count(),
        ];
    }
}
