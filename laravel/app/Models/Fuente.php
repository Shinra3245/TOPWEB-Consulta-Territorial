<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;

class Fuente extends Model
{
    public $timestamps = false;

    protected $table = 'fuentes';

    protected $fillable = ['codigo', 'institucion', 'titulo', 'enlace', 'edicion', 'fecha_consulta'];

    protected function casts(): array
    {
        return ['fecha_consulta' => 'immutable_date'];
    }

    public function observaciones(): HasMany
    {
        return $this->hasMany(Observacion::class);
    }
}
