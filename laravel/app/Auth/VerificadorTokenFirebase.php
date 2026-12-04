<?php

namespace App\Auth;

use Closure;

/**
 * Verifica ID tokens de Firebase (fail-closed), equivalente a backend/app/core/auth.py:
 * RS256 con `kid` conocido; firma contra el certificado público; `aud` = proyecto;
 * `iss` = https://securetoken.google.com/<proyecto>; `exp` futuro; `iat` y `auth_time`
 * pasados (números finitos, no booleanos); `sub` cadena de 1 a 128.
 * Los claims personalizados (p. ej. un "rol") se ignoran: el rol sale de PostgreSQL.
 */
final class VerificadorTokenFirebase
{
    public const EMISOR = 'https://securetoken.google.com/';

    /** @var Closure(): int|float */
    private Closure $reloj;

    public function __construct(
        private readonly string $proyecto,
        private readonly ProveedorCertificados $certificados,
        ?Closure $reloj = null,
    ) {
        $this->reloj = $reloj ?? fn () => time();
    }

    public function verificar(string $token): TokenVerificado
    {
        $partes = explode('.', $token);
        if (count($partes) !== 3) {
            throw ErrorAutenticacion::invalida();
        }
        [$h64, $p64, $f64] = $partes;
        $cabecera = $this->json($h64);
        if (($cabecera['alg'] ?? null) !== 'RS256' || ! is_string($cabecera['kid'] ?? null)) {
            throw ErrorAutenticacion::invalida();
        }

        $pem = $this->certificados->certificados()[$cabecera['kid']] ?? null;
        $firma = $this->b64($f64);
        $clave = is_string($pem) ? @openssl_pkey_get_public($pem) : false;
        if ($clave === false || $firma === null || openssl_verify("{$h64}.{$p64}", $firma, $clave, OPENSSL_ALGO_SHA256) !== 1) {
            throw ErrorAutenticacion::invalida();
        }

        $c = $this->json($p64);
        $ahora = ($this->reloj)();
        foreach (['exp', 'iat', 'auth_time'] as $t) {
            if (! (is_int($c[$t] ?? null) || is_float($c[$t] ?? null)) || ! is_finite((float) $c[$t])) {
                throw ErrorAutenticacion::invalida();
            }
        }
        if ($c['exp'] <= $ahora || $c['iat'] > $ahora || $c['auth_time'] > $ahora) {
            throw ErrorAutenticacion::invalida();
        }
        if (($c['aud'] ?? null) !== $this->proyecto || ($c['iss'] ?? null) !== self::EMISOR.$this->proyecto) {
            throw ErrorAutenticacion::invalida();
        }
        $sub = $c['sub'] ?? null;
        if (! is_string($sub) || strlen($sub) < 1 || strlen($sub) > 128) {
            throw ErrorAutenticacion::invalida();
        }

        return new TokenVerificado(
            $sub,
            is_string($c['email'] ?? null) ? $c['email'] : null,
            is_string($c['name'] ?? null) ? $c['name'] : null,
            ($c['email_verified'] ?? null) === true,
            is_array($c['firebase'] ?? null) && is_string($c['firebase']['sign_in_provider'] ?? null) ? $c['firebase']['sign_in_provider'] : null,
        );
    }

    private function b64(string $s): ?string
    {
        if ($s === '' || preg_match('/[^A-Za-z0-9_-]/', $s)) {
            return null;
        }
        $r = base64_decode(strtr($s, '-_', '+/'), true);

        return $r === false ? null : $r;
    }

    private function json(string $s): array
    {
        $crudo = $this->b64($s);
        $datos = $crudo === null ? null : json_decode($crudo, true);
        if (! is_array($datos) || array_is_list($datos)) {
            throw ErrorAutenticacion::invalida();
        }

        return $datos;
    }
}
