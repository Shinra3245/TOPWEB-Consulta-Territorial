<?php

namespace Tests\Postgres;

use App\Auth\ProveedorCertificados;
use App\Models\Usuario;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Route;
use Tests\Support\FirebaseSimulado as F;

/** 403/200 con tokens simulados y rol leído de PostgreSQL desechable. Rutas solo de prueba. */
class AutorizacionTest extends PostgresTestCase
{
    use RefreshDatabase;

    protected function setUp(): void
    {
        parent::setUp();
        config(['services.firebase.project_id' => F::PROYECTO]);
        $this->app->instance(ProveedorCertificados::class, new F);
        Route::middleware('firebase')->get('/_prueba/lectura', fn () => response()->json(['rol' => request()->attributes->get('usuario')->rol]));
        Route::middleware(['firebase', 'rol:administrador'])->post('/_prueba/escritura', fn () => response()->json(['ok' => true]));
    }

    private function usuario(string $uid, string $rol): void
    {
        $u = new Usuario(['firebase_uid' => $uid, 'nombre' => 'Persona de prueba', 'correo' => "{$uid}@ejemplo.test"]);
        $u->rol = $rol;
        $u->save();
    }

    private function bearer(string $uid, array $extra = []): array
    {
        return ['Authorization' => 'Bearer '.F::token(array_merge(['sub' => $uid], $extra))];
    }

    public function test_uid_valido_sin_registro_responde_403(): void
    {
        $this->getJson('/_prueba/lectura', $this->bearer('uid-sin-registro'))->assertStatus(403)->assertJson(['error' => 'FORBIDDEN']);
    }

    public function test_consulta_lee_pero_no_escribe(): void
    {
        $this->usuario('uid-consulta', Usuario::ROL_CONSULTA);
        $this->getJson('/_prueba/lectura', $this->bearer('uid-consulta'))->assertOk()->assertJson(['rol' => 'consulta']);
        $this->postJson('/_prueba/escritura', [], $this->bearer('uid-consulta'))->assertStatus(403)->assertJson(['error' => 'FORBIDDEN']);
    }

    public function test_claim_de_rol_en_el_token_no_eleva_privilegios(): void
    {
        $this->usuario('uid-consulta', Usuario::ROL_CONSULTA);
        $this->postJson('/_prueba/escritura', ['rol' => 'administrador'], $this->bearer('uid-consulta', ['rol' => 'administrador', 'admin' => true]))
            ->assertStatus(403);
    }

    public function test_administrador_escribe(): void
    {
        $this->usuario('uid-admin', Usuario::ROL_ADMINISTRADOR);
        $this->postJson('/_prueba/escritura', [], $this->bearer('uid-admin'))->assertOk();
    }

    public function test_cambio_de_rol_en_bd_se_aplica_en_la_siguiente_peticion(): void
    {
        $this->usuario('uid-admin', Usuario::ROL_ADMINISTRADOR);
        Usuario::where('firebase_uid', 'uid-admin')->update(['rol' => Usuario::ROL_CONSULTA]);
        $this->postJson('/_prueba/escritura', [], $this->bearer('uid-admin'))->assertStatus(403);
    }

    public function test_token_invalido_no_consulta_la_base(): void
    {
        $this->usuario('uid-admin', Usuario::ROL_ADMINISTRADOR);
        $this->postJson('/_prueba/escritura', [], $this->bearer('uid-admin', ['exp' => time() - 10]))->assertStatus(401);
    }
}
