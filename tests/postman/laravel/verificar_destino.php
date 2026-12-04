<?php
/**
 * Comprueba la configuración EFECTIVA de Laravel antes de migrar o cargar datos en el ensayo Newman.
 * Fase 1 (sin conexión): sin caché de configuración, conexión por omisión pgsql, DB_URL vacía y host/puerto/base
 * EXACTAMENTE los del contenedor efímero (TOPWEB_POSTMAN_ESPERADO_HOST/PUERTO/BASE). Fase 2 (--marca, solo si la 1 pasa):
 * conecta y exige que el comentario de la base coincida con TOPWEB_POSTMAN_MARCA, puesto en el contenedor recién creado.
 * Falla cerrado (código 3) e imprime solo el motivo: nunca la clave ni la URL.
 */
$laravel = dirname(__DIR__, 3).'/laravel';
require $laravel.'/vendor/autoload.php';
$app = require $laravel.'/bootstrap/app.php';

function rechazar(string $motivo): never
{
    fwrite(STDERR, "destino rechazado: {$motivo}\n");
    exit(3);
}
$esperado = ['host' => getenv('TOPWEB_POSTMAN_ESPERADO_HOST'), 'port' => getenv('TOPWEB_POSTMAN_ESPERADO_PUERTO'), 'database' => getenv('TOPWEB_POSTMAN_ESPERADO_BASE')];
foreach ($esperado as $k => $v) {
    if (! is_string($v) || $v === '') {
        rechazar("falta el valor esperado de {$k}");
    }
}
if (! in_array($esperado['host'], ['127.0.0.1', 'localhost', '::1'], true)) {
    rechazar('el host esperado no es local');
}
// Antes de arrancar: una caché de configuración prevalecería sobre el entorno.
if ($app->configurationIsCached()) {
    rechazar('hay caché de configuración ('.basename($app->getCachedConfigPath()).'); bórrela o no fije APP_CONFIG_CACHE');
}
try {
    $app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();
} catch (Throwable $e) {
    rechazar('Laravel no arrancó ('.$e::class.')');
}
$nombre = config('database.default');
if ($nombre !== 'pgsql') {
    rechazar('la conexión por omisión no es pgsql');
}
$c = (array) config("database.connections.{$nombre}");
if (($c['url'] ?? null) !== null && $c['url'] !== '') {
    rechazar('DB_URL está definida y prevalecería sobre DB_HOST/DB_PORT/DB_DATABASE');
}
foreach ($esperado as $k => $v) {
    if ((string) ($c[$k] ?? '') !== $v) {
        rechazar("{$k} efectivo distinto del contenedor efímero");
    }
}
if (in_array('--marca', $argv, true)) {
    $marca = getenv('TOPWEB_POSTMAN_MARCA');
    try {
        $leida = Illuminate\Support\Facades\DB::connection($nombre)
            ->selectOne("select shobj_description(oid, 'pg_database') as m from pg_database where datname = current_database()")->m ?? null;
    } catch (Throwable $e) {
        rechazar('no se pudo leer la marca ('.$e::class.')');
    }
    if (! is_string($marca) || strlen($marca) < 16 || ! hash_equals($marca, (string) $leida)) {
        rechazar('la base conectada no tiene la marca del contenedor efímero');
    }
}
echo "destino verificado: pgsql local {$esperado['host']}:{$esperado['port']}/{$esperado['database']}".(in_array('--marca', $argv, true) ? ' con marca' : '')."\n";
