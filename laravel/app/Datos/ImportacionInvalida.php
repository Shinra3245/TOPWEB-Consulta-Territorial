<?php

namespace App\Datos;

use RuntimeException;

/** Lote rechazado: hasta MAX_ERRORES errores por fila y el total encontrado. Nada se escribió. */
final class ImportacionInvalida extends RuntimeException
{
    public function __construct(public readonly array $errores, public readonly int $total)
    {
        parent::__construct('Importación inválida.');
    }
}
