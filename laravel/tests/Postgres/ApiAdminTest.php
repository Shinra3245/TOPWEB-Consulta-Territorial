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
use Illuminate\Testing\TestResponse;
use PHPUnit\Framework\Attributes\DataProvider;
use Smalot\PdfParser\Parser;
use Tests\Support\DatosT02 as D;
use Tests\Support\FirebaseSimulado as F;

/** API administrativa /api/v1/admin en PostgreSQL desechable con tokens simulados. */
class ApiAdminTest extends PostgresTestCase
{
    use RefreshDatabase;

    private const LOC = ['clave_oficial' => '110079003', 'nombre' => 'Localidad Ficticia Tres', 'municipio' => 'Celaya', 'latitud' => null, 'longitud' => null];

    private const IND = ['clave' => 'IND_PRUEBA', 'descripcion' => 'Descripción', 'unidad' => 'personas', 'universo' => 'Universo'];

    private const FUE = ['codigo' => 'FUENTE_PRUEBA', 'institucion' => 'Institución', 'titulo' => 'Título', 'enlace' => null, 'edicion' => null, 'fecha_consulta' => '2024-05-01'];

    private const OBS = ['localidad' => '110070001', 'indicador' => 'POBTOT', 'periodo' => 2010, 'valor' => 0, 'estado' => 'DISPONIBLE', 'fuente' => 'INEGI_CENSO_2020', 'nota' => null];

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

    private function como(string $uid = 'uid-admin'): array
    {
        return ['Authorization' => 'Bearer '.F::token(['sub' => $uid])];
    }

    private function admin(string $metodo, string $ruta, ?array $cuerpo = null): TestResponse
    {
        return $this->json($metodo, '/api/v1/admin'.$ruta, $cuerpo ?? [], $this->como());
    }

    private function crudo(string $metodo, string $ruta, string $contenido, array $enc = []): TestResponse
    {
        $srv = $this->transformHeadersToServerVars($enc + ['Content-Type' => 'application/json', 'Accept' => 'application/json']);

        return $this->call($metodo, '/api/v1/admin'.$ruta, [], [], [], $srv, $contenido);
    }

    private function conteos(): array
    {
        return [Localidad::count(), Indicador::count(), Fuente::count(), Observacion::count(), md5(json_encode(DB::select('select * from observaciones order by id'))), md5(json_encode(DB::select('select * from localidades order by id')))];
    }

    private function error422(TestResponse $r, string $campo): void
    {
        $r->assertStatus(422)->assertJson(['error' => 'VALIDATION_ERROR']);
        $this->assertContains($campo, array_merge(...array_column($r->json('details'), 'loc')), json_encode($r->json('details')));
    }

    public static function escrituras(): array
    {
        return [
            ['POST', '/localidades', self::LOC], ['PATCH', '/localidades/110070001', ['nombre' => 'X']], ['DELETE', '/localidades/110070001', []],
            ['POST', '/indicadores', self::IND], ['PATCH', '/indicadores/POBTOT', ['unidad' => 'X']], ['DELETE', '/indicadores/POBTOT', []],
            ['POST', '/fuentes', self::FUE], ['PATCH', '/fuentes/INEGI_CENSO_2020', ['titulo' => 'X']], ['DELETE', '/fuentes/INEGI_CENSO_2020', []],
            ['POST', '/observaciones', self::OBS], ['PATCH', '/observaciones/110070001/POBTOT/2020', ['valor' => 1]], ['DELETE', '/observaciones/110070001/POBTOT/2020', []],
        ];
    }

    #[DataProvider('escrituras')]
    public function test_401_y_403_antes_de_validar_y_sin_escribir(string $m, string $ruta, array $cuerpo): void
    {
        $antes = $this->conteos();
        $url = '/api/v1/admin'.$ruta;
        $this->json($m, $url, $cuerpo)->assertStatus(401)->assertJson(['error' => 'AUTH_REQUIRED']);
        $this->json($m, $url, $cuerpo, ['Authorization' => 'Bearer '.F::token(['aud' => 'otro'])])->assertStatus(401)->assertJson(['error' => 'AUTH_INVALID']);
        $this->json($m, $url, $cuerpo, ['Authorization' => 'Bearer '.F::token(['exp' => time() - 10])])->assertStatus(401);
        $this->json($m, $url, $cuerpo, $this->como('uid-sin-registro'))->assertStatus(403)->assertJson(['error' => 'FORBIDDEN']);
        $this->json($m, $url, $cuerpo, $this->como('uid-consulta'))->assertStatus(403)->assertJson(['error' => 'FORBIDDEN']);
        // Cuerpo inválido, malformado o enorme sin identidad: 401, no se revela validación ni se lee.
        $this->json($m, $url, ['campo_raro' => 1])->assertStatus(401);
        $this->crudo($m, $ruta, '{malformado')->assertStatus(401);
        // El límite de cuerpo va antes de la autenticación: 413/411 sin leer el cuerpo ni escribir.
        $this->crudo($m, $ruta, str_repeat('x', 1100000), ['Content-Length' => '1100000'] + $this->como('uid-consulta'))->assertStatus(413)->assertJson(['error' => 'PAYLOAD_TOO_LARGE']);
        $this->crudo($m, $ruta, '{}', ['Content-Length' => '999999999'])->assertStatus(413);
        $this->crudo($m, $ruta, '{}', ['Content-Length' => '12abc'])->assertStatus(413);
        $this->crudo($m, $ruta, '{}', ['Transfer-Encoding' => 'chunked'] + $this->como())->assertStatus(411)->assertJson(['error' => 'LENGTH_REQUIRED']);
        $this->assertSame($antes, $this->conteos());
    }

    public function test_rol_desde_servidor_no_desde_el_token(): void
    {
        $t = F::token(['sub' => 'uid-consulta', 'rol' => 'administrador', 'role' => 'administrador', 'admin' => true]);
        $this->postJson('/api/v1/admin/fuentes', self::FUE, ['Authorization' => "Bearer {$t}"])->assertStatus(403);
        $this->assertNull(Fuente::firstWhere('codigo', 'FUENTE_PRUEBA'));
    }

    public function test_localidades_ciclo_completo(): void
    {
        $r = $this->admin('POST', '/localidades', self::LOC)->assertStatus(201)->json();
        $this->assertSame(['clave_oficial', 'nombre', 'municipio', 'latitud', 'longitud', 'id'], array_keys($r));
        $this->assertSame('110079003', $r['clave_oficial']);
        $this->admin('POST', '/localidades', self::LOC)->assertStatus(409)->assertJson(['error' => 'CONFLICT']);
        $this->admin('POST', '/localidades', ['clave_oficial' => '000000001', 'nombre' => '  Con espacios  ', 'municipio' => 'Celaya', 'latitud' => 20.5, 'longitud' => -100.8])
            ->assertStatus(201)->assertJson(['clave_oficial' => '000000001', 'nombre' => 'Con espacios', 'latitud' => 20.5, 'longitud' => -100.8]);

        foreach ([
            'clave_oficial' => ['clave_oficial' => '12345678'], 'nombre' => ['nombre' => '   '], 'nombre ' => ['nombre' => str_repeat('a', 201)],
            'municipio' => ['municipio' => 5], 'latitud' => ['latitud' => 1.0], 'latitud ' => ['latitud' => 91, 'longitud' => 0],
            'extra' => ['extra' => 1], 'nombre  ' => ['nombre' => "a\u{0000}b"], 'latitud  ' => ['latitud' => '20.1', 'longitud' => 1],
        ] as $campo => $cambio) {
            $this->error422($this->admin('POST', '/localidades', array_merge(self::LOC, ['clave_oficial' => '110079004'], $cambio)), trim($campo) === 'latitud' ? 'latitud' : trim($campo));
        }
        $this->admin('POST', '/localidades', ['nombre' => str_repeat('Ñ', 200), 'municipio' => 'C', 'clave_oficial' => '110079005'])->assertStatus(201);

        $this->admin('PATCH', '/localidades/110079003', ['nombre' => 'Nuevo', 'latitud' => 21, 'longitud' => -101])->assertOk()->assertJson(['nombre' => 'Nuevo', 'latitud' => 21.0]);
        $this->admin('PATCH', '/localidades/110079003', ['latitud' => null, 'longitud' => null])->assertOk()->assertJson(['latitud' => null, 'longitud' => null]);
        $this->error422($this->admin('PATCH', '/localidades/110079003', ['clave_oficial' => '110079009']), 'clave_oficial');
        $this->error422($this->admin('PATCH', '/localidades/110079003', ['latitud' => 1]), 'latitud');
        $this->error422($this->admin('PATCH', '/localidades/110079003', ['nombre' => null]), 'nombre');
        $this->error422($this->admin('PATCH', '/localidades/110079003', []), 'body');
        $this->error422($this->admin('PATCH', '/localidades/abc', ['nombre' => 'X']), 'cvegeo');
        $this->admin('PATCH', '/localidades/119999999', ['nombre' => 'X'])->assertStatus(404)->assertJson(['error' => 'NOT_FOUND']);

        $this->admin('DELETE', '/localidades/110070001')->assertStatus(409)->assertJson(['error' => 'CONFLICT']);
        $this->assertNotNull(Localidad::firstWhere('clave_oficial', '110070001'));
        $this->admin('DELETE', '/localidades/110079003')->assertNoContent();
        $this->admin('DELETE', '/localidades/110079003')->assertStatus(404);
    }

    public function test_indicadores_limites_y_referencias(): void
    {
        $this->admin('POST', '/indicadores', self::IND)->assertStatus(201)->assertExactJson(self::IND);
        $this->admin('POST', '/indicadores', self::IND)->assertStatus(409);
        $largo = ['clave' => 'IND_LARGO', 'descripcion' => str_repeat('W', 10000), 'unidad' => str_repeat('u', 100), 'universo' => str_repeat('Ж', 10000)];
        $this->admin('POST', '/indicadores', $largo)->assertStatus(201);
        $this->assertSame(10000, mb_strlen(Indicador::firstWhere('clave', 'IND_LARGO')->universo));
        $this->error422($this->admin('POST', '/indicadores', ['descripcion' => str_repeat('W', 10001)] + $largo), 'descripcion');
        $this->error422($this->admin('POST', '/indicadores', ['clave' => str_repeat('k', 51)] + self::IND), 'clave');
        $this->error422($this->admin('POST', '/indicadores', ['unidad' => ['a']] + self::IND), 'unidad');
        $this->error422($this->admin('POST', '/indicadores', array_diff_key(self::IND, ['universo' => 0])), 'universo');

        $this->admin('PATCH', '/indicadores/IND_PRUEBA', ['unidad' => 'hogares'])->assertOk()->assertJson(['unidad' => 'hogares', 'clave' => 'IND_PRUEBA']);
        $this->error422($this->admin('PATCH', '/indicadores/IND_PRUEBA', ['clave' => 'OTRA']), 'clave');
        $this->error422($this->admin('PATCH', '/indicadores/IND_PRUEBA', ['universo' => null]), 'universo');
        $this->admin('PATCH', '/indicadores/NO_EXISTE', ['unidad' => 'x'])->assertStatus(404);

        $this->admin('DELETE', '/indicadores/POBTOT')->assertStatus(409);
        $this->admin('DELETE', '/indicadores/IND_PRUEBA')->assertNoContent();
    }

    public function test_fuentes_fechas_enlace_y_referencias(): void
    {
        $this->admin('POST', '/fuentes', self::FUE)->assertStatus(201)->assertExactJson(self::FUE);
        $this->admin('POST', '/fuentes', self::FUE)->assertStatus(409);
        $max = ['codigo' => 'F_MAX', 'institucion' => str_repeat('I', 200), 'titulo' => str_repeat('Ю', 255), 'enlace' => 'https://ejemplo.invalid/'.str_repeat('Q', 1976), 'edicion' => str_repeat('e', 100), 'fecha_consulta' => now()->toDateString()];
        $this->admin('POST', '/fuentes', $max)->assertStatus(201);
        foreach ([['fecha_consulta' => now()->addDay()->toDateString()], ['fecha_consulta' => '2023-02-30'], ['fecha_consulta' => '2024-05-01T00:00:00'], ['fecha_consulta' => 20240501]] as $f) {
            $this->error422($this->admin('POST', '/fuentes', ['codigo' => 'F_F'] + $f + self::FUE), 'fecha_consulta');
        }
        $this->error422($this->admin('POST', '/fuentes', ['codigo' => 'F_E', 'enlace' => $max['enlace'].'Q'] + self::FUE), 'enlace');
        $this->error422($this->admin('POST', '/fuentes', ['codigo' => 'F_T', 'titulo' => str_repeat('t', 256)] + self::FUE), 'titulo');

        $this->admin('PATCH', '/fuentes/F_MAX', ['enlace' => null, 'edicion' => null])->assertOk()->assertJson(['enlace' => null, 'edicion' => null]);
        $this->error422($this->admin('PATCH', '/fuentes/F_MAX', ['institucion' => null]), 'institucion');
        $this->error422($this->admin('PATCH', '/fuentes/F_MAX', ['fecha_consulta' => null]), 'fecha_consulta');
        $this->admin('DELETE', '/fuentes/INEGI_CENSO_2020')->assertStatus(409);
        $this->admin('DELETE', '/fuentes/F_MAX')->assertNoContent();
    }

    public function test_observaciones_reglas_de_dominio(): void
    {
        $r = $this->admin('POST', '/observaciones', self::OBS)->assertStatus(201)->json();
        $this->assertSame(['indicador', 'unidad', 'periodo', 'valor', 'estado', 'fuente', 'universo', 'nota', 'localidad'], array_keys($r));
        $this->assertSame(0, $r['valor'], 'cero es dato');
        $this->admin('POST', '/observaciones', self::OBS)->assertStatus(409)->assertJson(['error' => 'CONFLICT']);
        $this->admin('POST', '/observaciones', ['periodo' => 2011, 'valor' => PHP_INT_MAX] + self::OBS)->assertStatus(201)->assertJson(['valor' => PHP_INT_MAX]);
        $this->admin('POST', '/observaciones', ['periodo' => 2012, 'valor' => null, 'estado' => 'RESERVADO', 'nota' => str_repeat('@', 10000)] + self::OBS)->assertStatus(201);

        $casos = [
            'valor' => ['valor' => -1], 'valor ' => ['valor' => 1.5], 'valor  ' => ['valor' => '5'], 'valor   ' => ['valor' => true],
            'periodo' => ['periodo' => 1899], 'periodo ' => ['periodo' => '2013'], 'estado' => ['estado' => 'OTRO'],
            'localidad' => ['localidad' => '119999999'], 'indicador' => ['indicador' => 'NO_EXISTE'], 'fuente' => ['fuente' => 'NO_EXISTE'],
            'unidad' => ['unidad' => 'otra'], 'nota' => ['nota' => str_repeat('n', 10001)], 'extra' => ['extra' => 1],
            'valor    ' => ['estado' => 'SIN_DATO', 'valor' => 3, 'nota' => 'n'], 'nota ' => ['estado' => 'SIN_DATO', 'valor' => null, 'nota' => '   '],
            'valor     ' => ['valor' => null],
        ];
        foreach ($casos as $campo => $cambio) {
            $this->error422($this->admin('POST', '/observaciones', array_merge(self::OBS, ['periodo' => 2013], $cambio)), trim($campo));
        }
        // bigint + 1 llega como texto (JSON_BIGINT_AS_STRING): 422, nunca se redondea.
        $this->error422($this->crudo('POST', '/observaciones', substr(json_encode(['periodo' => 2013] + self::OBS), 0, -1).',"valor":9223372036854775808}', $this->como()), 'valor');
        $this->assertSame(0, Observacion::where('periodo', 2013)->count());

        $u = '/observaciones/110070001/POBTOT/2010';
        $this->admin('PATCH', $u, ['valor' => 7])->assertOk()->assertJson(['valor' => 7, 'localidad' => '110070001']);
        $this->error422($this->admin('PATCH', $u, ['estado' => 'SIN_DATO']), 'estado');
        $this->error422($this->admin('PATCH', $u, ['estado' => 'SIN_DATO', 'valor' => null]), 'nota');
        $this->admin('PATCH', $u, ['estado' => 'SIN_DATO', 'valor' => null, 'nota' => 'Sin dato en la fuente'])->assertOk()->assertJson(['valor' => null, 'estado' => 'SIN_DATO']);
        $this->error422($this->admin('PATCH', $u, ['nota' => '  ']), 'nota');
        $this->error422($this->admin('PATCH', $u, ['fuente' => 'NO_EXISTE']), 'fuente');
        $this->error422($this->admin('PATCH', $u, ['fuente' => null]), 'fuente');
        $this->error422($this->admin('PATCH', '/observaciones/110070001/POBTOT/1800', ['valor' => 1]), 'periodo');
        $this->admin('PATCH', '/observaciones/110070001/POBTOT/2099', ['valor' => 1])->assertStatus(404);
        $this->admin('DELETE', $u)->assertNoContent();
        $this->admin('DELETE', $u)->assertStatus(404);
    }

    public function test_cuerpos_malformados_vacios_y_grandes(): void
    {
        $adm = $this->como();
        $this->crudo('POST', '/fuentes', '{"codigo":', $adm)->assertStatus(400)->assertJson(['error' => 'BAD_REQUEST']);
        $this->crudo('POST', '/fuentes', "\xff\xfe", $adm)->assertStatus(400);
        $this->error422($this->crudo('POST', '/fuentes', '[1,2]', $adm), 'body');
        $this->error422($this->crudo('POST', '/fuentes', '"texto"', $adm), 'body');
        $grande = json_encode(['descripcion' => str_repeat('x', 1048600)] + self::IND);
        $this->crudo('POST', '/indicadores', $grande, ['Content-Length' => (string) strlen($grande)] + $adm)->assertStatus(413)->assertJson(['error' => 'PAYLOAD_TOO_LARGE']);
        // Sin Content-Length (como lo vería PHP sin Apache), la comprobación dentro de la API sigue aplicando.
        $this->crudo('POST', '/indicadores', $grande, $adm)->assertStatus(413);
        $this->assertNull(Indicador::firstWhere('clave', 'IND_PRUEBA'));
        $this->error422($this->crudo('PATCH', '/fuentes/INEGI_CENSO_2020', '{}', $adm), 'body');
        $this->admin('GET', '/fuentes')->assertStatus(405)->assertJson(['error' => 'METHOD_NOT_ALLOWED']);
    }

    public function test_carreras_las_resuelve_la_base_con_409_sin_filtrar_sql(): void
    {
        // Otra solicitud inserta la misma clave entre la comprobación y el INSERT.
        Fuente::creating(function (Fuente $f) {
            if ($f->codigo === 'F_CARRERA') {
                DB::table('fuentes')->insert(['codigo' => 'F_CARRERA', 'institucion' => 'I', 'titulo' => 'T', 'fecha_consulta' => '2024-01-01']);
            }
        });
        $r = $this->admin('POST', '/fuentes', ['codigo' => 'F_CARRERA'] + self::FUE)->assertStatus(409)->assertJson(['error' => 'CONFLICT']);
        // Otra solicitud agrega una observación entre la comprobación y el DELETE: la FK lo impide.
        $loc = Localidad::create(['clave_oficial' => '110079008', 'nombre' => 'L', 'municipio' => 'M']);
        Localidad::deleting(function (Localidad $l) {
            DB::table('observaciones')->insert(['localidad_id' => $l->id, 'indicador_id' => Indicador::firstWhere('clave', 'POBTOT')->id, 'fuente_id' => Fuente::firstWhere('codigo', 'INEGI_CENSO_2020')->id, 'periodo' => 2020, 'valor' => 1, 'estado' => 'DISPONIBLE']);
        });
        $r2 = $this->admin('DELETE', '/localidades/110079008')->assertStatus(409);
        $this->assertNotNull(Localidad::find($loc->id));
        foreach ([$r, $r2] as $x) {
            $this->assertDoesNotMatchRegularExpression('/SQLSTATE|insert|delete|constraint|password|pgsql|select/i', $x->getContent());
        }
    }

    public function test_escrituras_se_reflejan_en_lectura_y_fichas_pdf_sin_perdida(): void
    {
        $this->admin('PATCH', '/localidades/110070001', ['nombre' => str_repeat('Ñ', 200)])->assertOk();
        $this->admin('PATCH', '/indicadores/POBTOT', ['descripcion' => str_repeat('W', 10000), 'universo' => str_repeat('ЖЖЖЖ ', 2000)])->assertOk();
        $this->admin('PATCH', '/fuentes/INEGI_CENSO_2020', ['titulo' => str_repeat('Ю', 255), 'enlace' => 'https://ejemplo.invalid/'.str_repeat('Q', 1976)])->assertOk();
        $this->admin('PATCH', '/observaciones/110070001/VPH_C_ELEC/2020', ['estado' => 'SIN_DATO', 'valor' => null, 'nota' => str_repeat('@', 10000)])->assertOk();

        $d = $this->getJson('/api/v1/localidades/110070001?periodo=2020', $this->como('uid-consulta'))->assertOk()->json();
        $this->assertSame(str_repeat('Ñ', 200), $d['localidad']['nombre']);
        $vph = collect($d['observaciones'])->firstWhere('indicador', 'VPH_C_ELEC');
        $this->assertSame(['SIN_DATO', null], [$vph['estado'], $vph['valor']]);

        foreach (['/api/v1/fichas/localidades/110070001/pdf?periodo=2020', '/api/v1/fichas/comparacion/pdf?localidad_a=110070001&localidad_b=110070102&periodo=2020'] as $ruta) {
            $pdf = $this->get($ruta, $this->como('uid-consulta'))->assertOk()->assertHeader('Content-Type', 'application/pdf')->getContent();
            $t = preg_replace('/\s+/u', '', (new Parser)->parseContent($pdf)->getText());
            foreach (['Ж' => 8000, '@' => 10000, 'Q' => 1976, 'Ю' => 255] as $c => $n) {
                $this->assertSame($n, mb_substr_count($t, $c), "{$ruta}: «{$c}» completo");
            }
        }
    }
}
