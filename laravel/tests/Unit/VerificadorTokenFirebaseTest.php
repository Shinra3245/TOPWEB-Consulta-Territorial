<?php

namespace Tests\Unit;

use App\Auth\ErrorAutenticacion;
use App\Auth\VerificadorTokenFirebase;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;
use Tests\Support\FirebaseSimulado as F;

class VerificadorTokenFirebaseTest extends TestCase
{
    private function verificador(): VerificadorTokenFirebase
    {
        return new VerificadorTokenFirebase(F::PROYECTO, new F);
    }

    public function test_token_valido_devuelve_uid_e_ignora_rol_del_token(): void
    {
        $v = $this->verificador()->verificar(F::token(['rol' => 'administrador', 'admin' => true]));
        $this->assertSame('uid-simulado-1', $v->uid);
        $this->assertSame('persona@ejemplo.test', $v->correo);
        $this->assertObjectNotHasProperty('rol', $v);
    }

    public static function tokensInvalidos(): array
    {
        $ahora = time();
        $otra = openssl_pkey_new(['private_key_bits' => 2048, 'private_key_type' => OPENSSL_KEYTYPE_RSA]);

        return [
            'aud ajeno' => [fn () => F::token(['aud' => 'otro-proyecto'])],
            'iss ajeno' => [fn () => F::token(['iss' => 'https://securetoken.google.com/otro-proyecto'])],
            'iss no Google' => [fn () => F::token(['iss' => 'https://atacante.invalid/'.F::PROYECTO])],
            'vencido' => [fn () => F::token(['exp' => $ahora - 1])],
            'exp igual a ahora' => [fn () => F::token(['exp' => $ahora])],
            'iat futuro' => [fn () => F::token(['iat' => $ahora + 300])],
            'auth_time futuro' => [fn () => F::token(['auth_time' => $ahora + 300])],
            'sin auth_time' => [fn () => F::token(['auth_time' => '__omitir__'])],
            'exp texto' => [fn () => F::token(['exp' => (string) ($ahora + 3600)])],
            'exp booleano' => [fn () => F::token(['exp' => true])],
            'sub vacío' => [fn () => F::token(['sub' => ''])],
            'sub largo' => [fn () => F::token(['sub' => str_repeat('a', 129)])],
            'sub numérico' => [fn () => F::token(['sub' => 123])],
            'firma de otra clave' => [fn () => F::token([], [], $otra)],
            'kid desconocido' => [fn () => F::token([], ['kid' => 'otro'])],
            'alg HS256' => [fn () => F::token([], ['alg' => 'HS256'])],
            'alg none' => [fn () => F::token([], ['alg' => 'none'])],
            'payload alterado' => [function () {
                [$h, , $f] = explode('.', F::token());
                $p = rtrim(strtr(base64_encode(json_encode(F::claims(['sub' => 'uid-otro']))), '+/', '-_'), '=');

                return "{$h}.{$p}.{$f}";
            }],
            'sin firma' => [fn () => implode('.', array_slice(explode('.', F::token()), 0, 2)).'.'],
            'basura' => [fn () => 'no-es-un-jwt'],
        ];
    }

    #[DataProvider('tokensInvalidos')]
    public function test_rechaza_token_invalido_con_401(\Closure $token): void
    {
        try {
            $this->verificador()->verificar($token());
            $this->fail('Debió rechazarse');
        } catch (ErrorAutenticacion $e) {
            $this->assertSame([401, 'AUTH_INVALID'], [$e->estado, $e->codigo]);
        }
    }
}
