<?php
/**
 * Router de `php -S` para validar la colección Postman contra Laravel con Firebase SIMULADO.
 * Solo arranca si TOPWEB_POSTMAN_SIMULADO=1 y TOPWEB_POSTMAN_CERT apunta al certificado EFÍMERO
 * generado por preparar.php. Sustituye únicamente el proveedor de certificados públicos: el
 * verificador real (RS256, aud, iss, exp...) y los middleware `firebase`/`rol` se ejecutan sin cambios.
 * Nunca usar en un entorno hospedado ni con Firebase real.
 */

use App\Auth\ProveedorCertificados;
use Illuminate\Foundation\Application;
use Illuminate\Http\Request;

$cert = getenv('TOPWEB_POSTMAN_CERT');
if (PHP_SAPI !== 'cli-server' || getenv('TOPWEB_POSTMAN_SIMULADO') !== '1' || ! is_string($cert) || ! is_file($cert)) {
    http_response_code(500);
    exit("router de pruebas sin configurar\n");
}
$laravel = dirname(__DIR__, 3).'/laravel';
$ruta = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?: '/';
if ($ruta !== '/' && is_file($laravel.'/public'.$ruta)) {
    return false; // estáticos de public/
}
require $laravel.'/vendor/autoload.php';
/** @var Application $app */
$app = require $laravel.'/bootstrap/app.php';
$pem = (string) file_get_contents($cert);
$app->booted(function (Application $app) use ($pem) {
    $app->instance(ProveedorCertificados::class, new class($pem) implements ProveedorCertificados
    {
        public function __construct(private readonly string $pem) {}

        public function certificados(): array
        {
            return ['kid-postman-simulado' => $this->pem];
        }
    });
});
$app->handleRequest(Request::capture());
