<?php

namespace App\Http\Api;

use RuntimeException;

/** Error de negocio de la API con el cuerpo del contrato `{error, message, details?}`. */
final class ErrorApi extends RuntimeException
{
    public function __construct(public readonly int $estado, public readonly string $codigo, string $mensaje, public readonly mixed $detalles = null)
    {
        parent::__construct($mensaje);
    }

    public static function cuerpo(string $codigo, string $mensaje, mixed $detalles = null): array
    {
        return ['error' => $codigo, 'message' => $mensaje] + ($detalles === null ? [] : ['details' => $detalles]);
    }
}
