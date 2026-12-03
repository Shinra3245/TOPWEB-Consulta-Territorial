<?php

namespace App\Http\Middleware;

use App\Auth\ErrorAutenticacion;
use App\Models\Usuario;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/** Uso: ->middleware(['firebase', 'rol:administrador']). Debe ir después de `firebase`. */
final class ExigirRol
{
    public function handle(Request $request, Closure $next, string ...$roles): Response
    {
        $usuario = $request->attributes->get('usuario');
        if (! $usuario instanceof Usuario) {
            // Mal configurado (falta `firebase` antes): se niega, nunca se deja pasar.
            return AutenticarFirebase::respuesta(ErrorAutenticacion::requerida());
        }
        if (! in_array($usuario->rol, $roles, true)) {
            return AutenticarFirebase::respuesta(ErrorAutenticacion::prohibido('Su rol no permite realizar esta operación.'));
        }

        return $next($request);
    }
}
