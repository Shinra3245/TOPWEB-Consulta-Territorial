<?php

use App\Http\Api\ErrorApi;
use App\Http\Middleware\AutenticarFirebase;
use App\Http\Middleware\EncabezadosSeguridad;
use App\Http\Middleware\ExigirRol;
use App\Http\Middleware\LimitarCuerpo;
use App\Http\Middleware\VerificarOrigen;
use App\Support\ReporteErrorBaseDatos;
use Illuminate\Foundation\Application;
use Illuminate\Foundation\Configuration\Exceptions;
use Illuminate\Foundation\Configuration\Middleware;
use Illuminate\Http\Request;
use Symfony\Component\HttpKernel\Exception\HttpExceptionInterface;

return Application::configure(basePath: dirname(__DIR__))
    ->withRouting(
        web: __DIR__.'/../routes/web.php',
        api: __DIR__.'/../routes/api.php',
        apiPrefix: 'api/v1',
        commands: __DIR__.'/../routes/console.php',
    )
    ->withMiddleware(function (Middleware $middleware): void {
        $middleware->prepend(VerificarOrigen::class);
        // Límite de cuerpo antes de todo: los middleware globales de Laravel leen el JSON antes de la autenticación.
        $middleware->prepend(LimitarCuerpo::class);
        $middleware->append(EncabezadosSeguridad::class);
        $middleware->alias([
            'firebase' => AutenticarFirebase::class,
            'rol' => ExigirRol::class,
        ]);
    })
    ->withExceptions(function (Exceptions $exceptions): void {
        $exceptions->report(fn (Throwable $e) => ReporteErrorBaseDatos::reportar($e));
        $exceptions->shouldRenderJsonWhen(
            fn (Request $request) => $request->is('api/*') || $request->expectsJson(),
        );
        // Cuerpo de error del contrato /api/v1: {error, message, details?}; sin trazas.
        $exceptions->render(fn (ErrorApi $e) => response()->json(ErrorApi::cuerpo($e->codigo, $e->getMessage(), $e->detalles), $e->estado));
        $exceptions->render(function (Throwable $e, Request $request) {
            if (! $request->is('api/*') || $e instanceof ErrorApi) {
                return null;
            }
            if ($e instanceof HttpExceptionInterface) {
                [$codigo, $mensaje] = match ($e->getStatusCode()) {
                    404 => ['NOT_FOUND', 'Recurso no encontrado.'],
                    405 => ['METHOD_NOT_ALLOWED', 'Método no permitido.'],
                    default => ['HTTP_ERROR', 'Error HTTP.'],
                };

                return response()->json(ErrorApi::cuerpo($codigo, $mensaje), $e->getStatusCode(), $e->getHeaders());
            }
            if (config('app.debug')) {
                return null;
            }

            return response()->json(ErrorApi::cuerpo('INTERNAL_ERROR', 'Error interno del servidor.'), 500);
        });
    })->create();
