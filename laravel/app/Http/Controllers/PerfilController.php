<?php

namespace App\Http\Controllers;

use App\Models\Usuario;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class PerfilController extends Controller
{
    /**
     * Devuelve la identidad y el rol resueltos exclusivamente en el servidor desde la tabla `usuarios`.
     * No devuelve ni registra tokens ni credenciales.
     */
    public function mostrar(Request $request): JsonResponse
    {
        /** @var Usuario $usuario */
        $usuario = $request->attributes->get('usuario');

        return response()
            ->json([
                'uid' => $usuario->firebase_uid,
                'nombre' => $usuario->nombre,
                'correo' => $usuario->correo,
                'rol' => $usuario->rol,
            ])
            ->header('Cache-Control', 'no-store, private');
    }
}
