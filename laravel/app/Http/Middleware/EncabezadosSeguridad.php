<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

class EncabezadosSeguridad
{
    public function handle(Request $request, Closure $next): Response
    {
        $respuesta = $next($request);

        $respuesta->headers->set('X-Content-Type-Options', 'nosniff');
        $respuesta->headers->set('X-Frame-Options', 'DENY');
        $respuesta->headers->set('Referrer-Policy', 'strict-origin-when-cross-origin');
        $respuesta->headers->set('Permissions-Policy', 'camera=(), microphone=(), geolocation=()');

        // CSP mínima por ruta:
        // - /acceso: orígenes estrictos del SDK web de Firebase Auth.
        // - /consulta: orígenes estrictos de Firebase Auth + teselas OpenStreetMap para Leaflet autohospedado.
        // - Resto de rutas: default-src 'self' puro.
        if ($request->is('consulta')) {
            $csp = "default-src 'self'; script-src 'self' https://www.gstatic.com; connect-src 'self' https://identitytoolkit.googleapis.com https://securetoken.googleapis.com; img-src 'self' https://tile.openstreetmap.org; frame-ancestors 'none'; base-uri 'self'; form-action 'self'";
        } elseif ($request->is('acceso')) {
            $csp = "default-src 'self'; script-src 'self' https://www.gstatic.com; connect-src 'self' https://identitytoolkit.googleapis.com https://securetoken.googleapis.com; frame-ancestors 'none'; base-uri 'self'; form-action 'self'";
        } else {
            $csp = "default-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'";
        }

        $respuesta->headers->set('Content-Security-Policy', $csp);
        if ($request->isSecure()) {
            $respuesta->headers->set('Strict-Transport-Security', 'max-age=31536000');
        }

        return $respuesta;
    }
}
