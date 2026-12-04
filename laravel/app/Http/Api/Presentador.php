<?php

namespace App\Http\Api;

use App\Models\Fuente;
use App\Models\Indicador;
use App\Models\Localidad;
use App\Models\Observacion;

/** Formas de respuesta idénticas a los esquemas Pydantic de la API FastAPI previa. Sin cálculos derivados. */
final class Presentador
{
    public static function localidad(Localidad $l): array
    {
        return [
            'clave_oficial' => (string) $l->clave_oficial,
            'nombre' => $l->nombre,
            'municipio' => $l->municipio,
            'latitud' => $l->latitud === null ? null : (float) $l->latitud,
            'longitud' => $l->longitud === null ? null : (float) $l->longitud,
            'id' => (int) $l->id,
        ];
    }

    public static function fuente(Fuente $f): array
    {
        return [
            'codigo' => $f->codigo,
            'institucion' => $f->institucion,
            'titulo' => $f->titulo,
            'enlace' => $f->enlace,
            'edicion' => $f->edicion,
            'fecha_consulta' => $f->fecha_consulta?->toDateString(),
        ];
    }

    public static function indicador(Indicador $i): array
    {
        return ['clave' => $i->clave, 'descripcion' => $i->descripcion, 'unidad' => $i->unidad, 'universo' => $i->universo];
    }

    /** Unidad y universo se copian del indicador; valor null solo si el estado no es DISPONIBLE (cero es dato). */
    public static function observacion(Observacion $o): array
    {
        return [
            'indicador' => $o->indicador->clave,
            'unidad' => $o->indicador->unidad,
            'periodo' => (int) $o->periodo,
            'valor' => $o->valor === null ? null : (int) $o->valor,
            'estado' => $o->estado,
            'fuente' => $o->fuente->codigo,
            'universo' => $o->indicador->universo,
            'nota' => $o->nota,
        ];
    }
}
