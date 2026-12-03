<?php

namespace App\Console\Commands;

use App\Datos\CargaConflicto;
use App\Datos\CargadorDatasetT02;
use App\Datos\DatasetInvalido;
use App\Datos\DatasetT02;
use Illuminate\Console\Command;
use Illuminate\Database\Migrations\Migrator;
use Throwable;

/**
 * Carga explícita del dataset T02 versionado en docs/semana-1. Nunca se ejecuta sola
 * (ni en el arranque ni en migraciones) y no descarga datos.
 */
class CargarDatasetT02 extends Command
{
    protected $signature = 'datos:cargar-t02
        {--catalogo= : CSV de observaciones (por omisión docs/semana-1/catalogo-20-localidades.csv)}
        {--coordenadas= : CSV de coordenadas (por omisión docs/semana-1/coordenadas-20-localidades.csv)}
        {--solo-validar : valida los CSV sin conectarse a la base}
        {--sobrescribir : reemplaza filas existentes que difieran de la fuente (requiere autorización)}
        {--permitir-host-remoto : permite una base que no esté en localhost (no usar sin autorización)}';

    protected $description = 'Valida y carga (idempotente, en una transacción) el dataset T02 ITER 2020 de 20 localidades de Celaya';

    public function handle(Migrator $migrator): int
    {
        $dir = rtrim((string) (getenv('TOPWEB_DATASET_DIR') ?: base_path('../docs/semana-1')), '/');
        $catalogo = $this->option('catalogo') ?: "{$dir}/catalogo-20-localidades.csv";
        $coordenadas = $this->option('coordenadas') ?: "{$dir}/coordenadas-20-localidades.csv";

        try {
            $ds = DatasetT02::leer($catalogo, $coordenadas);
        } catch (DatasetInvalido $e) {
            $this->error('Dataset inválido; no se escribió nada:');
            foreach ($e->errores as $err) {
                $this->line("  - {$err}");
            }

            return 2;
        }
        $this->info(sprintf('Dataset válido: %d localidades, %d observaciones.', count($ds['localidades']), count($ds['observaciones'])));
        if ($this->option('solo-validar')) {
            return 0;
        }

        $conexion = config('database.default');
        if ($conexion !== 'pgsql') {
            $this->error('La carga solo se admite en PostgreSQL (DB_CONNECTION=pgsql).');

            return 2;
        }
        if (! self::hostEsLocal(config("database.connections.{$conexion}")) && ! $this->option('permitir-host-remoto')) {
            $this->error('La base no es local; se rechaza (use --permitir-host-remoto solo con autorización).');

            return 2;
        }

        try {
            $repositorio = $migrator->getRepository();
            $pendientes = $repositorio->repositoryExists()
                ? array_diff(array_keys($migrator->getMigrationFiles(database_path('migrations'))), $repositorio->getRan())
                : ['(sin tabla migrations)'];
        } catch (Throwable $e) {
            $this->error('No se pudo leer el estado de migraciones ('.class_basename($e).').');

            return 2;
        }
        if ($pendientes !== []) {
            $this->error("El esquema no está migrado; ejecute 'php artisan migrate'.");

            return 2;
        }

        try {
            $r = app(CargadorDatasetT02::class)->cargar($ds, (bool) $this->option('sobrescribir'));
        } catch (CargaConflicto $e) {
            $this->error('Conflicto; se revirtió todo: '.$e->getMessage());

            return 3;
        }
        $this->info('Insertados: '.json_encode($r['insertados']).'; sin cambio: '.json_encode($r['sin_cambio']).'; actualizados: '.json_encode($r['actualizados']));

        return 0;
    }

    /** Local = sin host, socket Unix o loopback. Revisa también DB_URL si existe. Nunca imprime credenciales. */
    public static function hostEsLocal(array $cfg): bool
    {
        $hosts = (array) ($cfg['host'] ?? null);
        if (! empty($cfg['url'])) {
            $hosts[] = parse_url((string) $cfg['url'], PHP_URL_HOST);
        }
        foreach ($hosts as $h) {
            $h = trim((string) $h, '[]');
            if (! ($h === '' || in_array($h, ['localhost', '127.0.0.1', '::1'], true) || str_starts_with($h, '/'))) {
                return false;
            }
        }

        return true;
    }
}
