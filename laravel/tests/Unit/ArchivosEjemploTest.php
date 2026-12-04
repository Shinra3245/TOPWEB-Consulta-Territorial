<?php

namespace Tests\Unit;

use PHPUnit\Framework\TestCase;

/** El repositorio no debe distribuir secretos ni identidades en archivos de ejemplo. */
class ArchivosEjemploTest extends TestCase
{
    private function variables(string $archivo): array
    {
        $vars = [];
        foreach (file(dirname(__DIR__, 2).'/'.$archivo, FILE_IGNORE_NEW_LINES) as $linea) {
            if (preg_match('/^([A-Z0-9_]+)=(.*)$/', trim($linea), $m)) {
                $vars[$m[1]] = trim($m[2], '"');
            }
        }

        return $vars;
    }

    public function test_env_example_no_contiene_secretos(): void
    {
        $v = $this->variables('.env.example');
        foreach (['APP_KEY', 'DB_PASSWORD', 'FIREBASE_PROJECT_ID'] as $clave) {
            $this->assertArrayHasKey($clave, $v);
            $this->assertSame('', $v[$clave], "$clave debe ir vacía en .env.example");
        }
        $this->assertSame('pgsql', $v['DB_CONNECTION']);
        $contenido = file_get_contents(dirname(__DIR__, 2).'/.env.example');
        $this->assertDoesNotMatchRegularExpression('/base64:|AIza[0-9A-Za-z_-]{20,}|-----BEGIN|@[a-z0-9-]+\.(com|mx)/i', $contenido);
    }

    public function test_gitignore_excluye_env_y_dependencias(): void
    {
        $ignorados = file(dirname(__DIR__, 2).'/.gitignore', FILE_IGNORE_NEW_LINES);
        foreach (['.env', '/vendor'] as $patron) {
            $this->assertContains($patron, $ignorados);
        }
    }

    public function test_dockerignore_no_copia_env_al_contenedor(): void
    {
        $ignorados = file(dirname(__DIR__, 2).'/.dockerignore', FILE_IGNORE_NEW_LINES);
        $this->assertContains('.env', $ignorados);
        $this->assertContains('vendor', $ignorados);
    }
}
