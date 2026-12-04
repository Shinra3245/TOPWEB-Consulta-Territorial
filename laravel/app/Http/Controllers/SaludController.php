<?php

namespace App\Http\Controllers;

use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Log;
use Throwable;

class SaludController extends Controller
{
    /** Vida del proceso: no toca recursos externos. */
    public function vida(): JsonResponse
    {
        return $this->sinCache(response()->json([
            'estado' => 'ok',
            'servicio' => 'consulta-territorial',
        ]));
    }

    /** Disponibilidad de PostgreSQL: consulta real `select 1`; sin detalles internos al cliente. */
    public function baseDatos(): JsonResponse
    {
        try {
            DB::connection()->select('select 1');

            return $this->sinCache(response()->json(['estado' => 'ok', 'base_datos' => 'disponible']));
        } catch (Throwable $e) {
            Log::warning('Salud: base de datos no disponible', ['tipo' => $e::class]);

            return $this->sinCache(response()->json(['estado' => 'error', 'base_datos' => 'no_disponible'], 503));
        }
    }

    private function sinCache(JsonResponse $r): JsonResponse
    {
        $r->headers->set('Cache-Control', 'no-store');

        return $r;
    }
}
