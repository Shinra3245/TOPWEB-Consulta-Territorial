<?php

namespace Tests\Postgres;

use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;

class MigracionesTest extends PostgresTestCase
{
    private const TABLAS = ['usuarios', 'localidades', 'indicadores', 'fuentes', 'observaciones'];

    private function restricciones(): array
    {
        return collect(DB::select(<<<'SQL'
            SELECT conname FROM pg_constraint c JOIN pg_namespace n ON n.oid = c.connamespace
            WHERE n.nspname = current_schema() AND conname NOT LIKE '%_pkey'
            UNION SELECT indexname FROM pg_indexes WHERE schemaname = current_schema() AND indexname NOT LIKE '%_pkey'
            ORDER BY 1
        SQL))->pluck('conname')->all();
    }

    public function test_migrar_revertir_y_reaplicar_deja_el_mismo_esquema(): void
    {
        Artisan::call('migrate:fresh', ['--force' => true]);
        foreach (self::TABLAS as $tabla) {
            $this->assertTrue(Schema::hasTable($tabla), "Falta {$tabla}");
        }
        $antes = $this->restricciones();
        $this->assertContains('ck_observaciones_valor_segun_estado', $antes);
        $this->assertContains('uq_usuarios_correo_lower', $antes);

        Artisan::call('migrate:rollback', ['--force' => true, '--step' => 5]);
        foreach (self::TABLAS as $tabla) {
            $this->assertFalse(Schema::hasTable($tabla), "{$tabla} sobrevivió al rollback");
        }

        Artisan::call('migrate', ['--force' => true]);
        $this->assertSame($antes, $this->restricciones());
    }

    public function test_tipos_criticos_del_esquema(): void
    {
        Artisan::call('migrate:fresh', ['--force' => true]);
        $tipos = collect(DB::select(<<<'SQL'
            SELECT table_name || '.' || column_name AS col, data_type, numeric_precision, numeric_scale
            FROM information_schema.columns WHERE table_schema = current_schema()
        SQL))->keyBy('col');

        $this->assertSame('character varying', $tipos['localidades.clave_oficial']->data_type);
        $this->assertSame([10, 7], [$tipos['localidades.latitud']->numeric_precision, $tipos['localidades.latitud']->numeric_scale]);
        $this->assertSame('bigint', $tipos['observaciones.valor']->data_type);
        $this->assertSame('timestamp with time zone', $tipos['usuarios.creado_en']->data_type);
        $this->assertFalse($tipos->has('usuarios.password'), 'No debe existir columna de contraseña');
    }
}
