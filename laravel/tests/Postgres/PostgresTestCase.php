<?php

namespace Tests\Postgres;

use Closure;
use Illuminate\Database\QueryException;
use Illuminate\Support\Facades\DB;
use Tests\TestCase;

/**
 * Pruebas contra PostgreSQL REAL y desechable. Se omiten salvo que el entorno lo pida
 * explícitamente y la base se llame *_pruebas, para no tocar nunca datos del equipo.
 */
abstract class PostgresTestCase extends TestCase
{
    protected function setUp(): void
    {
        // Se valida ANTES de arrancar la aplicación: RefreshDatabase migraría en parent::setUp().
        if (getenv('TOPWEB_PRUEBAS_PG') !== '1') {
            $this->markTestSkipped('Requiere TOPWEB_PRUEBAS_PG=1 y PostgreSQL desechable (ver laravel/docs/MODELO.md).');
        }
        if (getenv('DB_CONNECTION') !== 'pgsql') {
            $this->fail('Estas pruebas exigen DB_CONNECTION=pgsql; SQLite no es sustituto.');
        }
        if (! str_ends_with((string) getenv('DB_DATABASE'), '_pruebas')) {
            $this->fail('Por seguridad, la base de pruebas debe llamarse *_pruebas.');
        }

        parent::setUp();
    }

    /** Ejecuta $accion en un savepoint y exige que PostgreSQL la rechace con la restricción indicada. */
    protected function assertViola(string $restriccion, Closure $accion): void
    {
        try {
            DB::transaction($accion);
        } catch (QueryException $e) {
            $this->assertSame(
                $restriccion,
                $this->restriccionDe($e),
                'Restricción inesperada: '.$e->getMessage()
            );

            return;
        }
        $this->fail("PostgreSQL aceptó una operación que debía violar {$restriccion}.");
    }

    private function restriccionDe(QueryException $e): ?string
    {
        // Mensajes de PostgreSQL: ... constraint "nombre" / ... violates ... "nombre"
        if (preg_match('/constraint "([^"]+)"/', $e->getMessage(), $m)) {
            return $m[1];
        }

        return null;
    }
}
