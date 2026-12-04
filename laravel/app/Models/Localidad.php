<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;

/**
 * Localidad identificada por CVEGEO (texto de nueve dígitos; nunca entero).
 * Coordenadas numeric(10,7): se leen como cadena decimal para no perder precisión.
 */
class Localidad extends Model
{
    public $timestamps = false;

    protected $table = 'localidades';

    protected $fillable = ['clave_oficial', 'nombre', 'municipio', 'latitud', 'longitud'];

    protected function casts(): array
    {
        return ['clave_oficial' => 'string', 'latitud' => 'decimal:7', 'longitud' => 'decimal:7'];
    }

    public function tieneCoordenadas(): bool
    {
        return $this->latitud !== null && $this->longitud !== null;
    }

    public function observaciones(): HasMany
    {
        return $this->hasMany(Observacion::class);
    }
}
