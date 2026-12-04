<?php

namespace Tests\Feature;

use Tests\TestCase;

class AdministracionVistaTest extends TestCase
{
    public function test_administracion_sin_firebase_avisa_y_deshabilita_controles_fail_closed(): void
    {
        config([
            'services.firebase.web.apiKey' => '',
            'services.firebase.web.authDomain' => '',
            'services.firebase.web.projectId' => '',
            'services.firebase.web.appId' => '',
        ]);

        $r = $this->get('/administracion');
        $r->assertOk()
            ->assertSee('Gestión de catálogos, observaciones e importación CSV')
            ->assertSee('Acceso no configurado en este entorno')
            ->assertSee('clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente')
            ->assertSee('js/administracion.js', false)
            ->assertDontSee('data-firebase-config=', false);

        $html = $r->getContent();
        $this->assertSame(1, preg_match_all('/<h1\b/i', $html));
        $this->assertStringNotContainsString('style="', $html);
        $this->assertStringNotContainsString('onsubmit="', $html);
        $this->assertMatchesRegularExpression('/<select[^>]*id="obs-localidad"[^>]*\bdisabled\b/s', $html);
        $this->assertMatchesRegularExpression('/<input[^>]*id="csv-archivo"[^>]*\bdisabled\b/s', $html);

        $csp = (string) $r->headers->get('Content-Security-Policy');
        $this->assertStringContainsString("script-src 'self' https://www.gstatic.com", $csp);
        $this->assertStringNotContainsString('unsafe-inline', $csp);
        $this->assertStringNotContainsString('unsafe-eval', $csp);
    }

    public function test_administracion_con_configuracion_publica_no_habilita_controles_en_ssr(): void
    {
        config([
            'services.firebase.web.apiKey' => 'api-key-publica-prueba',
            'services.firebase.web.authDomain' => 'proyecto-prueba.firebaseapp.com',
            'services.firebase.web.projectId' => 'proyecto-prueba',
            'services.firebase.web.appId' => '1:123456:web:abcdef',
        ]);

        $r = $this->get('/administracion');
        $r->assertOk()
            ->assertSee('data-firebase-config=', false)
            ->assertDontSee('Acceso no configurado en este entorno');

        $html = $r->getContent();
        $this->assertMatchesRegularExpression('/<select[^>]*id="obs-localidad"[^>]*\bdisabled\b/s', $html);
        $this->assertMatchesRegularExpression('/<input[^>]*id="csv-archivo"[^>]*\bdisabled\b/s', $html);
    }

    public function test_asset_administracion_js_existe(): void
    {
        $this->assertFileExists(public_path('js/administracion.js'));
    }

    public function test_formularios_alineados_con_servidor_y_sin_sobrescrituras_implicitas(): void
    {
        $html = $this->get('/administracion')->assertOk()->getContent();
        // Municipio: mismo máximo que el servidor (100) y sin valor precargado que un PATCH reenviaría.
        $this->assertMatchesRegularExpression('/id="loc-municipio"[^>]*maxlength="100"/', $html);
        $this->assertDoesNotMatchRegularExpression('/id="loc-municipio"[^>]*value=/', $html);
        foreach (['obs-nota', 'ind-descripcion', 'ind-universo'] as $id) {
            $this->assertMatchesRegularExpression('/id="'.$id.'"[^>]*maxlength="10000"/', $html);
        }
        // Valor como texto: un input number redondearía enteros > 2^53.
        $this->assertMatchesRegularExpression('/id="obs-valor" type="text" inputmode="numeric"/', $html);
        // Borrado de coordenadas solo explícito; confirmación modal accesible.
        $this->assertStringContainsString('id="loc-borrar-coords" type="checkbox"', $html);
        $this->assertMatchesRegularExpression('/role="alertdialog" aria-modal="true"/', $html);
        $this->assertSame(4, substr_count($html, 'aria-selected="false" tabindex="-1"'));
        $this->assertFileExists(public_path('js/admin-entrada.js'));
    }
}
