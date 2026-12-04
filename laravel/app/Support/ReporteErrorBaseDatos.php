<?php

namespace App\Support;

use Illuminate\Database\QueryException;
use Illuminate\Support\Facades\Log;
use PDOException;
use Throwable;

final class ReporteErrorBaseDatos
{
    /** Reporta solo el tipo y SQLSTATE; nunca mensaje, SQL, parámetros ni cadena de conexión. */
    public static function reportar(Throwable $error): ?bool
    {
        for ($actual = $error; $actual; $actual = $actual->getPrevious()) {
            if ($actual instanceof QueryException || $actual instanceof PDOException) {
                $estado = $actual->errorInfo[0] ?? $actual->getCode();
                $estado = is_string($estado) && preg_match('/^[0-9A-Z]{5}$/D', $estado) ? $estado : null;
                Log::error('database_exception', ['sqlstate' => $estado]);

                return false; // Impide que Laravel registre el mensaje y la traza originales.
            }
        }

        return null; // Otros errores conservan el comportamiento normal de Laravel.
    }
}
