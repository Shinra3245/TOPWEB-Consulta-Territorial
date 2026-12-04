<?php

namespace Tests\Support;

use App\Auth\ProveedorCertificados;

/**
 * Emisor de ID tokens SIMULADOS para pruebas: genera en memoria un par RSA y un
 * certificado autofirmado efímeros. No usa Firebase real, ATLAS ni claves guardadas.
 */
final class FirebaseSimulado implements ProveedorCertificados
{
    public const PROYECTO = 'proyecto-simulado-pruebas';

    public const KID = 'kid-simulado';

    private static ?array $par = null;

    public static function par(): array
    {
        if (self::$par === null) {
            $privada = openssl_pkey_new(['private_key_bits' => 2048, 'private_key_type' => OPENSSL_KEYTYPE_RSA]);
            $csr = openssl_csr_new(['commonName' => 'simulado.invalid'], $privada, ['digest_alg' => 'sha256']);
            openssl_x509_export(openssl_csr_sign($csr, null, $privada, 1, ['digest_alg' => 'sha256']), $cert);
            self::$par = [$privada, $cert];
        }

        return self::$par;
    }

    public function certificados(): array
    {
        return [self::KID => self::par()[1]];
    }

    public static function claims(array $cambios = []): array
    {
        $ahora = time();

        return array_merge([
            'iss' => 'https://securetoken.google.com/'.self::PROYECTO,
            'aud' => self::PROYECTO,
            'sub' => 'uid-simulado-1',
            'iat' => $ahora - 60,
            'auth_time' => $ahora - 60,
            'exp' => $ahora + 3600,
            'email' => 'persona@ejemplo.test',
            'email_verified' => true,
            'firebase' => ['sign_in_provider' => 'password'],
        ], $cambios);
    }

    public static function token(array $cambios = [], array $cabecera = [], $privada = null): string
    {
        $b = fn (string $s) => rtrim(strtr(base64_encode($s), '+/', '-_'), '=');
        $h = $b(json_encode(array_merge(['alg' => 'RS256', 'kid' => self::KID, 'typ' => 'JWT'], $cabecera)));
        $claims = array_filter(self::claims($cambios), fn ($v) => $v !== '__omitir__');
        $p = $b(json_encode($claims));
        openssl_sign("{$h}.{$p}", $firma, $privada ?? self::par()[0], OPENSSL_ALGO_SHA256);

        return "{$h}.{$p}.".$b($firma);
    }
}
