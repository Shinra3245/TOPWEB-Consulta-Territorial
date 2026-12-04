<?php

namespace Tests\Support;

/** Ubica los CSV versionados y crea copias mutadas en un directorio temporal (nunca modifica los originales). */
final class DatosT02
{
    public static function dir(): string
    {
        return rtrim(getenv('TOPWEB_DATASET_DIR') ?: dirname(__DIR__, 3).'/docs/semana-1', '/');
    }

    public static function catalogo(): string
    {
        return self::dir().'/catalogo-20-localidades.csv';
    }

    public static function coordenadas(): string
    {
        return self::dir().'/coordenadas-20-localidades.csv';
    }

    /** @param callable(list<string>): list<string> $mutar  recibe y devuelve líneas */
    public static function copia(string $original, callable $mutar): string
    {
        $lineas = file($original, FILE_IGNORE_NEW_LINES);
        $ruta = tempnam(sys_get_temp_dir(), 't02').'.csv';
        file_put_contents($ruta, implode("\n", $mutar($lineas))."\n");

        return $ruta;
    }
}
