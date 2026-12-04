<?php

namespace App\Providers;

use App\Auth\ErrorAutenticacion;
use App\Auth\ProveedorCertificados;
use App\Auth\ProveedorCertificadosGoogle;
use App\Auth\VerificadorTokenFirebase;
use App\Support\ConfiguracionSegura;
use Illuminate\Support\Facades\URL;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    public function register(): void
    {
        $this->app->singleton(ProveedorCertificados::class, fn ($app) => new ProveedorCertificadosGoogle(
            $app['cache']->store(), (string) config('services.firebase.certificados_url'),
        ));
        $this->app->bind(VerificadorTokenFirebase::class, function ($app) {
            $proyecto = (string) config('services.firebase.project_id');
            if ($proyecto === '') {
                throw ErrorAutenticacion::noDisponible('El servicio de autenticación no está configurado.');
            }

            return new VerificadorTokenFirebase($proyecto, $app->make(ProveedorCertificados::class));
        });
    }

    public function boot(): void
    {
        // Fuera de desarrollo, la aplicación se niega a arrancar con configuración insegura.
        ConfiguracionSegura::exigir([
            'entorno' => (string) config('app.env'),
            'debug' => (bool) config('app.debug'),
            'clave' => config('app.key'),
            'conexion' => config('database.default'),
            'url' => config('app.url'),
        ]);

        // El origen público se configura explícitamente; no se confía en Host ni
        // en cabeceras X-Forwarded-* que podrían proceder de un cliente externo.
        if (in_array(config('app.env'), ['production', 'staging'], true)) {
            URL::useOrigin(rtrim((string) config('app.url'), '/'));
            URL::forceHttps();
        }
    }
}
