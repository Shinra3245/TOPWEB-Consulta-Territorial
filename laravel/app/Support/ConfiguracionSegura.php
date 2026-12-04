<?php

namespace App\Support;

use RuntimeException;

/**
 * Comprobaciones de configuración que deben cumplirse fuera de desarrollo.
 * Devuelve descripciones sin valores (nunca imprime claves ni contraseñas).
 */
final class ConfiguracionSegura
{
    /**
     * @param  array{entorno:string, debug:bool, clave:?string, conexion:?string, url:?string}  $c
     * @return list<string>
     */
    public static function problemas(array $c): array
    {
        if (! in_array($c['entorno'], ['production', 'staging'], true)) {
            return [];
        }

        $problemas = [];
        if ($c['debug']) {
            $problemas[] = 'APP_DEBUG debe ser false fuera de desarrollo.';
        }
        if (blank($c['clave'])) {
            $problemas[] = 'APP_KEY no está definida.';
        }
        if ($c['conexion'] !== 'pgsql') {
            $problemas[] = 'DB_CONNECTION debe ser pgsql.';
        }
        if (! str_starts_with((string) $c['url'], 'https://')) {
            $problemas[] = 'APP_URL debe usar https://.';
        }

        return $problemas;
    }

    public static function exigir(array $c): void
    {
        $problemas = self::problemas($c);
        if ($problemas !== []) {
            throw new RuntimeException('Configuración insegura: '.implode(' ', $problemas));
        }
    }
}
