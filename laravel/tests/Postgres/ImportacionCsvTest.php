<?php

namespace Tests\Postgres;

use App\Auth\ProveedorCertificados;
use App\Datos\CargadorDatasetT02;
use App\Datos\DatasetT02;
use App\Datos\ImportadorObservaciones;
use App\Models\Indicador;
use App\Models\Localidad;
use App\Models\Observacion;
use App\Models\Usuario;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\DB;
use Illuminate\Testing\TestResponse;
use Tests\Support\DatosT02 as D;
use Tests\Support\FirebaseSimulado as F;

/** POST /api/v1/admin/importaciones/observaciones en PostgreSQL desechable con tokens simulados. */
class ImportacionCsvTest extends PostgresTestCase
{
    use RefreshDatabase;

    private const URL = '/api/v1/admin/importaciones/observaciones';

    private const ENC = 'clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente';

    private string $nombre;

    private string $unidad;

    protected function setUp(): void
    {
        parent::setUp();
        config(['services.firebase.project_id' => F::PROYECTO]);
        $this->app->instance(ProveedorCertificados::class, new F);
        app(CargadorDatasetT02::class)->cargar(DatasetT02::leer(D::catalogo(), D::coordenadas()));
        foreach (['uid-consulta' => 'consulta', 'uid-admin' => 'administrador'] as $uid => $rol) {
            $u = new Usuario(['firebase_uid' => $uid, 'nombre' => 'Persona de prueba', 'correo' => "{$uid}@ejemplo.test"]);
            $u->rol = $rol;
            $u->save();
        }
        $this->nombre = Localidad::firstWhere('clave_oficial', '110070001')->nombre;
        $this->unidad = Indicador::firstWhere('clave', 'POBTOT')->unidad;
    }

    private function fila(int $periodo, string $valor = '5', string $estado = 'DISPONIBLE', string $clave = '110070001', ?string $nombre = null): string
    {
        $q = fn ($s) => '"'.str_replace('"', '""', $s).'"';

        return implode(',', [$clave, $q($nombre ?? $this->nombre), 'POBTOT', $periodo, $q($this->unidad), $valor, $estado, 'INEGI_CENSO_2020']);
    }

    private function csv(array $filas, string $fin = "\n"): string
    {
        return implode($fin, array_merge([self::ENC], $filas)).$fin;
    }

    private function subir(string $contenido, string $uid = 'uid-admin', string $mime = 'text/csv', string $campo = 'archivo', array $enc = []): TestResponse
    {
        $ruta = tempnam(sys_get_temp_dir(), 'csv');
        file_put_contents($ruta, $contenido);
        $archivo = new UploadedFile($ruta, 'lote.csv', $mime, null, true);
        $h = $enc + ['Content-Type' => 'multipart/form-data; boundary=prueba', 'Accept' => 'application/json'];
        if ($uid !== '') {
            $h['Authorization'] = 'Bearer '.F::token(['sub' => $uid]);
        }

        return $this->call('POST', self::URL, [], [], [$campo => $archivo], $this->transformHeadersToServerVars($h));
    }

    private function codigos(TestResponse $r): array
    {
        return array_column($r->json('details'), 'codigo');
    }

    private function sinEscrituras(callable $f): void
    {
        $antes = [Observacion::count(), md5(json_encode(DB::select('select * from observaciones order by id')))];
        $f();
        $this->assertSame($antes, [Observacion::count(), md5(json_encode(DB::select('select * from observaciones order by id')))]);
    }

    public function test_401_403_antes_de_leer_y_sin_escrituras(): void
    {
        $csv = $this->csv([$this->fila(2010)]);
        $this->sinEscrituras(function () use ($csv) {
            $this->subir($csv, '')->assertStatus(401)->assertJson(['error' => 'AUTH_REQUIRED']);
            $this->subir($csv, 'uid-sin-registro')->assertStatus(403);
            $this->subir($csv, 'uid-consulta')->assertStatus(403)->assertJson(['error' => 'FORBIDDEN']);
            $this->subir('PK'."\x03\x04basura", '')->assertStatus(401);
            // El límite de cuerpo va antes de la autenticación.
            $this->subir($csv, '', enc: ['Content-Length' => '2113537'])->assertStatus(413)->assertJson(['error' => 'PAYLOAD_TOO_LARGE']);
            $this->subir($csv, 'uid-admin', enc: ['Transfer-Encoding' => 'chunked'])->assertStatus(411);
        });
    }

    public function test_lote_valido_se_inserta_completo_y_se_lee(): void
    {
        $csv = "\u{FEFF}".$this->csv([$this->fila(2010, '0'), '', $this->fila(2011, (string) PHP_INT_MAX), $this->fila(2012, '7', clave: '110070102', nombre: Localidad::firstWhere('clave_oficial', '110070102')->nombre)], "\r\n");
        $this->subir($csv)->assertStatus(201)->assertExactJson(['insertadas' => 3]);
        $o = Observacion::where('periodo', 2010)->first();
        $this->assertSame([0, 'DISPONIBLE', null], [$o->valor, $o->estado, $o->nota], 'cero es dato; sin nota');
        $this->assertSame(PHP_INT_MAX, Observacion::where('periodo', 2011)->first()->valor);
        $this->getJson('/api/v1/localidades/110070001?periodo=2010', ['Authorization' => 'Bearer '.F::token(['sub' => 'uid-consulta'])])
            ->assertOk()->assertJsonPath('observaciones.0.valor', 0);
        $this->get('/api/v1/fichas/localidades/110070001/pdf?periodo=2010', ['Authorization' => 'Bearer '.F::token(['sub' => 'uid-consulta'])])->assertOk();
    }

    public function test_un_error_rechaza_todo_el_lote(): void
    {
        $this->sinEscrituras(function () {
            $filas = [$this->fila(2010), $this->fila(2011, '-3'), $this->fila(2012)];
            $r = $this->subir($this->csv($filas))->assertStatus(422)->assertJson(['error' => 'VALIDATION_ERROR']);
            $this->assertSame([['fila' => 3, 'columna' => 'valor', 'codigo' => 'VALOR_INVALIDO']], array_map(fn ($e) => array_intersect_key($e, array_flip(['fila', 'columna', 'codigo'])), $r->json('details')));
            $this->assertStringContainsString('no se guardó ninguna fila', $r->json('message'));
        });
    }

    public function test_codigos_de_error_por_fila(): void
    {
        $casos = [
            'CLAVE_INVALIDA' => $this->fila(2010, clave: '11007001'),
            'LOCALIDAD_INEXISTENTE' => $this->fila(2010, clave: '119999999'),
            'NOMBRE_NO_COINCIDE' => $this->fila(2010, nombre: 'Otro nombre'),
            'PERIODO_INVALIDO' => $this->fila(1899),
            'ESTADO_INVALIDO' => $this->fila(2010, estado: 'OTRO'),
            'NOTA_REQUERIDA' => $this->fila(2010, '', 'SIN_DATO'),
            'ESTADO_VALOR_INCONSISTENTE' => $this->fila(2010, ''),
            'VALOR_INVALIDO' => $this->fila(2010, '9223372036854775808'),
            'COLUMNAS_INCORRECTAS' => '110070001,x',
        ];
        foreach ($casos as $codigo => $fila) {
            $this->sinEscrituras(fn () => $this->assertContains($codigo, $this->codigos($this->subir($this->csv([$fila]))->assertStatus(422)), $codigo));
        }
        foreach (['1,000', '1.5', ' 5', '0x10', '١٢'] as $v) {
            $this->assertContains('VALOR_INVALIDO', $this->codigos($this->subir($this->csv([str_replace(',5,', ','.(str_contains($v, ',') ? '"'.$v.'"' : $v).',', $this->fila(2010))]))->assertStatus(422)), $v);
        }
        $r = $this->subir($this->csv([$this->fila(2010), $this->fila(2010)]))->assertStatus(422);
        $this->assertSame(['DUPLICADO_EN_ARCHIVO'], $this->codigos($r));
        $this->assertSame(3, $r->json('details.0.fila'));
        $this->assertSame(['DUPLICADO_EN_BD'], $this->codigos($this->subir($this->csv([$this->fila(2020)]))->assertStatus(422)));
    }

    public function test_estructura_codificacion_y_csv_malformado(): void
    {
        $this->sinEscrituras(function () {
            $this->assertSame(['ENCABEZADO_INVALIDO'], $this->codigos($this->subir("a,b\n".$this->fila(2010))->assertStatus(422)));
            $this->assertSame(['ENCABEZADO_INVALIDO'], $this->codigos($this->subir('')->assertStatus(422)));
            $this->assertSame(['ARCHIVO_SIN_FILAS'], $this->codigos($this->subir(self::ENC."\n\n")->assertStatus(422)));
            $this->assertSame(['CODIFICACION_INVALIDA'], $this->codigos($this->subir(self::ENC."\n\xff\xfe")->assertStatus(422)));
            $this->assertSame(['CSV_MALFORMADO'], $this->codigos($this->subir(self::ENC."\n\"abc\"x,1\n")->assertStatus(422)));
            $this->assertSame(['CSV_MALFORMADO'], $this->codigos($this->subir(self::ENC."\n\"sin cerrar\n")->assertStatus(422)));
        });
        // Comillas y saltos dentro de campos: la línea reportada es la de inicio del registro.
        $r = $this->subir($this->csv(['"110070001","con, coma y ""comillas""'."\n".'en dos líneas",POBTOT,2010,x,1,DISPONIBLE,INEGI_CENSO_2020', $this->fila(2011, '-1')]))->assertStatus(422);
        $this->assertSame([2, 4], array_values(array_unique(array_column($r->json('details'), 'fila'))));
    }

    public function test_limites_provisionales_filas_errores_y_tamano(): void
    {
        $filas = array_map(fn ($i) => $this->fila(1900 + ($i % 201), '-1'), range(1, 150));
        $r = $this->subir($this->csv($filas))->assertStatus(422);
        $this->assertCount(100, $r->json('details'));
        $this->assertStringContainsString('Se muestran 100 de 150 errores.', $r->json('message'));

        $muchas = str_repeat("1,2,3,4,5,6,7,8\n", 20001);
        $this->assertSame(['DEMASIADAS_FILAS'], $this->codigos($this->subir(self::ENC."\n".$muchas)->assertStatus(422)));

        $grande = $this->csv([$this->fila(2010)]);
        $grande .= str_repeat("\n", ImportadorObservaciones::MAX_BYTES - strlen($grande));
        $this->assertSame(ImportadorObservaciones::MAX_BYTES, strlen($grande));
        $this->subir($grande)->assertStatus(201)->assertJson(['insertadas' => 1]);
        $this->subir($grande."\n")->assertStatus(413)->assertJson(['error' => 'FILE_TOO_LARGE']);
    }

    public function test_archivo_no_csv_o_mal_enviado_415(): void
    {
        $this->sinEscrituras(function () {
            foreach (["PK\x03\x04".str_repeat('z', 50), "PK\x05\x06", "\x1f\x8b\x08\x00", self::ENC."\n\0"] as $c) {
                $this->subir($c)->assertStatus(415)->assertJson(['error' => 'UNSUPPORTED_MEDIA_TYPE']);
            }
            $this->subir($this->csv([$this->fila(2010)]), mime: 'application/zip')->assertStatus(415);
            $this->subir($this->csv([$this->fila(2010)]), campo: 'otro')->assertStatus(415);
            $this->postJson(self::URL, ['archivo' => 'x'], ['Authorization' => 'Bearer '.F::token(['sub' => 'uid-admin'])])->assertStatus(415);
        });
    }

    public function test_colision_concurrente_revierte_todo_con_409(): void
    {
        // Otra solicitud guarda una de las filas entre la validación y el INSERT: el UNIQUE lo detecta.
        $this->app->instance(ImportadorObservaciones::class, new class extends ImportadorObservaciones
        {
            protected function existentes(array $obs): array
            {
                DB::table('observaciones')->insert($obs[1]);

                return [];
            }
        });
        $antes = Observacion::count();
        $r = $this->subir($this->csv([$this->fila(2010), $this->fila(2011), $this->fila(2012)]))->assertStatus(409)->assertJson(['error' => 'CONFLICT']);
        $this->assertDoesNotMatchRegularExpression('/SQLSTATE|insert|constraint|pgsql/i', $r->getContent());
        $this->assertSame($antes, Observacion::count(), 'ni la fila concurrente simulada ni el lote quedan: misma transacción revertida');
    }
}
