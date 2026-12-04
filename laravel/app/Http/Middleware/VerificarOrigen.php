<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

class VerificarOrigen
{
    public function handle(Request $request, Closure $next): Response
    {
        if (! app()->environment(['production', 'staging']) || $request->is('salud')) {
            return $next($request);
        }

        $esperado = config('services.origin_shared_secret');
        $recibido = $request->header('X-CT-Origin-Key');
        if (! is_string($esperado) || strlen($esperado) < 32 || ! is_string($recibido) || ! hash_equals($esperado, $recibido)) {
            return response()->json(['error' => 'ORIGIN_FORBIDDEN'], 403)->header('Cache-Control', 'no-store');
        }

        return $next($request);
    }
}
