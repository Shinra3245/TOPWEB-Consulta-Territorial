<?php

namespace Tests\Postgres;

use App\Auth\ProveedorCertificados;
use App\Models\Usuario;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Tests\Support\FirebaseSimulado as F;

/**
 * Pruebas de integración de `GET /api/v1/perfil` contra PostgreSQL desechable y tokens Firebase simulados.
 */
class PerfilPostgresTest extends PostgresTestCase
{
    use RefreshDatabase;

    protected function setUp(): void
    {
        parent::setUp();
        config(['services.firebase.project_id' => F::PROYECTO]);
        $this->app->instance(ProveedorCertificados::class, new F);
    }

    private function crearUsuario(string $uid, string $nombre, string $correo, string $rol): void
    {
        $u = new Usuario([
            'firebase_uid' => $uid,
            'nombre' => $nombre,
            'correo' => $correo,
        ]);
        $u->rol = $rol;
        $u->save();
    }

    public function test_perfil_devuelve_identidad_y_rol_de_bd_ignorando_claims_del_token(): void
    {
        $this->crearUsuario('uid-consulta-perfil', 'Ana Consulta', 'ana@ejemplo.test', Usuario::ROL_CONSULTA);

        // El token simulado intenta elevar privilegios con un claim `rol: administrador`: debe ignorarse.
        $token = F::token(['sub' => 'uid-consulta-perfil', 'rol' => 'administrador', 'admin' => true]);

        $r = $this->getJson('/api/v1/perfil', ['Authorization' => "Bearer {$token}"]);
        $r->assertOk()
            ->assertExactJson([
                'uid' => 'uid-consulta-perfil',
                'nombre' => 'Ana Consulta',
                'correo' => 'ana@ejemplo.test',
                'rol' => 'consulta',
            ]);
        $this->assertStringContainsString('no-store', (string) $r->headers->get('Cache-Control'));
        $this->assertStringNotContainsString($token, $r->getContent());
    }

    public function test_perfil_rechaza_uid_no_registrado_con_403(): void
    {
        $token = F::token(['sub' => 'uid-no-provisionado']);

        $this->getJson('/api/v1/perfil', ['Authorization' => "Bearer {$token}"])
            ->assertStatus(403)
            ->assertJson(['error' => 'FORBIDDEN']);
    }

    public function test_cambio_de_sesion_devuelve_perfil_independiente_sin_fuga(): void
    {
        $this->crearUsuario('uid-sesion-a', 'Usuario A', 'a@ejemplo.test', Usuario::ROL_CONSULTA);
        $this->crearUsuario('uid-sesion-b', 'Usuario B', 'b@ejemplo.test', Usuario::ROL_ADMINISTRADOR);

        $this->getJson('/api/v1/perfil', ['Authorization' => 'Bearer '.F::token(['sub' => 'uid-sesion-a'])])
            ->assertOk()
            ->assertExactJson([
                'uid' => 'uid-sesion-a',
                'nombre' => 'Usuario A',
                'correo' => 'a@ejemplo.test',
                'rol' => 'consulta',
            ]);

        $this->getJson('/api/v1/perfil', ['Authorization' => 'Bearer '.F::token(['sub' => 'uid-sesion-b'])])
            ->assertOk()
            ->assertExactJson([
                'uid' => 'uid-sesion-b',
                'nombre' => 'Usuario B',
                'correo' => 'b@ejemplo.test',
                'rol' => 'administrador',
            ]);
    }
}
