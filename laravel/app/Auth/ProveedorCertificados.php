<?php

namespace App\Auth;

interface ProveedorCertificados
{
    /**
     * @return array<string, string> kid => certificado X.509 PEM (claves públicas)
     *
     * @throws ErrorAutenticacion 503 si no se pueden obtener
     */
    public function certificados(): array;
}
