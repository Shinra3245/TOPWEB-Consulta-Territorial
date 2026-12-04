<?php

namespace App\Auth;

use RuntimeException;

/** Error de identidad con estado HTTP y código estable (mismos códigos que la API FastAPI previa). */
final class ErrorAutenticacion extends RuntimeException
{
    public function __construct(public readonly int $estado, public readonly string $codigo, string $mensaje)
    {
        parent::__construct($mensaje);
    }

    public static function requerida(): self
    {
        return new self(401, 'AUTH_REQUIRED', 'Se requiere autenticación para acceder a este recurso.');
    }

    public static function invalida(string $mensaje = 'El token de autenticación no es válido o ha vencido.'): self
    {
        return new self(401, 'AUTH_INVALID', $mensaje);
    }

    public static function noDisponible(string $mensaje = 'El servicio de identidad no está disponible.'): self
    {
        return new self(503, 'AUTH_UNAVAILABLE', $mensaje);
    }

    public static function dependencia(): self
    {
        return new self(503, 'DEPENDENCY_UNAVAILABLE', 'La base de datos no está disponible.');
    }

    public static function correoNoVerificado(): self
    {
        return new self(403, 'EMAIL_NOT_VERIFIED', 'Debe verificar su correo electrónico antes de usar el sistema.');
    }

    public static function prohibido(string $mensaje): self
    {
        return new self(403, 'FORBIDDEN', $mensaje);
    }
}
