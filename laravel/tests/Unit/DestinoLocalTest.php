<?php

namespace Tests\Unit;

use App\Datos\DestinoLocal;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;

class DestinoLocalTest extends TestCase
{
    private const BASE = ['driver' => 'pgsql', 'host' => 'localhost', 'port' => '5432', 'database' => 'consulta', 'username' => 'u', 'password' => 'clave-ficticia', 'charset' => 'utf8', 'sslmode' => 'prefer', 'url' => null];

    public static function locales(): array
    {
        return [
            'localhost' => [[]],
            '127.0.0.1' => [['host' => '127.0.0.1']],
            '::1' => [['host' => '::1']],
            'socket' => [['host' => '/var/run/postgresql']],
            'sin host ni PGHOST' => [['host' => null]],
            'url local' => [['url' => 'pgsql://u@127.0.0.1:5432/consulta']],
            'lista de hosts locales' => [['host' => ['localhost', '127.0.0.1']]],
            'read/write locales' => [['read' => ['host' => ['127.0.0.1']], 'write' => ['host' => 'localhost']]],
        ];
    }

    #[DataProvider('locales')]
    public function test_acepta_solo_destinos_demostrablemente_locales(array $cambios): void
    {
        $this->assertNull(DestinoLocal::motivoRechazo(array_merge(self::BASE, $cambios), []));
    }

    public static function remotos(): array
    {
        return [
            // Bypass reproducido: la query de la URL prevalece sobre el host de la URL y del config.
            'query host en url' => [['url' => 'postgresql://user@localhost/db?host=remote.example'], []],
            'query host codificado' => [['url' => 'postgresql://user@localhost/db?h%6Fst=remote.example'], []],
            'host codificado en url' => [['url' => 'postgresql://user@remote%2Eexample/db'], []],
            'url remota' => [['url' => 'pgsql://u@db.remote.example:5432/x'], []],
            'url malformada' => [['url' => 'pgsql://:::'], []],
            'url sin host (no interpretable)' => [['host' => null, 'url' => 'pgsql:///consulta'], []],
            'host remoto' => [['host' => 'db.remote.example'], []],
            'host vacío con PGHOST remoto' => [['host' => ''], ['PGHOST' => 'remote.example']],
            'host vacío con PGHOST lista' => [['host' => null], ['PGHOST' => 'localhost,remote.example']],
            'PGHOSTADDR' => [[], ['PGHOSTADDR' => '203.0.113.5']],
            'PGSERVICE' => [[], ['PGSERVICE' => 'produccion']],
            'PGSERVICEFILE' => [[], ['PGSERVICEFILE' => '/tmp/pg_service.conf']],
            'multihost libpq' => [['host' => 'localhost,remote.example'], []],
            'inyección por host' => [['host' => 'localhost;host=remote.example'], []],
            'inyección por puerto' => [['port' => '5432;host=remote.example'], []],
            'inyección por sslmode' => [['sslmode' => 'prefer;host=remote.example'], []],
            'inyección por database' => [['database' => "x' host=remote.example '"], []],
            'inyección por connect_via_database' => [['connect_via_database' => 'x;host=remote.example'], []],
            'inyección por charset' => [['charset' => 'utf8;hostaddr=203.0.113.5'], []],
            'lista con remoto' => [['host' => ['localhost', 'remote.example']], []],
            'read remoto' => [['read' => ['host' => 'remote.example']], []],
            'write lista con remoto' => [['write' => [['host' => 'localhost'], ['host' => 'remote.example']]], []],
            'direct remoto' => [['direct' => ['host' => 'remote.example']], []],
            'read con url remota' => [['read' => ['url' => 'pgsql://u@remote.example/x']], []],
            'read no arreglo' => [['read' => 'remote.example'], []],
            'host no texto' => [['host' => 5], []],
            'socket con recorrido' => [['host' => '/tmp/../remote'], []],
            'driver distinto' => [['driver' => 'mysql'], []],
            'hostaddr en query' => [['url' => 'pgsql://u@localhost/db?sslmode=prefer%3Bhostaddr%3D203.0.113.5'], []],
        ];
    }

    #[DataProvider('remotos')]
    public function test_rechaza_lo_que_no_puede_demostrar_local(array $cambios, array $entorno): void
    {
        $motivo = DestinoLocal::motivoRechazo(array_merge(self::BASE, $cambios), $entorno);
        $this->assertNotNull($motivo);
        foreach (['remote', 'clave-ficticia', '203.0.113', 'produccion', 'user@'] as $secreto) {
            $this->assertStringNotContainsString($secreto, $motivo, 'El motivo no debe exponer valores');
        }
    }
}
