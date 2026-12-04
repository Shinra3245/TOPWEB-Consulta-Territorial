<?php

namespace App\Auth;

final class TokenVerificado
{
    public function __construct(
        public readonly string $uid,
        public readonly ?string $correo = null,
        public readonly ?string $nombre = null,
        /** Solo true si el claim `email_verified` es exactamente el booleano true (nunca "true", 1 ni ausente). */
        public readonly bool $correoVerificado = false,
        /** `firebase.sign_in_provider` del token (p. ej. "password", "google.com") o null si falta o no es cadena. */
        public readonly ?string $proveedor = null,
    ) {}
}
