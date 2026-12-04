<?php

namespace App\Datos;

use Illuminate\Support\Arr;
use Illuminate\Support\ConfigurationUrlParser;
use Throwable;

/**
 * Decide, fail-closed, si una conexión pgsql apunta SOLO a este equipo.
 *
 * Analiza la configuración EFECTIVA que usa Laravel: `url`/DB_URL resuelta con
 * ConfigurationUrlParser (los parámetros de la query prevalecen y se decodifican),
 * cada variante `read`/`write`/`direct` (también listas), y `host` como lista.
 * Los valores que Laravel interpola en el DSN de PDO se validan con listas blancas
 * estrictas para impedir inyectar `;host=...`. Si el host queda vacío, libpq usaría
 * PGHOST/PGSERVICE: se evalúan; PGHOSTADDR, PGSERVICE y PGSERVICEFILE se rechazan.
 *
 * Devuelve null si es local, o un motivo genérico (sin valores ni credenciales).
 */
final class DestinoLocal
{
    private const HOSTS_LOCALES = ['localhost', '127.0.0.1', '::1'];

    /** Claves que PostgresConnector interpola en el DSN (además de host). */
    private const CLAVES_DSN = [
        'database' => '/^[A-Za-z0-9_.-]{1,63}$/',
        'connect_via_database' => '/^[A-Za-z0-9_.-]{1,63}$/',
        'port' => '/^[0-9]{1,5}$/',
        'connect_via_port' => '/^[0-9]{1,5}$/',
        'charset' => '/^[A-Za-z0-9_-]{1,32}$/',
        'sslmode' => '/^(disable|allow|prefer|require|verify-ca|verify-full)$/',
        'sslcert' => '/^[A-Za-z0-9_\/.-]{1,255}$/',
        'sslkey' => '/^[A-Za-z0-9_\/.-]{1,255}$/',
        'sslrootcert' => '/^[A-Za-z0-9_\/.-]{1,255}$/',
        'keepalives' => '/^[0-9]{1,6}$/',
        'keepalives_idle' => '/^[0-9]{1,6}$/',
        'keepalives_interval' => '/^[0-9]{1,6}$/',
        'keepalives_count' => '/^[0-9]{1,6}$/',
        'application_name' => '/^[A-Za-z0-9_ .-]{0,63}$/',
    ];

    /** Variables de libpq que redefinen el destino sin pasar por la configuración. */
    private const ENTORNO_PROHIBIDO = ['PGHOSTADDR', 'PGSERVICE', 'PGSERVICEFILE', 'PGSYSCONFDIR'];

    /**
     * @param  array<string, mixed>  $config  database.connections.<nombre>
     * @param  array<string, string|false>  $entorno  variables de entorno (getenv())
     */
    public static function motivoRechazo(array $config, array $entorno): ?string
    {
        if (($config['driver'] ?? null) !== 'pgsql') {
            return 'la conexión no es pgsql';
        }
        foreach (self::ENTORNO_PROHIBIDO as $var) {
            if (($entorno[$var] ?? '') !== '' && ($entorno[$var] ?? false) !== false) {
                return "la variable de entorno {$var} puede redirigir la conexión";
            }
        }

        try {
            $base = (new ConfigurationUrlParser)->parseConfiguration($config);
        } catch (Throwable) {
            return 'DB_URL/url no se pudo interpretar';
        }
        if (! is_array($base)) {
            return 'configuración no interpretable';
        }

        try {
            $variantes = self::variantes($base);
        } catch (Throwable) {
            return 'configuración read/write/direct no interpretable';
        }

        foreach ($variantes as $efectiva) {
            if (($m = self::revisar($efectiva, $entorno)) !== null) {
                return $m;
            }
        }

        return null;
    }

    /** @return list<array<string, mixed>> */
    private static function variantes(array $base): array
    {
        $sin = Arr::except($base, ['read', 'write', 'direct']);
        $lista = [$sin];
        foreach (['read', 'write', 'direct'] as $tipo) {
            if (! array_key_exists($tipo, $base)) {
                continue;
            }
            $v = $base[$tipo];
            if (! is_array($v)) {
                throw new \InvalidArgumentException('variante inválida');
            }
            foreach (isset($v[0]) ? $v : [$v] as $parcial) {
                if (! is_array($parcial)) {
                    throw new \InvalidArgumentException('variante inválida');
                }
                // Una variante también puede traer su propia url.
                $parcial = (new ConfigurationUrlParser)->parseConfiguration($parcial);
                $lista[] = array_merge($sin, $parcial);
            }
        }

        return $lista;
    }

    private static function revisar(array $c, array $entorno): ?string
    {
        foreach (self::CLAVES_DSN as $clave => $patron) {
            if (! array_key_exists($clave, $c) || $c[$clave] === null) {
                continue;
            }
            if (! is_scalar($c[$clave]) || ! preg_match($patron, (string) $c[$clave])) {
                return "el valor de {$clave} no es válido para una conexión local";
            }
        }

        $hosts = array_key_exists('host', $c) ? Arr::wrap($c['host']) : [];
        $hosts = array_filter($hosts, fn ($h) => $h !== null && $h !== '');
        if ($hosts === []) {
            // Sin host, libpq usa PGHOST o el socket Unix por omisión.
            $pghost = $entorno['PGHOST'] ?? false;
            if ($pghost === false || $pghost === '') {
                return null;
            }
            $hosts = [$pghost];
        }

        foreach ($hosts as $h) {
            if (! is_string($h) || ! self::hostLocal($h)) {
                return 'el host no es local';
            }
        }

        return null;
    }

    /** Un solo host exacto: loopback o ruta absoluta de socket sin separadores ni espacios. */
    private static function hostLocal(string $h): bool
    {
        if (in_array($h, self::HOSTS_LOCALES, true) || $h === '[::1]') {
            return true;
        }

        return (bool) preg_match('#^/[A-Za-z0-9_/.-]{0,255}$#', $h) && ! str_contains($h, '..');
    }
}
