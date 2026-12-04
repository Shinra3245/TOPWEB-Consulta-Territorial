<?php

namespace Tests\Postgres;

use App\Auth\ProveedorCertificados;
use App\Models\Usuario;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;
use Illuminate\Testing\TestResponse;
use PHPUnit\Framework\Attributes\DataProvider;
use Tests\Support\FirebaseSimulado as F;

/**
 * POST /api/v1/registro contra PostgreSQL desechable con tokens simulados: alta idempotente con rol fijo
 * `consulta`, sin escalamiento, datos solo del token, correo verificado estricto y conflicto de correo.
 */
class RegistroPostgresTest extends PostgresTestCase
{
    use RefreshDatabase;

    protected function setUp(): void
    {
        parent::setUp();
        config(['services.firebase.project_id' => F::PROYECTO, 'services.firebase.registro_publico' => true]);
        $this->app->instance(ProveedorCertificados::class, new F);
    }

    private function registrar(array $claims, array $cuerpo = []): TestResponse
    {
        return $this->postJson('/api/v1/registro', $cuerpo, ['Authorization' => 'Bearer '.F::token($claims)]);
    }

    public function test_alta_nueva_con_rol_consulta_y_datos_solo_del_token(): void
    {
        $r = $this->registrar(
            ['sub' => 'uid-nuevo', 'email' => 'nueva@ejemplo.test', 'name' => 'Nueva Persona', 'rol' => 'administrador'],
            ['rol' => 'administrador', 'correo' => 'otro@ejemplo.test', 'uid' => 'uid-ajeno', 'nombre' => 'Inyectado'],
        );
        $r->assertCreated()->assertExactJson(['uid' => 'uid-nuevo', 'nombre' => 'Nueva Persona', 'correo' => 'nueva@ejemplo.test', 'rol' => 'consulta', 'creado' => true]);
        $this->assertStringContainsString('no-store', (string) $r->headers->get('Cache-Control'));
        $this->assertSame(1, Usuario::count());
        $this->assertDatabaseMissing('usuarios', ['firebase_uid' => 'uid-ajeno']);
        $this->getJson('/api/v1/perfil', ['Authorization' => 'Bearer '.F::token(['sub' => 'uid-nuevo'])])->assertOk()->assertJson(['rol' => 'consulta']);
    }

    public function test_es_idempotente_y_no_cambia_nombre_ni_rol(): void
    {
        $this->registrar(['sub' => 'uid-rep', 'email' => 'rep@ejemplo.test', 'name' => 'Primero'])->assertCreated();
        $this->registrar(['sub' => 'uid-rep', 'email' => 'rep@ejemplo.test', 'name' => 'Cambiado'])
            ->assertOk()->assertJson(['nombre' => 'Primero', 'rol' => 'consulta', 'creado' => false]);
        $this->assertSame(1, Usuario::count());
    }

    public function test_administrador_existente_conserva_su_rol(): void
    {
        $u = new Usuario(['firebase_uid' => 'uid-admin', 'nombre' => 'Admin', 'correo' => 'admin@ejemplo.test']);
        $u->rol = Usuario::ROL_ADMINISTRADOR;
        $u->save();
        $this->registrar(['sub' => 'uid-admin', 'email' => 'admin@ejemplo.test'])->assertOk()->assertJson(['rol' => 'administrador', 'creado' => false]);
        $this->assertSame('administrador', Usuario::where('firebase_uid', 'uid-admin')->value('rol'));
    }

    public function test_correo_de_otra_cuenta_responde_409_sin_fusionar(): void
    {
        $this->registrar(['sub' => 'uid-a', 'email' => 'comun@ejemplo.test'])->assertCreated();
        $this->registrar(['sub' => 'uid-b', 'email' => 'COMUN@ejemplo.test'])->assertStatus(409)->assertJson(['error' => 'EMAIL_IN_USE']);
        $this->assertSame(1, Usuario::count());
    }

    /** @return array<string, array{0: array, 1: int, 2: string}> */
    public static function rechazos(): array
    {
        return [
            'correo no verificado' => [['email_verified' => false], 403, 'EMAIL_NOT_VERIFIED'],
            'verificado ausente' => [['email_verified' => '__omitir__'], 403, 'EMAIL_NOT_VERIFIED'],
            'verificado como cadena' => [['email_verified' => 'true'], 403, 'EMAIL_NOT_VERIFIED'],
            'correo vacío' => [['email' => ''], 422, 'EMAIL_INVALID'],
            'correo ausente' => [['email' => '__omitir__'], 422, 'EMAIL_INVALID'],
            'correo inválido' => [['email' => 'no-es-correo'], 422, 'EMAIL_INVALID'],
            'correo no cadena' => [['email' => ['a@b.test']], 422, 'EMAIL_INVALID'],
            'proveedor google' => [['firebase' => ['sign_in_provider' => 'google.com']], 403, 'PROVIDER_NOT_ALLOWED'],
            'proveedor anónimo' => [['firebase' => ['sign_in_provider' => 'anonymous']], 403, 'PROVIDER_NOT_ALLOWED'],
            'proveedor ausente' => [['firebase' => '__omitir__'], 403, 'PROVIDER_NOT_ALLOWED'],
            'proveedor no cadena' => [['firebase' => ['sign_in_provider' => ['password']]], 403, 'PROVIDER_NOT_ALLOWED'],
        ];
    }

    #[DataProvider('rechazos')]
    public function test_rechazos_no_escriben(array $claims, int $estado, string $codigo): void
    {
        $this->registrar(['sub' => 'uid-rechazo'] + $claims)->assertStatus($estado)->assertJson(['error' => $codigo]);
        $this->assertSame(0, Usuario::count());
    }

    public function test_token_invalido_o_ausente_y_metodo_get(): void
    {
        $this->postJson('/api/v1/registro', [], ['Authorization' => 'Bearer x.y.z'])->assertStatus(401)->assertJson(['error' => 'AUTH_INVALID']);
        $this->postJson('/api/v1/registro')->assertStatus(401)->assertJson(['error' => 'AUTH_REQUIRED']);
        $this->getJson('/api/v1/registro', ['Authorization' => 'Bearer '.F::token()])->assertStatus(405);
        $this->assertSame(0, Usuario::count());
    }

    public function test_cuenta_existente_de_otro_proveedor_conserva_acceso_y_rol(): void
    {
        $u = new Usuario(['firebase_uid' => 'uid-google', 'nombre' => 'G', 'correo' => 'g@ejemplo.test']);
        $u->rol = Usuario::ROL_ADMINISTRADOR;
        $u->save();
        $t = F::token(['sub' => 'uid-google', 'firebase' => ['sign_in_provider' => 'google.com']]);
        $this->getJson('/api/v1/perfil', ['Authorization' => "Bearer {$t}"])->assertOk()->assertJson(['rol' => 'administrador']);
        $this->postJson('/api/v1/registro', [], ['Authorization' => "Bearer {$t}"])->assertStatus(403)->assertJson(['error' => 'PROVIDER_NOT_ALLOWED']);
        $this->assertSame('administrador', Usuario::where('firebase_uid', 'uid-google')->value('rol'));
    }

    public function test_registro_deshabilitado_no_escribe(): void
    {
        config(['services.firebase.registro_publico' => false]);
        $this->registrar(['sub' => 'uid-off', 'email' => 'off@ejemplo.test'])->assertStatus(403)->assertJson(['error' => 'REGISTRATION_DISABLED']);
        $this->assertSame(0, Usuario::count());
    }

    public function test_cuenta_existente_sin_verificar_queda_bloqueada_sin_cambiar_rol(): void
    {
        $u = new Usuario(['firebase_uid' => 'uid-viejo', 'nombre' => 'Viejo', 'correo' => 'viejo@ejemplo.test']);
        $u->rol = Usuario::ROL_ADMINISTRADOR;
        $u->save();
        $t = F::token(['sub' => 'uid-viejo', 'email_verified' => false]);
        $this->getJson('/api/v1/perfil', ['Authorization' => "Bearer {$t}"])->assertStatus(403)->assertJson(['error' => 'EMAIL_NOT_VERIFIED']);
        $this->postJson('/api/v1/admin/fuentes', [], ['Authorization' => "Bearer {$t}"])->assertStatus(403)->assertJson(['error' => 'EMAIL_NOT_VERIFIED']);
        $this->assertSame('administrador', Usuario::where('firebase_uid', 'uid-viejo')->value('rol'));
    }

    public function test_insercion_concurrente_con_on_conflict_deja_una_sola_fila(): void
    {
        // Simula al perdedor de la carrera: la fila ya fue insertada por otra petición entre el token y el INSERT.
        DB::insert("insert into usuarios (firebase_uid, nombre, correo, rol) values ('uid-carrera', 'Ganador', 'carrera@ejemplo.test', 'consulta')");
        $this->registrar(['sub' => 'uid-carrera', 'email' => 'carrera@ejemplo.test', 'name' => 'Perdedor'])
            ->assertOk()->assertJson(['nombre' => 'Ganador', 'creado' => false]);
        $this->assertSame(1, Usuario::where('firebase_uid', 'uid-carrera')->count());
    }
}
