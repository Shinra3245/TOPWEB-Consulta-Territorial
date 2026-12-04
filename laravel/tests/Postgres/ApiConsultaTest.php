<?php

namespace Tests\Postgres;

use App\Auth\ProveedorCertificados;
use App\Datos\CargadorDatasetT02;
use App\Datos\DatasetT02;
use App\Models\Indicador;
use App\Models\Localidad;
use App\Models\Observacion;
use App\Models\Usuario;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Str;
use PHPUnit\Framework\Attributes\DataProvider;
use Tests\Support\DatosT02 as D;
use Tests\Support\FirebaseSimulado as F;

/** API de lectura con el dataset T02 en PostgreSQL desechable y tokens simulados. */
class ApiConsultaTest extends PostgresTestCase
{
    use RefreshDatabase;

    /** Claves exactas de los esquemas Pydantic de la API FastAPI previa (contrato /api/v1). */
    private const LOCALIDAD = ['clave_oficial', 'nombre', 'municipio', 'latitud', 'longitud', 'id'];

    private const FUENTE = ['codigo', 'institucion', 'titulo', 'enlace', 'edicion', 'fecha_consulta'];

    private const INDICADOR = ['clave', 'descripcion', 'unidad', 'universo'];

    private const OBSERVACION = ['indicador', 'unidad', 'periodo', 'valor', 'estado', 'fuente', 'universo', 'nota'];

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
    }

    private function como(string $uid = 'uid-consulta'): array
    {
        return ['Authorization' => 'Bearer '.F::token(['sub' => $uid])];
    }

    public static function rutas(): array
    {
        return [
            ['/api/v1/localidades'], ['/api/v1/fuentes'], ['/api/v1/indicadores'],
            ['/api/v1/localidades/110070001?periodo=2020'],
            ['/api/v1/comparaciones?localidad_a=110070001&localidad_b=110070102&periodo=2020'],
        ];
    }

    #[DataProvider('rutas')]
    public function test_autorizacion_401_403_y_ambos_roles(string $ruta): void
    {
        $this->getJson($ruta)->assertStatus(401)->assertJson(['error' => 'AUTH_REQUIRED']);
        $this->getJson($ruta, ['Authorization' => 'Bearer '.F::token(['aud' => 'otro'])])->assertStatus(401)->assertJson(['error' => 'AUTH_INVALID']);
        $this->getJson($ruta, $this->como('uid-sin-registro'))->assertStatus(403)->assertJson(['error' => 'FORBIDDEN']);
        $this->getJson($ruta, $this->como('uid-consulta'))->assertOk();
        $this->getJson($ruta, $this->como('uid-admin'))->assertOk();
    }

    public function test_validacion_previa_exige_identidad(): void
    {
        // Sin token, un parámetro inválido sigue respondiendo 401 (no revela validación).
        $this->getJson('/api/v1/localidades/abc')->assertStatus(401);
    }

    public function test_catalogo_20_localidades_forma_y_orden(): void
    {
        $r = $this->getJson('/api/v1/localidades', $this->como())->assertOk()->json('localidades');
        $this->assertCount(20, $r);
        $this->assertSame(self::LOCALIDAD, array_keys($r[0]));
        $orden = array_map(fn ($l) => [mb_strtolower(Str::ascii($l['nombre'])), $l['clave_oficial']], $r);
        $ordenado = $orden;
        sort($ordenado);
        $this->assertSame($ordenado, $orden);
        $celaya = collect($r)->firstWhere('clave_oficial', '110070001');
        $this->assertSame(['Celaya', 'Celaya', 20.5215239, -100.8135731], [$celaya['nombre'], $celaya['municipio'], $celaya['latitud'], $celaya['longitud']]);
        $this->assertIsString($celaya['clave_oficial']);
    }

    public function test_busqueda_sin_mayusculas_ni_acentos_y_por_clave(): void
    {
        $nombres = fn ($q) => array_column($this->getJson('/api/v1/localidades?q='.urlencode($q), $this->como())->assertOk()->json('localidades'), 'clave_oficial');
        $this->assertContains('110070001', $nombres('CÉLAYA'));
        $this->assertSame(['110070102'], $nombres('110070102'));
        $this->assertSame([], $nombres('zzzz-no-existe'));
        $this->getJson('/api/v1/localidades?q=', $this->como())->assertStatus(422)->assertJson(['error' => 'VALIDATION_ERROR']);
        $this->getJson('/api/v1/localidades?q='.str_repeat('a', 101), $this->como())->assertStatus(422);
        $this->getJson('/api/v1/localidades?q[]=x', $this->como())->assertStatus(422);
    }

    public function test_coordenadas_nulas_en_par_sin_inventar(): void
    {
        Localidad::where('clave_oficial', '110070102')->update(['latitud' => null, 'longitud' => null]);
        $l = collect($this->getJson('/api/v1/localidades', $this->como())->json('localidades'))->firstWhere('clave_oficial', '110070102');
        $this->assertSame([null, null], [$l['latitud'], $l['longitud']]);
    }

    public function test_fuentes_e_indicadores(): void
    {
        $f = $this->getJson('/api/v1/fuentes', $this->como())->assertOk()->json('fuentes');
        $this->assertSame(['INEGI_CENSO_2020', 'INEGI_ITER_2020_GUANAJUATO'], array_column($f, 'codigo'));
        $this->assertSame(self::FUENTE, array_keys($f[0]));
        $this->assertSame('2026-11-23', $f[0]['fecha_consulta']);

        $i = $this->getJson('/api/v1/indicadores', $this->como())->assertOk()->json('indicadores');
        $this->assertSame(['POBTOT', 'VIVPAR_HAB', 'VPH_C_ELEC'], array_column($i, 'clave'));
        $this->assertSame(self::INDICADOR, array_keys($i[0]));
        $this->assertSame(DatasetT02::INDICADORES['POBTOT']['universo'], $i[0]['universo']);
    }

    public function test_detalle_con_fuente_unidad_universo_y_periodo(): void
    {
        $r = $this->getJson('/api/v1/localidades/110070001?periodo=2020', $this->como())->assertOk()->json();
        $this->assertSame(['periodo', 'localidad', 'observaciones', 'fuentes'], array_keys($r));
        $this->assertSame(2020, $r['periodo']);
        $this->assertSame(['POBTOT', 'VIVPAR_HAB', 'VPH_C_ELEC'], array_column($r['observaciones'], 'indicador'));
        $pob = $r['observaciones'][0];
        $this->assertSame(self::OBSERVACION, array_keys($pob));
        $this->assertSame(['persona', 2020, 378143, 'DISPONIBLE', 'INEGI_CENSO_2020', null], [$pob['unidad'], $pob['periodo'], $pob['valor'], $pob['estado'], $pob['fuente'], $pob['nota']]);
        $this->assertSame(DatasetT02::INDICADORES['POBTOT']['universo'], $pob['universo']);
        $this->assertSame(['INEGI_CENSO_2020'], array_column($r['fuentes'], 'codigo'), 'Solo las fuentes citadas');
    }

    public function test_detalle_errores_404_y_422(): void
    {
        $h = $this->como();
        $this->getJson('/api/v1/localidades/110070001', $h)->assertStatus(422)->assertJsonPath('error', 'VALIDATION_ERROR')->assertJsonStructure(['details']);
        foreach (['abc', '11007000', '1100700010'] as $mala) {
            $this->getJson("/api/v1/localidades/{$mala}?periodo=2020", $h)->assertStatus(422);
        }
        foreach (['1899', '2101', '2020.5', 'x', '2020abc'] as $p) {
            $this->getJson("/api/v1/localidades/110070001?periodo={$p}", $h)->assertStatus(422);
        }
        $this->getJson('/api/v1/localidades/110079999?periodo=2020', $h)->assertStatus(404)->assertJson(['error' => 'NOT_FOUND']);
        $this->getJson('/api/v1/localidades/110070001?periodo=2010', $h)->assertStatus(404)->assertJson(['error' => 'PERIODO_NOT_FOUND']);
        $this->getJson('/api/v1/no-existe', $h)->assertStatus(404)->assertExactJson(['error' => 'NOT_FOUND', 'message' => 'Recurso no encontrado.']);
        $this->postJson('/api/v1/fuentes', [], $h)->assertStatus(405)->assertJson(['error' => 'METHOD_NOT_ALLOWED']);
    }

    public function test_cero_es_dato_faltante_se_omite_y_estado_no_disponible_con_nota(): void
    {
        $celaya = Localidad::firstWhere('clave_oficial', '110070001');
        $ind = Indicador::pluck('id', 'clave');
        Observacion::where(['localidad_id' => $celaya->id, 'indicador_id' => $ind['POBTOT']])->update(['valor' => 0]);
        Observacion::where(['localidad_id' => $celaya->id, 'indicador_id' => $ind['VIVPAR_HAB']])->delete();
        Observacion::where(['localidad_id' => $celaya->id, 'indicador_id' => $ind['VPH_C_ELEC']])
            ->update(['estado' => 'RESERVADO', 'valor' => null, 'nota' => 'Fundamento ficticio de prueba']);

        $obs = collect($this->getJson('/api/v1/localidades/110070001?periodo=2020', $this->como())->json('observaciones'))->keyBy('indicador');
        $this->assertSame(['POBTOT', 'VPH_C_ELEC'], $obs->keys()->all(), 'La fila ausente no se materializa');
        $this->assertSame([0, 'DISPONIBLE'], [$obs['POBTOT']['valor'], $obs['POBTOT']['estado']]);
        $this->assertSame([null, 'RESERVADO', 'Fundamento ficticio de prueba'], [$obs['VPH_C_ELEC']['valor'], $obs['VPH_C_ELEC']['estado'], $obs['VPH_C_ELEC']['nota']]);

        $c = collect($this->getJson('/api/v1/comparaciones?localidad_a=110070001&localidad_b=110070102&periodo=2020', $this->como())->json('indicadores'))->keyBy('indicador.clave');
        $this->assertNull($c['VIVPAR_HAB']['a'], 'Ausente en A ⇒ null, no SIN_DATO');
        $this->assertNotNull($c['VIVPAR_HAB']['b']);
        $this->assertSame(0, $c['POBTOT']['a']['valor']);
    }

    public function test_comparacion_sin_ganador_ni_derivados(): void
    {
        $h = $this->como();
        $r = $this->getJson('/api/v1/comparaciones?localidad_a=110070001&localidad_b=110070102&periodo=2020', $h)->assertOk()->json();
        $this->assertSame(['periodo', 'localidad_a', 'localidad_b', 'indicadores', 'fuentes'], array_keys($r));
        $this->assertSame(['110070001', '110070102'], [$r['localidad_a']['clave_oficial'], $r['localidad_b']['clave_oficial']]);
        $this->assertCount(3, $r['indicadores']);
        foreach ($r['indicadores'] as $fila) {
            $this->assertSame(['indicador', 'a', 'b'], array_keys($fila));
            $this->assertSame(self::INDICADOR, array_keys($fila['indicador']));
            $this->assertSame($fila['a']['unidad'], $fila['b']['unidad']);
            $this->assertSame($fila['a']['universo'], $fila['b']['universo']);
        }
        $this->assertDoesNotMatchRegularExpression('/ganador|diferencia|porcentaje|riesgo/i', json_encode($r));

        $this->getJson('/api/v1/comparaciones?localidad_a=110070001&localidad_b=110070001&periodo=2020', $h)->assertStatus(400)->assertJson(['error' => 'INVALID_COMPARISON']);
        $this->getJson('/api/v1/comparaciones?localidad_a=110070001&localidad_b=110079999&periodo=2020', $h)->assertStatus(404)->assertJson(['error' => 'NOT_FOUND']);
        $this->getJson('/api/v1/comparaciones?localidad_a=110070001&localidad_b=110070102&periodo=2010', $h)->assertStatus(404)->assertJson(['error' => 'PERIODO_NOT_FOUND']);
        $this->getJson('/api/v1/comparaciones?localidad_a=110070001&periodo=2020', $h)->assertStatus(422);
    }

    public function test_respuestas_json_sin_sesion_ni_cookies(): void
    {
        $r = $this->getJson('/api/v1/fuentes', $this->como());
        $this->assertSame([], $r->headers->getCookies(), 'La API no debe emitir cookies de sesión');
        $this->assertStringStartsWith('application/json', $r->headers->get('Content-Type'));
    }
}
