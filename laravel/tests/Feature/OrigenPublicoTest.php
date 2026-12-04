<?php

namespace Tests\Feature;

use App\Providers\AppServiceProvider;
use Illuminate\Support\Facades\URL;
use Tests\TestCase;

class OrigenPublicoTest extends TestCase
{
    public function test_produccion_usa_origen_https_configurado_y_no_cabeceras_falsas(): void
    {
        config([
            'app.env' => 'production',
            'app.debug' => false,
            'app.key' => 'base64:'.base64_encode(random_bytes(32)),
            'app.url' => 'https://publico.example',
            'database.default' => 'pgsql',
        ]);

        try {
            (new AppServiceProvider($this->app))->boot();
            $this->withHeaders([
                'Host' => 'host-falso.example',
                'X-Forwarded-Host' => 'host-falso.example',
                'X-Forwarded-Proto' => 'http',
            ])->get('/acceso')->assertOk()
                ->assertSee('action="https://publico.example/acceso"', false)
                ->assertSee('https://publico.example/js/acceso.js', false)
                ->assertDontSee('host-falso.example', false);
        } finally {
            URL::useOrigin(null);
            URL::forceScheme(null);
        }
    }
}
