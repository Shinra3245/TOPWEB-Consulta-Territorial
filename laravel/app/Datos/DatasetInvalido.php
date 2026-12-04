<?php

namespace App\Datos;

use RuntimeException;

final class DatasetInvalido extends RuntimeException
{
    /** @param list<string> $errores */
    public function __construct(public readonly array $errores)
    {
        parent::__construct(count($errores).' error(es) de validación');
    }
}
