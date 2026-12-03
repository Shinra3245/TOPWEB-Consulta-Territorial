<?php

namespace Tests\Unit;

use App\Support\ConfiguracionSegura;
use PHPUnit\Framework\TestCase;
use RuntimeException;

class ConfiguracionSeguraTest extends TestCase
{
    private static function claveEfimera(): string
    {
        return 'base64:'.base64_encode(random_bytes(32));
    }

    private function config(array $cambios = []): array
    {
        return array_merge([
            'entorno' => 'production',
            'debug' => false,
            'clave' => self::claveEfimera(),
            'conexion' => 'pgsql',
            'url' => 'https://consulta.example',
        ], $cambios);
    }

    public function test_produccion_correcta_no_tiene_problemas(): void
    {
        $this->assertSame([], ConfiguracionSegura::problemas($this->config()));
    }

    public function test_desarrollo_no_se_bloquea(): void
    {
        $this->assertSame([], ConfiguracionSegura::problemas($this->config([
            'entorno' => 'local', 'debug' => true, 'clave' => null, 'conexion' => 'sqlite', 'url' => 'http://localhost',
        ])));
    }

    public function test_produccion_insegura_enumera_cada_problema(): void
    {
        $problemas = ConfiguracionSegura::problemas($this->config([
            'debug' => true, 'clave' => '', 'conexion' => 'sqlite', 'url' => 'http://x',
        ]));
        $this->assertCount(4, $problemas);
    }

    public function test_exigir_lanza_sin_revelar_la_clave(): void
    {
        try {
            $clave = self::claveEfimera();
            ConfiguracionSegura::exigir($this->config(['debug' => true, 'clave' => $clave]));
            $this->fail('Debió lanzar');
        } catch (RuntimeException $e) {
            $this->assertStringContainsString('APP_DEBUG', $e->getMessage());
            $this->assertStringNotContainsString($clave, $e->getMessage());
        }
    }
}
