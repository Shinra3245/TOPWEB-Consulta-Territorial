<?php

namespace App\Providers;

use App\Support\ConfiguracionSegura;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    public function register(): void
    {
        //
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
    }
}
