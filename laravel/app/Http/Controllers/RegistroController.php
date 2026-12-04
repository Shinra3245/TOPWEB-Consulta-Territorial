<?php

namespace App\Http\Controllers;

use App\Auth\TokenVerificado;
use App\Models\Usuario;
use Illuminate\Database\QueryException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Log;
use PDOException;

/**
 * Alta explícita e idempotente de una cuenta Firebase con correo VERIFICADO (lo exige `firebase:registro`).
 * - UID, correo y nombre salen SOLO del token verificado; el cuerpo de la petición se ignora por completo.
 * - Rol fijo `consulta` para cuentas nuevas. Una cuenta existente se devuelve tal cual (nunca se cambia su rol).
 * - Concurrencia: un único INSERT ... ON CONFLICT DO NOTHING; quien pierde la carrera lee la fila ganadora.
 * - Solo cuentas de correo y contraseña (`firebase.sign_in_provider` === "password"): el alta pública es la del formulario
 *   de /acceso. Otros proveedores (Google, teléfono, anónimo, personalizado…) → 403 PROVIDER_NOT_ALLOWED aunque traigan
 *   email_verified; sus cuentas siguen pudiendo provisionarse de forma administrativa y, si ya existen, acceden como siempre.
 * - No guarda contraseñas ni tokens.
 */
class RegistroController extends Controller
{
    public function registrar(Request $request): JsonResponse
    {
        if (! config('services.firebase.registro_publico')) {
            return $this->error(403, 'REGISTRATION_DISABLED', 'El registro público no está habilitado en este entorno.');
        }
        /** @var TokenVerificado $t */
        $t = $request->attributes->get('token_firebase');
        if ($t->proveedor !== 'password') {
            return $this->error(403, 'PROVIDER_NOT_ALLOWED', 'El registro público solo admite cuentas de correo y contraseña.');
        }
        $correo = is_string($t->correo) ? trim($t->correo) : '';
        if ($correo === '' || strlen($correo) > 320 || filter_var($correo, FILTER_VALIDATE_EMAIL) === false) {
            return $this->error(422, 'EMAIL_INVALID', 'El token no contiene un correo electrónico válido.');
        }
        $nombre = trim((string) $t->nombre);
        if ($nombre === '') {
            $nombre = strstr($correo, '@', true) ?: 'Usuario';
        }
        $nombre = mb_substr($nombre, 0, 200);

        try {
            $insertadas = DB::affectingStatement(
                'insert into usuarios (firebase_uid, nombre, correo, rol) values (?, ?, ?, ?) on conflict do nothing',
                [$t->uid, $nombre, $correo, Usuario::ROL_CONSULTA]
            );
            $usuario = Usuario::query()->where('firebase_uid', $t->uid)->first();
        } catch (QueryException|PDOException) {
            Log::error('registro_database_error');

            return $this->error(503, 'DEPENDENCY_UNAVAILABLE', 'La base de datos no está disponible.');
        }
        if ($usuario === null) {
            // El conflicto fue por el correo (índice único lower(correo)) con OTRO UID: no se fusionan cuentas.
            return $this->error(409, 'EMAIL_IN_USE', 'Ese correo ya está asociado a otra cuenta del sistema.');
        }

        return response()->json([
            'uid' => $usuario->firebase_uid,
            'nombre' => $usuario->nombre,
            'correo' => $usuario->correo,
            'rol' => $usuario->rol,
            'creado' => $insertadas === 1,
        ], $insertadas === 1 ? 201 : 200)->header('Cache-Control', 'no-store, private');
    }

    private function error(int $estado, string $codigo, string $mensaje): JsonResponse
    {
        return response()->json(['error' => $codigo, 'message' => $mensaje], $estado)->header('Cache-Control', 'no-store, private');
    }
}
