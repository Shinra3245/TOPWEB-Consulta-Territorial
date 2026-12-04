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
use Illuminate\Support\Carbon;
use PHPUnit\Framework\Attributes\DataProvider;
use Smalot\PdfParser\Parser;
use Tests\Support\DatosT02 as D;
use Tests\Support\FirebaseSimulado as F;

/** Fichas PDF con dataset T02, PostgreSQL desechable y tokens simulados; texto verificado por extracción. */
class ApiFichasTest extends PostgresTestCase
{
    use RefreshDatabase;

    private const INDIVIDUAL = '/api/v1/fichas/localidades/110070001/pdf?periodo=2020';

    private const COMPARATIVA = '/api/v1/fichas/comparacion/pdf?localidad_a=110070001&localidad_b=110070102&periodo=2020';

    protected function setUp(): void
    {
        parent::setUp();
        Carbon::setTestNow('2026-12-03 10:00:00');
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

    /** El PDF parte líneas donde quiera: se compara sin espacios en ambos lados. */
    private static function compacto(string $s): string
    {
        return preg_replace('/\s+/u', '', $s);
    }

    private function contiene(string $esperado, string $texto, string $msg = ''): void
    {
        $this->assertStringContainsString(self::compacto($esperado), $texto, $msg);
    }

    private function texto(string $pdf): string
    {
        return self::compacto((new Parser)->parseContent($pdf)->getText());
    }

    public static function rutas(): array
    {
        return [[self::INDIVIDUAL], [self::COMPARATIVA]];
    }

    #[DataProvider('rutas')]
    public function test_permisos_401_403_y_ambos_roles(string $ruta): void
    {
        $this->get($ruta)->assertStatus(401)->assertJson(['error' => 'AUTH_REQUIRED']);
        $this->get($ruta, $this->como('uid-sin-registro'))->assertStatus(403)->assertJson(['error' => 'FORBIDDEN']);
        $this->get($ruta, ['Authorization' => 'Bearer '.F::token(['sub' => 'uid-admin', 'exp' => time() - 1])])->assertStatus(401);
        foreach (['uid-consulta', 'uid-admin'] as $uid) {
            $r = $this->get($ruta, $this->como($uid))->assertOk()->assertHeader('Content-Type', 'application/pdf')->assertHeader('Cache-Control', 'no-store, private');
            $this->assertStringStartsWith('%PDF-', $r->getContent());
            $this->assertSame([], $r->headers->getCookies());
        }
    }

    public function test_ficha_individual_real_con_datos_t02(): void
    {
        $r = $this->get(self::INDIVIDUAL, $this->como())->assertOk()
            ->assertHeader('Content-Disposition', 'attachment; filename="ficha-110070001-2020.pdf"');
        $t = $this->texto($r->getContent());
        foreach (['Ficha de localidad: Celaya', 'Periodo de los datos: 2020', 'Fecha de emisión de este documento: 2026-12-03',
            'CVEGEO: 110070001', 'Coordenadas (WGS84): 20.5215239, -100.8135731', '378 143 (DISPONIBLE)', 'POBTOT', 'VIVPAR_HAB', 'VPH_C_ELEC',
            'persona', 'vivienda', 'INEGI_CENSO_2020', 'Instituto Nacional de Estadística y Geografía, INEGI', '2026-11-23'] as $e) {
            $this->contiene($e, $t);
        }
        $this->assertStringNotContainsString('INEGI_ITER_2020_GUANAJUATO', $t, 'Solo fuentes citadas por observaciones');
    }

    public function test_ficha_comparativa_real_sin_ganador(): void
    {
        $r = $this->get(self::COMPARATIVA, $this->como())->assertOk()
            ->assertHeader('Content-Disposition', 'attachment; filename="ficha-comparacion-110070001-110070102-2020.pdf"');
        $t = $this->texto($r->getContent());
        foreach (['Ficha comparativa: Celaya y Gasca', 'A: 110070001', 'B: 110070102', '378 143 (DISPONIBLE)', 'sin ordenar ni elegir'] as $e) {
            $this->contiene($e, $t);
        }
        $this->assertDoesNotMatchRegularExpression('/ganador|%|mayor que|menor que/i', $t);
    }

    public function test_cero_faltante_y_estado_no_disponible_en_pdf(): void
    {
        $celaya = Localidad::firstWhere('clave_oficial', '110070001');
        $ind = Indicador::pluck('id', 'clave');
        Observacion::where(['localidad_id' => $celaya->id, 'indicador_id' => $ind['POBTOT']])->update(['valor' => 0]);
        Observacion::where(['localidad_id' => $celaya->id, 'indicador_id' => $ind['VIVPAR_HAB']])->delete();
        Observacion::where(['localidad_id' => $celaya->id, 'indicador_id' => $ind['VPH_C_ELEC']])->update(['estado' => 'NO_APLICA', 'valor' => null, 'nota' => 'Fundamento ficticio de prueba']);

        $t = $this->texto($this->get(self::INDIVIDUAL, $this->como())->assertOk()->getContent());
        $this->contiene('0 (DISPONIBLE)', $t);
        $this->contiene('Sin observación registrada', $t);
        $this->contiene('— (NO_APLICA)', $t);
        $this->contiene('Fundamento ficticio de prueba', $t);

        $t = $this->texto($this->get(self::COMPARATIVA, $this->como())->assertOk()->getContent());
        $this->contiene('Sin observación registrada', $t);
        $this->contiene('Nota: Fundamento ficticio de prueba', $t);
    }

    public function test_control_de_entradas_errores_json(): void
    {
        $h = $this->como();
        $casos = [
            ['/api/v1/fichas/localidades/110070001/pdf', 422, 'VALIDATION_ERROR'],
            ['/api/v1/fichas/localidades/abc/pdf?periodo=2020', 422, 'VALIDATION_ERROR'],
            ['/api/v1/fichas/localidades/110070001/pdf?periodo=2020abc', 422, 'VALIDATION_ERROR'],
            ['/api/v1/fichas/localidades/110070001/pdf?periodo[]=2020', 422, 'VALIDATION_ERROR'],
            ['/api/v1/fichas/localidades/110079999/pdf?periodo=2020', 404, 'NOT_FOUND'],
            ['/api/v1/fichas/localidades/110070001/pdf?periodo=2010', 404, 'PERIODO_NOT_FOUND'],
            ['/api/v1/fichas/comparacion/pdf?localidad_a=110070001&localidad_b=110070001&periodo=2020', 400, 'INVALID_COMPARISON'],
            ['/api/v1/fichas/comparacion/pdf?localidad_a=110070001&periodo=2020', 422, 'VALIDATION_ERROR'],
            ['/api/v1/fichas/comparacion/pdf?localidad_a=110070001&localidad_b=%22%0Ax&periodo=2020', 422, 'VALIDATION_ERROR'],
        ];
        foreach ($casos as [$ruta, $estado, $codigo]) {
            $r = $this->get($ruta, $h);
            $r->assertStatus($estado)->assertJson(['error' => $codigo]);
            $this->assertStringStartsWith('application/json', $r->headers->get('Content-Type'), $ruta);
            $this->assertNull($r->headers->get('Content-Disposition'));
        }
    }

    public function test_limites_reales_en_base_sin_perdida_ni_500(): void
    {
        // Máximos del backend previo (texto largo 10 000, enlace 2 000, título 255, nombre 200) escritos en PostgreSQL.
        $celaya = Localidad::firstWhere('clave_oficial', '110070001');
        $celaya->update(['nombre' => str_repeat('Ñ', 200)]);
        Indicador::where('clave', 'POBTOT')->update(['universo' => str_repeat('ЖЖЖЖ ', 2000), 'descripcion' => str_repeat('W', 10000)]);
        Fuente::where('codigo', 'INEGI_CENSO_2020')->update(['enlace' => 'https://ejemplo.invalid/'.str_repeat('Q', 1976), 'titulo' => str_repeat('Ю', 255)]);
        Observacion::where(['localidad_id' => $celaya->id, 'indicador_id' => Indicador::firstWhere('clave', 'VPH_C_ELEC')->id])
            ->update(['estado' => 'SIN_DATO', 'valor' => null, 'nota' => str_repeat('@', 10000)]);

        foreach ([self::INDIVIDUAL, self::COMPARATIVA] as $ruta) {
            $r = $this->get($ruta, $this->como())->assertOk()->assertHeader('Content-Type', 'application/pdf');
            $t = $this->texto($r->getContent());
            foreach (['Ж' => 8000, '@' => 10000, 'Q' => 1976, 'Ю' => 255] as $c => $n) {
                $this->assertSame($n, mb_substr_count($t, $c), "{$ruta}: «{$c}» completo");
            }
            $this->assertGreaterThanOrEqual(10000, substr_count($t, 'W'));
            $this->assertGreaterThanOrEqual(200, mb_substr_count($t, 'Ñ'));
        }
    }
}
