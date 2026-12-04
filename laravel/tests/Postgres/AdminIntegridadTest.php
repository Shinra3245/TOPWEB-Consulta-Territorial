<?php

namespace Tests\Postgres;

use App\Auth\ProveedorCertificados;
use App\Datos\CargadorDatasetT02;
use App\Datos\DatasetT02;
use App\Models\Fuente;
use App\Models\Indicador;
use App\Models\Localidad;
use App\Models\Observacion;
use App\Models\Usuario;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;
use PHPUnit\Framework\Attributes\DataProvider;
use Smalot\PdfParser\Parser;
use Tests\Support\DatosT02 as D;
use Tests\Support\FirebaseSimulado as F;

/**
 * Integridad administrativa (auditoría 2026-12-04): enteros > 2^53 exactos de punta a punta,
 * PATCH de localidad que conserva coordenadas omitidas, claves seguras en ruta y enlaces http(s).
 */
class AdminIntegridadTest extends PostgresTestCase
{
    use RefreshDatabase;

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

    private function h(string $uid = 'uid-admin'): array
    {
        return ['Authorization' => 'Bearer '.F::token(['sub' => $uid])];
    }

    private function crudo(string $m, string $ruta, string $cuerpo)
    {
        $srv = $this->transformHeadersToServerVars($this->h() + ['Content-Type' => 'application/json', 'Accept' => 'application/json']);

        return $this->call($m, '/api/v1/admin'.$ruta, [], [], [], $srv, $cuerpo);
    }

    public static function enteros(): array
    {
        return [['0'], ['9007199254740993'], ['9223372036854775807']];
    }

    /** UI→HTTP (literal decimal, como lo serializa jsonExacto) → PostgreSQL → API JSON → PDF, sin redondeo. */
    #[DataProvider('enteros')]
    public function test_entero_exacto_de_ida_y_vuelta_hasta_pdf(string $v): void
    {
        $c = '{"localidad":"110070001","indicador":"POBTOT","periodo":2012,"valor":'.$v.',"estado":"DISPONIBLE","fuente":"INEGI_CENSO_2020","nota":null}';
        $r = $this->crudo('POST', '/observaciones', $c)->assertStatus(201);
        $this->assertStringContainsString('"valor":'.$v.',', $r->getContent());

        $this->assertSame($v, (string) DB::table('observaciones')->where('periodo', 2012)->value('valor'));

        $g = $this->get('/api/v1/localidades/110070001?periodo=2012', $this->h('uid-consulta'))->assertOk();
        $this->assertStringContainsString('"valor":'.$v.',', $g->getContent());

        $pdf = $this->get('/api/v1/fichas/localidades/110070001/pdf?periodo=2012', $this->h('uid-consulta'))->assertOk()->getContent();
        $texto = preg_replace('/\s+/u', '', (new Parser)->parseContent($pdf)->getText());
        $this->assertStringContainsString($v, $texto, 'el PDF muestra el valor exacto');

        // PATCH también exacto.
        $this->crudo('PATCH', '/observaciones/110070001/POBTOT/2012', '{"valor":'.$v.'}')->assertOk();
        $this->assertSame($v, (string) DB::table('observaciones')->where('periodo', 2012)->value('valor'));
    }

    public function test_entero_fuera_de_bigint_se_rechaza_sin_guardar(): void
    {
        $antes = Observacion::query()->count();
        $c = '{"localidad":"110070001","indicador":"POBTOT","periodo":2012,"valor":9223372036854775808,"estado":"DISPONIBLE","fuente":"INEGI_CENSO_2020"}';
        $this->crudo('POST', '/observaciones', $c)->assertStatus(422);
        $this->assertSame($antes, Observacion::query()->count());
    }

    public function test_patch_localidad_sin_coordenadas_las_conserva_y_borrado_explicito_las_quita(): void
    {
        $l = Localidad::query()->where('clave_oficial', '110070001')->firstOrFail();
        [$lat, $lon] = [$l->latitud, $l->longitud];
        $this->assertNotNull($lat);
        $this->json('PATCH', '/api/v1/admin/localidades/110070001', ['nombre' => $l->nombre], $this->h())->assertOk()
            ->assertJsonPath('latitud', (float) $lat)->assertJsonPath('longitud', (float) $lon);
        $this->json('PATCH', '/api/v1/admin/localidades/110070001', ['latitud' => null], $this->h())->assertStatus(422);
        $this->json('PATCH', '/api/v1/admin/localidades/110070001', ['latitud' => null, 'longitud' => null], $this->h())->assertOk()
            ->assertJsonPath('latitud', null);
    }

    public static function clavesInseguras(): array
    {
        return [['A/B'], ['A B'], ['A%2F'], ['A?b'], ['A#b'], ['Ñandú'], ['A\\B']];
    }

    #[DataProvider('clavesInseguras')]
    public function test_altas_rechazan_claves_inoperables_en_ruta(string $clave): void
    {
        $this->json('POST', '/api/v1/admin/indicadores', ['clave' => $clave, 'descripcion' => 'd', 'unidad' => 'u', 'universo' => 'x'], $this->h())->assertStatus(422);
        $this->json('POST', '/api/v1/admin/fuentes', ['codigo' => $clave, 'institucion' => 'i', 'titulo' => 't', 'fecha_consulta' => '2024-01-01'], $this->h())->assertStatus(422);
        $this->assertFalse(Indicador::query()->where('clave', $clave)->exists());
        $this->assertFalse(Fuente::query()->where('codigo', $clave)->exists());
    }

    public function test_claves_existentes_heredadas_siguen_operables(): void
    {
        Indicador::query()->create(['clave' => 'LEGADO CON ESPACIO', 'descripcion' => 'd', 'unidad' => 'u', 'universo' => 'x']);
        $this->json('PATCH', '/api/v1/admin/indicadores/'.rawurlencode('LEGADO CON ESPACIO'), ['unidad' => 'v'], $this->h())->assertOk();
        $this->json('DELETE', '/api/v1/admin/indicadores/'.rawurlencode('LEGADO CON ESPACIO'), [], $this->h())->assertNoContent();
        $this->json('POST', '/api/v1/admin/indicadores', ['clave' => 'NUEVA_CLAVE-1.0', 'descripcion' => 'd', 'unidad' => 'u', 'universo' => 'x'], $this->h())->assertStatus(201);
    }

    public static function enlaces(): array
    {
        return [
            ['javascript:alert(1)', 422], ['JAVASCRIPT:alert(1)', 422], ['data:text/html,x', 422], ['no es una url', 422],
            ['//sin-esquema.test', 422], ['ftp://x.test/a', 422], ['https://x.test/a b', 422],
            ['https://www.inegi.org.mx/programas/ccpv/2020/', 201], ['http://x.test', 201],
        ];
    }

    #[DataProvider('enlaces')]
    public function test_enlace_solo_http_o_https(string $enlace, int $estado): void
    {
        $this->json('POST', '/api/v1/admin/fuentes', ['codigo' => 'F_ENLACE', 'institucion' => 'i', 'titulo' => 't', 'enlace' => $enlace, 'fecha_consulta' => '2024-01-01'], $this->h())->assertStatus($estado);
    }

    public function test_patch_de_fuente_valida_enlace_y_permite_null(): void
    {
        $this->json('PATCH', '/api/v1/admin/fuentes/INEGI_CENSO_2020', ['enlace' => 'javascript:x'], $this->h())->assertStatus(422);
        $this->json('PATCH', '/api/v1/admin/fuentes/INEGI_CENSO_2020', ['enlace' => null], $this->h())->assertOk()->assertJsonPath('enlace', null);
    }

    /** Semántica documentada (no se cambia): json_decode de PHP conserva la última aparición de una clave. */
    public function test_json_con_clave_duplicada_documentado_gana_la_ultima(): void
    {
        $c = '{"localidad":"999999999","localidad":"110070001","indicador":"POBTOT","periodo":2013,"valor":1,"estado":"DISPONIBLE","fuente":"INEGI_CENSO_2020"}';
        $this->crudo('POST', '/observaciones', $c)->assertStatus(201)->assertJsonPath('localidad', '110070001');
    }
}
