<?php
declare(strict_types=1);

/**
 * Validación de sintaxis PHP, compilación Blade y controles básicos de accesibilidad HTML.
 * Uso: php prototipos/atlas-blade/preview/validar.php
 */
require_once __DIR__ . '/blade_render.php';

$rootDir = dirname(__DIR__);
$viewsDir = $rootDir . '/resources/views';
$previewDir = $rootDir . '/preview';

$errors = [];
$checks = 0;

// 1. Verificar sintaxis PHP de scripts en preview/
foreach (glob($previewDir . '/*.php') ?: [] as $phpFile) {
    $checks++;
    $cmd = 'php -l ' . escapeshellarg($phpFile) . ' 2>&1';
    exec($cmd, $out, $code);
    if ($code !== 0) {
        $errors[] = "Sintaxis PHP inválida en {$phpFile}: " . implode(' ', $out);
    }
    $out = [];
}

// 2. Compilar cada plantilla .blade.php y verificar sintaxis PHP generada
$renderer = new StandaloneBladeRenderer($viewsDir);
$it = new RecursiveIteratorIterator(new RecursiveDirectoryIterator($viewsDir));
$tmpDir = sys_get_temp_dir() . '/atlas_blade_lint_' . getmypid();
@mkdir($tmpDir, 0700, true);

foreach ($it as $file) {
    if (!$file->isFile() || !str_ends_with($file->getFilename(), '.blade.php')) {
        continue;
    }
    $checks++;
    $compiled = $renderer->compileSource((string)file_get_contents($file->getPathname()));
    $tmpFile = $tmpDir . '/' . md5($file->getPathname()) . '.php';
    file_put_contents($tmpFile, $compiled);
    exec('php -l ' . escapeshellarg($tmpFile) . ' 2>&1', $out, $code);
    if ($code !== 0) {
        $errors[] = "Blade compilado inválido en {$file->getPathname()}: " . implode(' ', $out);
    }
    @unlink($tmpFile);
    $out = [];
}
@rmdir($tmpDir);

// 3. Renderizar páginas y verificar estructura HTML / accesibilidad básica
$pages = [
    'pages.inicio' => [
        'headerContext' => 'landing',
        'currentPage' => 'inicio',
        'showFooter' => true,
        'assetBase' => '',
        'routes' => ['inicio' => '/', 'consulta' => '/consulta'],
    ],
    'pages.consulta-estructura' => [
        'headerContext' => 'workspace',
        'currentPage' => 'consulta',
        'showFooter' => false,
        'assetBase' => '',
        'routes' => ['inicio' => '/', 'consulta' => '/consulta'],
    ],
];

foreach ($pages as $view => $data) {
    $checks++;
    $html = $renderer->render($view, $data);

    if (!str_contains($html, '<html lang="es">')) {
        $errors[] = "{$view}: falta atributo lang=\"es\" en <html>.";
    }
    if (!str_contains($html, 'class="skip-link"')) {
        $errors[] = "{$view}: falta enlace skip-link.";
    }
    if (!str_contains($html, '<main id="main-content"')) {
        $errors[] = "{$view}: falta landmark <main id=\"main-content\">.";
    }
    if (preg_match_all('/<h1\b/i', $html) !== 1) {
        $errors[] = "{$view}: debe tener exactamente un <h1>.";
    }
    if (!str_contains($html, '<nav id="primary-navigation" aria-label=')) {
        $errors[] = "{$view}: falta <nav> con aria-label.";
    }
    if (preg_match('/@extends|@section|@include|@yield|\{\{|\{!!/', $html)) {
        $errors[] = "{$view}: quedaron directivas Blade sin compilar en el HTML renderizado.";
    }
}

if ($errors !== []) {
    fwrite(STDERR, "VALIDACION FALLIDA:\n - " . implode("\n - ", $errors) . "\n");
    exit(1);
}

echo "OK: {$checks} comprobaciones de sintaxis PHP, compilacion Blade y estructura HTML/a11y superadas.\n";
exit(0);
