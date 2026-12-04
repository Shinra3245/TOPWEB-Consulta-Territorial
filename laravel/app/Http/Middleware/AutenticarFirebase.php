<?php

namespace App\Http\Middleware;

use App\Auth\ErrorAutenticacion;
use App\Auth\VerificadorTokenFirebase;
use App\Models\Usuario;
use Closure;
use Illuminate\Database\QueryException;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Log;
use PDOException;
use Symfony\Component\HttpFoundation\Response;

/**
 * Exige `Authorization: Bearer <ID token de Firebase>` y resuelve el usuario por UID en PostgreSQL.
 * UID sin registro → 403. El rol SOLO proviene de la tabla `usuarios`. Nunca registra el token.
 * El usuario resuelto queda en `$request->attributes->get('usuario')`.
 */
final class AutenticarFirebase
{
    public function handle(Request $request, Closure $next): Response
    {
        try {
            $request->attributes->set('usuario', $this->resolver($request));
        } catch (ErrorAutenticacion $e) {
            return self::respuesta($e);
        }

        return $next($request);
    }

    private function resolver(Request $request): Usuario
    {
        $cabecera = (string) $request->header('Authorization', '');
        if (trim($cabecera) === '') {
            throw ErrorAutenticacion::requerida();
        }
        if (! preg_match('/^Bearer\s+(\S+)\s*$/i', $cabecera, $m)) {
            throw ErrorAutenticacion::invalida("El encabezado de autorización debe tener el formato 'Bearer <token>'.");
        }

        $verificado = app(VerificadorTokenFirebase::class)->verificar($m[1]);

        try {
            $usuario = Usuario::query()->where('firebase_uid', $verificado->uid)->first();
        } catch (QueryException|PDOException) {
            Log::error('auth_database_error');
            throw ErrorAutenticacion::dependencia();
        }
        if ($usuario === null) {
            throw ErrorAutenticacion::prohibido('El usuario no está autorizado para usar este sistema.');
        }

        return $usuario;
    }

    public static function respuesta(ErrorAutenticacion $e): Response
    {
        $r = response()->json(['error' => $e->codigo, 'message' => $e->getMessage()], $e->estado);
        $r->headers->set('Cache-Control', 'no-store');
        if ($e->estado === 401) {
            $r->headers->set('WWW-Authenticate', 'Bearer');
        }

        return $r;
    }
}
