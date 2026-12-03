<?php

namespace Tests\Feature;

use Tests\TestCase;

class PortadaNavegacionTest extends TestCase
{
    public function test_portada_renderiza_estructura_atlas_accesible_y_sin_inline_csp(): void
    {
        $respuesta = $this->get('/');

        $respuesta->assertOk()
            ->assertSee('Consulta Territorial')
            ->assertSee('Saltar al contenido principal')
            ->assertSee('aria-label="Navegación principal"', false)
            ->assertSee('css/atlas-blade.css', false)
            ->assertSee('js/atlas-blade.js', false)
            ->assertSee('favicon.svg', false)
            ->assertSee(route('consulta'), false)
            ->assertSee('Ampliaciones ATLAS en evaluación')
            ->assertSee('Procedencia y atribución:');

        $html = $respuesta->getContent();
        $this->assertSame(1, preg_match_all('/<h1\b/i', $html));
        $this->assertStringNotContainsString('style="', $html);
        $this->assertStringNotContainsString('onsubmit="', $html);
        $this->assertStringNotContainsString('data:image/', $html);
    }

    public function test_vista_consulta_renderiza_estructura_con_controles_inactivos(): void
    {
        $respuesta = $this->get('/consulta');

        $respuesta->assertOk()
            ->assertSee('Consulta de localidad y comparación A/B')
            ->assertSee('POBTOT')
            ->assertSee('VIVPAR_HAB')
            ->assertSee('VPH_C_ELEC')
            ->assertSee('Sin datos cargados')
            ->assertSee('aria-disabled="true"', false)
            ->assertSee(route('inicio'), false);

        $html = $respuesta->getContent();
        $this->assertSame(1, preg_match_all('/<h1\b/i', $html));
        $this->assertStringNotContainsString('style="', $html);
        $this->assertStringNotContainsString('onsubmit="', $html);
        $this->assertStringContainsString("default-src 'self'", (string) $respuesta->headers->get('Content-Security-Policy'));
    }

    public function test_assets_publicos_de_interfaz_existen(): void
    {
        $this->assertFileExists(public_path('css/atlas-blade.css'));
        $this->assertFileExists(public_path('js/atlas-blade.js'));
        $this->assertFileExists(public_path('favicon.svg'));
    }
}
