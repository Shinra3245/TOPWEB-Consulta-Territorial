<?php

namespace Tests\Postgres;

use App\Models\Fuente;
use App\Models\Indicador;
use App\Models\Localidad;
use App\Models\Observacion;
use App\Models\Usuario;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\DB;

/** Valores ficticios solo de prueba; no se rotulan como INEGI ni se publican. */
class RestriccionesTest extends PostgresTestCase
{
    use RefreshDatabase;

    private function localidad(array $c = []): Localidad
    {
        return Localidad::create(array_merge([
            'clave_oficial' => '000000001', 'nombre' => 'Localidad de prueba', 'municipio' => 'Municipio de prueba',
        ], $c));
    }

    private function base(): array
    {
        $l = $this->localidad();
        $i = Indicador::create(['clave' => 'IND_PRUEBA', 'descripcion' => 'Indicador de prueba', 'unidad' => 'unidades', 'universo' => 'universo de prueba']);
        $f = Fuente::create(['codigo' => 'FUENTE_PRUEBA', 'institucion' => 'Institución de prueba', 'titulo' => 'Título de prueba', 'fecha_consulta' => '2026-12-03']);

        return [$l, $i, $f];
    }

    private function obs(array $base, array $c = []): array
    {
        [$l, $i, $f] = $base;

        return array_merge(['localidad_id' => $l->id, 'indicador_id' => $i->id, 'fuente_id' => $f->id,
            'periodo' => 2020, 'valor' => 10, 'estado' => 'DISPONIBLE', 'nota' => null], $c);
    }

    public function test_cvegeo_conserva_ceros_y_exige_nueve_digitos(): void
    {
        $this->assertSame('000000001', $this->localidad()->fresh()->clave_oficial);
        $this->assertViola('ck_localidades_cvegeo_nueve_digitos', fn () => $this->localidad(['clave_oficial' => '12345678']));
        $this->assertViola('ck_localidades_cvegeo_nueve_digitos', fn () => $this->localidad(['clave_oficial' => '11007A001']));
        $this->assertViola('uq_localidades_clave_oficial', fn () => $this->localidad());
    }

    public function test_coordenadas_par_completo_rango_y_siete_decimales(): void
    {
        $l = $this->localidad(['clave_oficial' => '000000002', 'latitud' => '20.1234567', 'longitud' => '-100.7654321'])->fresh();
        $this->assertSame('20.1234567', $l->latitud);
        $this->assertSame('-100.7654321', $l->longitud);
        $this->assertFalse($this->localidad(['clave_oficial' => '000000003'])->fresh()->tieneCoordenadas());

        $this->assertViola('ck_localidades_coordenadas_par_completo', fn () => $this->localidad(['clave_oficial' => '000000004', 'latitud' => '20.5']));
        $this->assertViola('ck_localidades_latitud_rango', fn () => $this->localidad(['clave_oficial' => '000000005', 'latitud' => '91', 'longitud' => '0']));
        $this->assertViola('ck_localidades_longitud_rango', fn () => $this->localidad(['clave_oficial' => '000000006', 'latitud' => '0', 'longitud' => '-181']));
    }

    public function test_cero_es_dato_y_estados_no_disponibles_exigen_null_y_nota(): void
    {
        $b = $this->base();
        $this->assertSame(0, Observacion::create($this->obs($b, ['valor' => 0]))->fresh()->valor);

        DB::table('observaciones')->delete();
        $this->assertViola('ck_observaciones_valor_segun_estado', fn () => Observacion::create($this->obs($b, ['valor' => null])));
        $this->assertViola('ck_observaciones_valor_segun_estado', fn () => Observacion::create($this->obs($b, ['valor' => -1])));
        $this->assertViola('ck_observaciones_valor_segun_estado', fn () => Observacion::create($this->obs($b, ['estado' => 'SIN_DATO', 'valor' => 0, 'nota' => 'n'])));
        $this->assertViola('ck_observaciones_nota_si_no_disponible', fn () => Observacion::create($this->obs($b, ['estado' => 'RESERVADO', 'valor' => null, 'nota' => '  '])));
        $this->assertViola('ck_observaciones_estado_valido', fn () => Observacion::create($this->obs($b, ['estado' => 'ESTIMADO'])));
        $this->assertViola('ck_observaciones_periodo_rango', fn () => Observacion::create($this->obs($b, ['periodo' => 1800])));

        $o = Observacion::create($this->obs($b, ['estado' => 'NO_APLICA', 'valor' => null, 'nota' => 'Fundamento de prueba']));
        $this->assertNull($o->fresh()->valor);
    }

    public function test_una_observacion_por_localidad_indicador_periodo_y_fuente_obligatoria(): void
    {
        $b = $this->base();
        Observacion::create($this->obs($b));
        $this->assertViola('uq_observaciones_localidad_indicador_periodo', fn () => Observacion::create($this->obs($b, ['valor' => 11])));
        Observacion::create($this->obs($b, ['periodo' => 2010]));

        $this->assertViola('fk_observaciones_fuente', fn () => Observacion::create($this->obs($b, ['periodo' => 2000, 'fuente_id' => 999999])));
        $this->expectExceptionMessageMatches('/not-null|null value/');
        DB::transaction(fn () => Observacion::create($this->obs($b, ['periodo' => 2001, 'fuente_id' => null])));
    }

    public function test_no_se_borran_referencias_con_observaciones(): void
    {
        [$l, $i, $f] = $b = $this->base();
        Observacion::create($this->obs($b));

        $this->assertViola('fk_observaciones_localidad', fn () => $l->delete());
        $this->assertViola('fk_observaciones_indicador', fn () => $i->delete());
        $this->assertViola('fk_observaciones_fuente', fn () => $f->delete());
    }

    public function test_usuario_uid_rol_y_correo_unico_sin_contrasena(): void
    {
        $u = new Usuario(['firebase_uid' => 'uid-prueba-1', 'nombre' => 'Persona de prueba', 'correo' => 'Prueba@Ejemplo.test', 'rol' => 'administrador']);
        $this->assertNull($u->rol, 'El rol no debe ser asignable en masa');
        $u->rol = Usuario::ROL_CONSULTA;
        $u->save();
        $this->assertNotNull($u->fresh()->creado_en);

        $nuevo = fn (array $c) => fn () => tap(new Usuario(array_merge(['firebase_uid' => 'uid-prueba-2', 'nombre' => 'Otra', 'correo' => 'otra@ejemplo.test'], $c)), function ($x) use ($c) {
            $x->rol = $c['rol'] ?? Usuario::ROL_CONSULTA;
            $x->save();
        });

        $this->assertViola('uq_usuarios_correo_lower', $nuevo(['correo' => 'prueba@ejemplo.test']));
        $this->assertViola('uq_usuarios_firebase_uid', $nuevo(['firebase_uid' => 'uid-prueba-1']));
        $this->assertViola('ck_usuarios_rol_valido', $nuevo(['rol' => 'superusuario']));
        $this->assertViola('ck_usuarios_uid_longitud', $nuevo(['firebase_uid' => '']));
        $this->assertViola('ck_usuarios_nombre_no_vacio', $nuevo(['nombre' => ' ']));
    }
}
