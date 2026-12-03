<?php
declare(strict_types=1);

/**
 * Servidor de previsualización aislada del prototipo Blade/CSS.
 * Uso desde la raíz del repositorio:
 *   php -S 127.0.0.1:8088 prototipos/atlas-blade/preview/server.php
 */
require_once __DIR__ . '/blade_render.php';

$rootDir = dirname(__DIR__);
$publicDir = $rootDir . '/public';
$viewsDir = $rootDir . '/resources/views';

$uriPath = parse_url($_SERVER['REQUEST_URI'] ?? '/', PHP_URL_PATH) ?: '/';
$cleanPath = '/' . ltrim($uriPath, '/');

if ($cleanPath === '/favicon.ico') {
    http_response_code(204);
    exit;
}

// Servir archivos estáticos desde public/
if (str_starts_with($cleanPath, '/css/') || str_starts_with($cleanPath, '/js/')) {
    $realPublic = realpath($publicDir);
    $candidate = realpath($publicDir . $cleanPath);
    if ($realPublic !== false && $candidate !== false && str_starts_with($candidate, $realPublic . DIRECTORY_SEPARATOR) && is_file($candidate)) {
        $ext = pathinfo($candidate, PATHINFO_EXTENSION);
        $mime = match ($ext) {
            'css' => 'text/css; charset=UTF-8',
            'js' => 'application/javascript; charset=UTF-8',
            default => 'application/octet-stream',
        };
        header('Content-Type: ' . $mime);
        readfile($candidate);
        exit;
    }
    http_response_code(404);
    header('Content-Type: text/plain; charset=UTF-8');
    echo "Archivo no encontrado\n";
    exit;
}

$renderer = new StandaloneBladeRenderer($viewsDir);
$routes = [
    'inicio' => '/',
    'consulta' => '/consulta',
];

header('Content-Type: text/html; charset=UTF-8');

if ($cleanPath === '/' || $cleanPath === '/inicio') {
    echo $renderer->render('pages.inicio', [
        'headerContext' => 'landing',
        'currentPage' => 'inicio',
        'showFooter' => true,
        'assetBase' => '',
        'routes' => $routes,
    ]);
    exit;
}

if ($cleanPath === '/consulta') {
    echo $renderer->render('pages.consulta-estructura', [
        'headerContext' => 'workspace',
        'currentPage' => 'consulta',
        'showFooter' => false,
        'assetBase' => '',
        'routes' => $routes,
    ]);
    exit;
}

http_response_code(404);
echo '<!doctype html><html lang="es"><head><meta charset="UTF-8"><title>Vista no encontrada</title></head><body>';
echo '<h1>Vista no encontrada</h1><p>Rutas disponibles en este prototipo: <a href="/">/</a> y <a href="/consulta">/consulta</a>.</p>';
echo '</body></html>';
