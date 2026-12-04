<?php

namespace Tests\Feature;

use Tests\TestCase;

class ConsultaVistaTest extends TestCase
{
    public function test_consulta_sin_firebase_avisa_y_mantiene_controles_deshabilitados(): void
    {
        config([
            'services.firebase.web.apiKey' => '',
            'services.firebase.web.authDomain' => '',
            'services.firebase.web.projectId' => '',
            'services.firebase.web.appId' => '',
        ]);

        $r = $this->get('/consulta');
        $r->assertOk()
            ->assertSee('Consulta de localidad y comparación A/B')
            ->assertSee('Acceso no configurado en este entorno')
            ->assertSee('lib/leaflet/leaflet.css', false)
            ->assertSee('lib/leaflet/leaflet.js', false)
            ->assertSee('js/consulta.js', false)
            ->assertDontSee('data-firebase-config=', false);

        $html = $r->getContent();
        $this->assertStringNotContainsString('style="', $html);
        $this->assertStringNotContainsString('onsubmit="', $html);
        $this->assertMatchesRegularExpression('/<input[^>]*id="filtro-localidad"[^>]*\bdisabled\b/s', $html);
        $this->assertMatchesRegularExpression('/<button[^>]*data-btn-comparar[^>]*\bdisabled\b/s', $html);
        $this->assertMatchesRegularExpression('/<button[^>]*data-btn-pdf-localidad[^>]*\bdisabled\b/s', $html);
        $this->assertMatchesRegularExpression('/<button[^>]*data-btn-pdf-comparacion[^>]*\bdisabled\b/s', $html);
    }

    public function test_consulta_con_configuracion_publica_expone_solo_rutas_y_claves_publicas(): void
    {
        config([
            'services.firebase.web.apiKey' => 'api-key-publica-prueba',
            'services.firebase.web.authDomain' => 'proyecto-prueba.firebaseapp.com',
            'services.firebase.web.projectId' => 'proyecto-prueba',
            'services.firebase.web.appId' => '1:123456:web:abcdef',
        ]);

        $r = $this->get('/consulta');
        $r->assertOk()
            ->assertSee('data-firebase-config=', false)
            ->assertSee('data-api-base=', false)
            ->assertSee('data-perfil-url=', false)
            ->assertDontSee('Acceso no configurado en este entorno');
    }

    public function test_assets_leaflet_y_sesion_compartida_existen(): void
    {
        $this->assertFileExists(public_path('lib/leaflet/leaflet.js'));
        $this->assertFileExists(public_path('lib/leaflet/leaflet.css'));
        $this->assertFileExists(public_path('lib/leaflet/LICENSE'));
        $this->assertFileExists(public_path('js/firebase-sesion.js'));
        $this->assertFileExists(public_path('js/consulta.js'));
    }
}
