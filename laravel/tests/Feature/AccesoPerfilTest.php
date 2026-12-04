<?php

namespace Tests\Feature;

use App\Auth\ProveedorCertificados;
use Tests\Support\FirebaseSimulado as F;
use Tests\TestCase;

class AccesoPerfilTest extends TestCase
{
    public function test_acceso_sin_configuracion_firebase_avisa_y_deshabilita_controles(): void
    {
        config([
            'services.firebase.web.apiKey' => '',
            'services.firebase.web.authDomain' => '',
            'services.firebase.web.projectId' => '',
            'services.firebase.web.appId' => '',
        ]);

        $respuesta = $this->get('/acceso');

        $respuesta->assertOk()
            ->assertSee('Accede a tu')
            ->assertSee('Acceso no configurado en este entorno')
            ->assertSee('No existe registro público')
            ->assertDontSee('data-firebase-config=', false)
            ->assertDontSee('/register', false);

        $csp = (string) $respuesta->headers->get('Content-Security-Policy');
        $this->assertStringContainsString("script-src 'self' https://www.gstatic.com", $csp);
        $this->assertStringContainsString("connect-src 'self' https://identitytoolkit.googleapis.com https://securetoken.googleapis.com", $csp);
        $this->assertStringNotContainsString('unsafe-inline', $csp);
        $this->assertStringNotContainsString('unsafe-eval', $csp);
    }

    public function test_acceso_con_configuracion_publica_expone_solo_claves_publicas(): void
    {
        config([
            'services.firebase.web.apiKey' => 'api-key-publica-prueba',
            'services.firebase.web.authDomain' => 'proyecto-prueba.firebaseapp.com',
            'services.firebase.web.projectId' => 'proyecto-prueba',
            'services.firebase.web.appId' => '1:123456:web:abcdef',
        ]);

        $respuesta = $this->get('/acceso');

        $respuesta->assertOk()
            ->assertSee('data-firebase-config=', false)
            ->assertSee('proyecto-prueba.firebaseapp.com')
            ->assertSee('<noscript>', false)
            ->assertSee('method="post"', false)
            ->assertDontSee('name="email"', false)
            ->assertDontSee('name="password"', false)
            ->assertDontSee('Acceso no configurado en este entorno');

        $html = $respuesta->getContent();
        $this->assertSame(1, preg_match_all('/<h1\b/i', $html));
        $this->assertStringNotContainsString('style="', $html);
        $this->assertStringNotContainsString('onsubmit="', $html);
        // Fail-closed: incluso con configuración presente, los campos nacen deshabilitados en SSR hasta iniciar el SDK.
        $this->assertMatchesRegularExpression('/<input[^>]*id="acceso-email"[^>]*\bdisabled\b/s', $html);
        $this->assertMatchesRegularExpression('/<input[^>]*id="acceso-password"[^>]*\bdisabled\b/s', $html);
        $this->assertMatchesRegularExpression('/<button[^>]*data-auth-submit[^>]*\bdisabled\b/s', $html);
    }

    public function test_registro_publico_apagado_por_omision_no_muestra_alta(): void
    {
        $html = $this->get('/acceso')->assertOk()->getContent();
        $this->assertStringContainsString('data-registro-publico="0"', $html);
        $this->assertStringNotContainsString('data-toggle-register', $html);
        $this->assertStringContainsString('No existe registro público', $html);
    }

    public function test_registro_publico_activo_es_fail_closed_y_sin_campos_sensibles_con_name(): void
    {
        config([
            'services.firebase.registro_publico' => true,
            'services.firebase.web.apiKey' => 'api-key-publica-prueba',
            'services.firebase.web.authDomain' => 'proyecto-prueba.firebaseapp.com',
            'services.firebase.web.projectId' => 'proyecto-prueba',
            'services.firebase.web.appId' => '1:123456:web:abcdef',
        ]);
        $r = $this->get('/acceso')->assertOk();
        $html = $r->getContent();
        $this->assertStringContainsString('data-registro-publico="1"', $html);
        $this->assertStringContainsString('data-registro-url="'.route('api.v1.registro').'"', $html);
        $this->assertMatchesRegularExpression('/<button[^>]*data-toggle-register[^>]*\bdisabled\b/s', $html);
        $this->assertMatchesRegularExpression('/<input[^>]*id="acceso-password-confirm"[^>]*\bdisabled\b/s', $html);
        $this->assertMatchesRegularExpression('/<div[^>]*data-auth-verify[^>]*\bhidden\b/s', $html);
        $this->assertStringContainsString('method="post"', $html);
        $this->assertDoesNotMatchRegularExpression('/<input[^>]*\bname=/i', $html);
        $this->assertStringNotContainsString('style="', $html);
        $this->assertStringNotContainsString('No existe registro público', $html);
        $this->assertStringNotContainsString('unsafe-inline', (string) $r->headers->get('Content-Security-Policy'));
    }

    public function test_csp_estricta_se_mantiene_fuera_de_acceso_y_consulta(): void
    {
        $cspInicio = (string) $this->get('/')->headers->get('Content-Security-Policy');
        $this->assertSame("default-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'", $cspInicio);

        $cspConsulta = (string) $this->get('/consulta')->headers->get('Content-Security-Policy');
        $this->assertStringContainsString("script-src 'self' https://www.gstatic.com", $cspConsulta);
        $this->assertStringContainsString("img-src 'self' https://tile.openstreetmap.org", $cspConsulta);
        $this->assertStringNotContainsString('unsafe-inline', $cspConsulta);
        $this->assertStringNotContainsString('unsafe-eval', $cspConsulta);
    }

    public function test_perfil_exige_bearer_y_rechaza_token_invalido_sin_eco(): void
    {
        config(['services.firebase.project_id' => F::PROYECTO]);
        $this->app->instance(ProveedorCertificados::class, new F);

        $this->getJson('/api/v1/perfil')
            ->assertStatus(401)
            ->assertJson(['error' => 'AUTH_REQUIRED'])
            ->assertHeader('WWW-Authenticate', 'Bearer');

        $tokenInvalido = F::token(['aud' => 'proyecto-ajeno']);
        $r = $this->getJson('/api/v1/perfil', ['Authorization' => "Bearer {$tokenInvalido}"]);
        $r->assertStatus(401)->assertJson(['error' => 'AUTH_INVALID']);
        $this->assertStringNotContainsString($tokenInvalido, $r->getContent());
    }
}
