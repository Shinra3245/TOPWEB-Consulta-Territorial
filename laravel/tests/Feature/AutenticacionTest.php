<?php

namespace Tests\Feature;

use App\Auth\ErrorAutenticacion;
use App\Auth\ProveedorCertificados;
use App\Auth\ProveedorCertificadosGoogle;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Cache;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Route;
use PHPUnit\Framework\Attributes\DataProvider;
use Tests\Support\FirebaseSimulado as F;
use Tests\TestCase;

/**
 * Casos que se resuelven ANTES de consultar la base (401/503). La ruta existe solo en la prueba.
 */
class AutenticacionTest extends TestCase
{
    protected function setUp(): void
    {
        parent::setUp();
        config(['services.firebase.project_id' => F::PROYECTO]);
        $this->app->instance(ProveedorCertificados::class, new F);
        Route::middleware('firebase')->get('/_prueba/protegida', fn () => 'ok');
        Route::middleware('firebase:registro')->get('/_prueba/registro', fn (Request $r) => $r->attributes->get('token_firebase')->uid);
    }

    public function test_sin_encabezado_responde_401_auth_required(): void
    {
        $this->getJson('/_prueba/protegida')->assertStatus(401)
            ->assertJson(['error' => 'AUTH_REQUIRED'])->assertHeader('WWW-Authenticate', 'Bearer');
    }

    public function test_formato_distinto_de_bearer_responde_401(): void
    {
        foreach (['Basic abc', 'Bearer', 'Bearer a b', 'Token '.F::token()] as $valor) {
            $this->getJson('/_prueba/protegida', ['Authorization' => $valor])->assertStatus(401)->assertJson(['error' => 'AUTH_INVALID']);
        }
    }

    public function test_token_invalido_responde_401_sin_eco_del_token(): void
    {
        $token = F::token(['aud' => 'otro']);
        $r = $this->getJson('/_prueba/protegida', ['Authorization' => "Bearer {$token}"]);
        $r->assertStatus(401)->assertJson(['error' => 'AUTH_INVALID']);
        $this->assertStringNotContainsString($token, $r->getContent());
    }

    public function test_sin_proyecto_configurado_responde_503(): void
    {
        config(['services.firebase.project_id' => null]);
        $this->getJson('/_prueba/protegida', ['Authorization' => 'Bearer '.F::token()])
            ->assertStatus(503)->assertJson(['error' => 'AUTH_UNAVAILABLE']);
    }

    public function test_certificados_inalcanzables_responde_503(): void
    {
        $this->app->instance(ProveedorCertificados::class, new class implements ProveedorCertificados
        {
            public function certificados(): array
            {
                throw ErrorAutenticacion::noDisponible();
            }
        });
        $this->getJson('/_prueba/protegida', ['Authorization' => 'Bearer '.F::token()])
            ->assertStatus(503)->assertJson(['error' => 'AUTH_UNAVAILABLE']);
    }

    /** @return array<string, array{0: array}> */
    public static function claimsSinCorreoVerificado(): array
    {
        return [
            'false' => [['email_verified' => false]],
            'ausente' => [['email_verified' => '__omitir__']],
            'cadena "true"' => [['email_verified' => 'true']],
            'entero 1' => [['email_verified' => 1]],
            'null' => [['email_verified' => null]],
            'lista' => [['email_verified' => [true]]],
        ];
    }

    #[DataProvider('claimsSinCorreoVerificado')]
    public function test_correo_no_verificado_responde_403_antes_de_consultar_la_base(array $claims): void
    {
        // Base sin tabla `usuarios`: si el middleware llegara a consultarla respondería 503, no 403.
        config(['database.default' => 'sqlite', 'database.connections.sqlite.database' => ':memory:']);
        DB::purge('sqlite');
        foreach (['/_prueba/protegida', '/_prueba/registro'] as $ruta) {
            $r = $this->getJson($ruta, ['Authorization' => 'Bearer '.F::token($claims)]);
            $r->assertStatus(403)->assertJson(['error' => 'EMAIL_NOT_VERIFIED']);
        }
    }

    public function test_modo_registro_no_exige_fila_en_usuarios(): void
    {
        config(['database.default' => 'sqlite', 'database.connections.sqlite.database' => ':memory:']);
        DB::purge('sqlite');
        $this->getJson('/_prueba/registro', ['Authorization' => 'Bearer '.F::token(['sub' => 'uid-nuevo'])])
            ->assertOk()->assertSeeText('uid-nuevo');
        $this->getJson('/_prueba/registro', ['Authorization' => 'Bearer token-invalido'])->assertStatus(401)->assertJson(['error' => 'AUTH_INVALID']);
        $this->getJson('/_prueba/registro')->assertStatus(401)->assertJson(['error' => 'AUTH_REQUIRED']);
    }

    public function test_rol_sin_firebase_previo_se_niega(): void
    {
        Route::middleware('rol:administrador')->get('/_prueba/mal-configurada', fn () => 'ok');
        $this->getJson('/_prueba/mal-configurada')->assertStatus(401);
    }

    public function test_toda_ruta_api_exige_firebase_y_rol_de_servidor(): void
    {
        $this->get('/_prueba/inexistente')->assertNotFound();
        $api = collect(Route::getRoutes()->getRoutes())->filter(fn ($r) => str_starts_with($r->uri(), 'api/'));
        $this->assertNotEmpty($api);
        foreach ($api as $r) {
            $mw = $r->gatherMiddleware();
            if ($r->uri() === 'api/v1/registro') {
                // Única excepción: alta explícita. Exige token y correo verificado, sin rol previo; solo POST.
                $this->assertSame(['POST'], $r->methods());
                $this->assertContains('firebase:registro', $mw);
                $this->assertNotContains('web', $mw);

                continue;
            }
            $this->assertContains('firebase', $mw, $r->uri());
            // Administración: solo `administrador`; el resto: consulta o administrador.
            $this->assertContains(str_starts_with($r->uri(), 'api/v1/admin/') ? 'rol:administrador' : 'rol:consulta,administrador', $mw, $r->uri());
            $this->assertNotContains('web', $mw, $r->uri().' no debe usar sesión/CSRF');
        }
    }

    public function test_base_no_disponible_responde_503_tras_token_valido(): void
    {
        // Conexión SQLite en memoria sin la tabla `usuarios`: la consulta falla como una BD caída,
        // independientemente de la base configurada en el entorno.
        config(['database.default' => 'sqlite', 'database.connections.sqlite.database' => ':memory:']);
        DB::purge('sqlite');
        $this->getJson('/_prueba/protegida', ['Authorization' => 'Bearer '.F::token()])
            ->assertStatus(503)->assertJson(['error' => 'DEPENDENCY_UNAVAILABLE']);
    }

    public function test_proveedor_google_cachea_segun_max_age_y_falla_cerrado(): void
    {
        Http::preventStrayRequests();
        Http::fake(['https://certs.invalid/*' => Http::sequence()
            ->push(['k1' => 'PEM-PUBLICO'], 200, ['Cache-Control' => 'public, max-age=120'])
            ->push([], 500)]);
        $p = new ProveedorCertificadosGoogle(Cache::store('array'), 'https://certs.invalid/x');
        $this->assertSame(['k1' => 'PEM-PUBLICO'], $p->certificados());
        $this->assertSame(['k1' => 'PEM-PUBLICO'], $p->certificados());
        Http::assertSentCount(1);

        $vacio = new ProveedorCertificadosGoogle(Cache::store('null'), 'https://certs.invalid/y');
        $this->expectException(ErrorAutenticacion::class);
        $vacio->certificados();
    }
}
