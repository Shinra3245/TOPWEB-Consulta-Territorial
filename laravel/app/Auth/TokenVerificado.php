<?php

namespace App\Auth;

final class TokenVerificado
{
    public function __construct(
        public readonly string $uid,
        public readonly ?string $correo = null,
        public readonly ?string $nombre = null,
    ) {}
}
