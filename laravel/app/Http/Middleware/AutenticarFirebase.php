<?php

namespace App\Http\Middleware;

use App\Auth\ErrorAutenticacion;
use App\Auth\TokenVerificado;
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
 * Exige además el claim `email_verified` === true (403 EMAIL_NOT_VERIFIED), también para cuentas ya registradas.
 * El usuario resuelto queda en `$request->attributes->get('usuario')`.
 * Modo `firebase:registro`: solo verifica token y correo (sin exigir fila en `usuarios`) y deja el token en
 * `$request->attributes->get('token_firebase')`; lo usa únicamente el alta explícita POST /api/v1/registro.
 */
final class AutenticarFirebase
{
    public function handle(Request $request, Closure $next, string $modo = 'usuario'): Response
    {
        try {
            $verificado = $this->verificarToken($request);
            if ($modo === 'registro') {
                $request->attributes->set('token_firebase', $verificado);
            } else {
                $request->attributes->set('usuario', $this->resolver($verificado));
            }
        } catch (ErrorAutenticacion $e) {
            return self::respuesta($e);
        }

        return $next($request);
    }

    private function verificarToken(Request $request): TokenVerificado
    {
        $cabecera = (string) $request->header('Authorization', '');
        if (trim($cabecera) === '') {
            throw ErrorAutenticacion::requerida();
        }
        if (! preg_match('/^Bearer\s+(\S+)\s*$/i', $cabecera, $m)) {
            throw ErrorAutenticacion::invalida("El encabezado de autorización debe tener el formato 'Bearer <token>'.");
        }

        $verificado = app(VerificadorTokenFirebase::class)->verificar($m[1]);
        if (! $verificado->correoVerificado) {
            throw ErrorAutenticacion::correoNoVerificado();
        }

        return $verificado;
    }

    private function resolver(TokenVerificado $verificado): Usuario
    {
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
