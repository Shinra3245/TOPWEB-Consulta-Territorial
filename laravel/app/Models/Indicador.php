<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;

class Indicador extends Model
{
    public $timestamps = false;

    protected $table = 'indicadores';

    protected $fillable = ['clave', 'descripcion', 'unidad', 'universo'];

    public function observaciones(): HasMany
    {
        return $this->hasMany(Observacion::class);
    }
}
