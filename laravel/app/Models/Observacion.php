<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

/**
 * Valor de un indicador para una localidad y periodo, con fuente obligatoria.
 * DISPONIBLE: valor entero >= 0 (cero es dato). Otros estados: valor null y nota obligatoria.
 * Las reglas se imponen en PostgreSQL (CHECK/UNIQUE/FK); aquí solo se describen.
 */
class Observacion extends Model
{
    public const DISPONIBLE = 'DISPONIBLE';

    public const ESTADOS = ['DISPONIBLE', 'SIN_DATO', 'RESERVADO', 'NO_APLICA'];

    public $timestamps = false;

    protected $table = 'observaciones';

    protected $fillable = ['localidad_id', 'indicador_id', 'fuente_id', 'periodo', 'valor', 'estado', 'nota'];

    protected function casts(): array
    {
        return ['periodo' => 'integer', 'valor' => 'integer'];
    }

    public function localidad(): BelongsTo
    {
        return $this->belongsTo(Localidad::class);
    }

    public function indicador(): BelongsTo
    {
        return $this->belongsTo(Indicador::class);
    }

    public function fuente(): BelongsTo
    {
        return $this->belongsTo(Fuente::class);
    }
}
