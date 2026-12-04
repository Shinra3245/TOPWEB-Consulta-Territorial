<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

/**
 * Usuario autorizado por UID de Firebase con rol de servidor.
 * No almacena contraseñas: la identidad la verifica Firebase (fase de autenticación pendiente).
 * El rol nunca debe asignarse desde datos enviados por el cliente: no es asignable en masa.
 */
class Usuario extends Model
{
    public const ROL_CONSULTA = 'consulta';

    public const ROL_ADMINISTRADOR = 'administrador';

    public const ROLES = [self::ROL_CONSULTA, self::ROL_ADMINISTRADOR];

    public const CREATED_AT = 'creado_en';

    public const UPDATED_AT = 'actualizado_en';

    protected $table = 'usuarios';

    protected $fillable = ['firebase_uid', 'nombre', 'correo'];

    protected function casts(): array
    {
        return ['creado_en' => 'immutable_datetime', 'actualizado_en' => 'immutable_datetime'];
    }

    public function esAdministrador(): bool
    {
        return $this->rol === self::ROL_ADMINISTRADOR;
    }
}
