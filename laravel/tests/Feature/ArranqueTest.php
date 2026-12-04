<?php

namespace Tests\Feature;

use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Process;
use RuntimeException;
use Tests\TestCase;

class ArranqueTest extends TestCase
{
    public function test_la_portada_blade_responde_y_declara_su_alcance(): void
    {
        $this->get('/')
            ->assertOk()
            ->assertSee('Consulta Territorial')
            ->assertSee('Aún no incluye catálogo, autenticación ni roles', false);
    }

    public function test_salud_de_vida_no_depende_de_la_base(): void
    {
        DB::shouldReceive('connection')->never();

        $this->getJson('/salud')
            ->assertOk()
            ->assertExactJson(['estado' => 'ok', 'servicio' => 'consulta-territorial'])
            ->assertHeader('Cache-Control', 'no-store, private');
    }

    public function test_salud_de_base_ejecuta_una_consulta_real(): void
    {
        // phpunit.xml usa SQLite en memoria: la consulta se ejecuta de verdad.
        $this->getJson('/salud/bd')
            ->assertOk()
            ->assertExactJson(['estado' => 'ok', 'base_datos' => 'disponible']);
    }

    public function test_salud_de_base_responde_503_sin_filtrar_detalles(): void
    {
        DB::shouldReceive('connection->select')
            ->andThrow(new RuntimeException('SQLSTATE[08006] conexión rechazada: marcador-detalle-interno'));

        $respuesta = $this->getJson('/salud/bd');

        $respuesta->assertStatus(503)
            ->assertExactJson(['estado' => 'error', 'base_datos' => 'no_disponible']);
        $this->assertStringNotContainsString('marcador-detalle-interno', $respuesta->getContent());
        $this->assertStringNotContainsString('SQLSTATE', $respuesta->getContent());
    }

    public function test_respuestas_llevan_encabezados_de_seguridad(): void
    {
        $this->get('/salud')
            ->assertHeader('X-Content-Type-Options', 'nosniff')
            ->assertHeader('X-Frame-Options', 'DENY')
            ->assertHeader('Referrer-Policy', 'strict-origin-when-cross-origin');
        $this->assertStringContainsString("frame-ancestors 'none'", $this->get('/')->headers->get('Content-Security-Policy'));
    }

    public function test_no_existen_rutas_de_autenticacion_simuladas(): void
    {
        foreach (['/login', '/register', '/admin', '/up'] as $ruta) {
            $this->get($ruta)->assertNotFound();
        }
    }

    public function test_produccion_insegura_se_niega_a_arrancar(): void
    {
        $resultado = Process::path(base_path())
            ->env(['APP_ENV' => 'production', 'APP_DEBUG' => 'true', 'APP_KEY' => '', 'APP_URL' => 'http://x', 'DB_CONNECTION' => 'pgsql'])
            ->run([PHP_BINARY, 'artisan', 'about']);

        $this->assertFalse($resultado->successful());
        $this->assertStringContainsString('Configuración insegura', $resultado->output().$resultado->errorOutput());
    }

    public function test_produccion_segura_arranca(): void
    {
        $resultado = Process::path(base_path())
            ->env(['APP_ENV' => 'production', 'APP_DEBUG' => 'false', 'APP_KEY' => 'base64:'.base64_encode(random_bytes(32)),
                'APP_URL' => 'https://consulta.example', 'DB_CONNECTION' => 'pgsql'])
            ->run([PHP_BINARY, 'artisan', 'route:list', '--json']);

        $this->assertTrue($resultado->successful(), $resultado->errorOutput());
        $uris = array_values(array_unique(array_column(json_decode($resultado->output(), true), 'uri')));
        sort($uris);
        // Superficie mínima: ninguna ruta de archivos ni registro público; administración solo bajo api/v1/admin.
        $this->assertSame([
            '/',
            'acceso',
            'administracion',
            'api/v1/admin/fuentes',
            'api/v1/admin/fuentes/{codigo}',
            'api/v1/admin/importaciones/observaciones',
            'api/v1/admin/indicadores',
            'api/v1/admin/indicadores/{clave}',
            'api/v1/admin/localidades',
            'api/v1/admin/localidades/{cvegeo}',
            'api/v1/admin/observaciones',
            'api/v1/admin/observaciones/{cvegeo}/{indicador}/{periodo}',
            'api/v1/comparaciones',
            'api/v1/fichas/comparacion/pdf',
            'api/v1/fichas/localidades/{cvegeo}/pdf',
            'api/v1/fuentes',
            'api/v1/indicadores',
            'api/v1/localidades',
            'api/v1/localidades/{cvegeo}',
            'api/v1/perfil',
            'api/v1/registro',
            'consulta',
            'salud',
            'salud/bd',
        ], $uris);
    }
}
