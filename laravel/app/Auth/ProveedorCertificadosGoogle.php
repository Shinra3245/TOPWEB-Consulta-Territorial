<?php

namespace App\Auth;

use Illuminate\Contracts\Cache\Repository as Cache;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Log;
use Throwable;

/**
 * Descarga y cachea (según Cache-Control max-age) los certificados públicos de Firebase.
 * Son claves públicas: no requiere credenciales ni cuenta de servicio.
 */
final class ProveedorCertificadosGoogle implements ProveedorCertificados
{
    private const CLAVE_CACHE = 'firebase.certificados';

    private const TTL_POR_OMISION = 3600;

    public function __construct(private readonly Cache $cache, private readonly string $url) {}

    public function certificados(): array
    {
        $guardados = $this->cache->get(self::CLAVE_CACHE);
        if (is_array($guardados) && $guardados !== []) {
            return $guardados;
        }

        try {
            $respuesta = Http::timeout(5)->acceptJson()->get($this->url);
            $certs = $respuesta->successful() ? $respuesta->json() : null;
        } catch (Throwable $e) {
            $certs = null;
        }
        if (! is_array($certs) || $certs === [] || array_filter($certs, fn ($v, $k) => ! is_string($v) || ! is_string($k), ARRAY_FILTER_USE_BOTH) !== []) {
            Log::warning('auth_certificates_unavailable');
            throw ErrorAutenticacion::noDisponible();
        }

        $ttl = self::TTL_POR_OMISION;
        if (preg_match('/max-age=(\d+)/', (string) $respuesta->header('Cache-Control'), $m)) {
            $ttl = (int) $m[1];
        }
        if ($ttl > 0) {
            $this->cache->put(self::CLAVE_CACHE, $certs, $ttl);
        }

        return $certs;
    }
}
