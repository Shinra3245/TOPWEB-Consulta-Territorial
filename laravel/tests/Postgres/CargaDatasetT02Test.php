<?php

namespace Tests\Postgres;

use App\Datos\CargaConflicto;
use App\Datos\CargadorDatasetT02;
use App\Datos\DatasetT02;
use App\Datos\DestinoLocal;
use App\Models\Fuente;
use App\Models\Indicador;
use App\Models\Localidad;
use App\Models\Observacion;
use Illuminate\Database\QueryException;
use Illuminate\Foundation\Testing\RefreshDatabase;
use Illuminate\Support\Facades\Artisan;
use Illuminate\Support\Facades\DB;
use PHPUnit\Framework\Attributes\DataProvider;
use Tests\Support\DatosT02 as D;

class CargaDatasetT02Test extends PostgresTestCase
{
    use RefreshDatabase;

    private function ds(): array
    {
        return DatasetT02::leer(D::catalogo(), D::coordenadas());
    }

    private function conteos(): array
    {
        return ['f' => Fuente::count(), 'i' => Indicador::count(), 'l' => Localidad::count(), 'o' => Observacion::count()];
    }

    public function test_carga_completa_20_3_2_60_e_idempotente(): void
    {
        $r1 = app(CargadorDatasetT02::class)->cargar($this->ds());
        $this->assertSame(['f' => 2, 'i' => 3, 'l' => 20, 'o' => 60], $this->conteos());
        $this->assertSame(['fuentes' => 2, 'indicadores' => 3, 'localidades' => 20, 'observaciones' => 60], $r1['insertados']);

        $r2 = app(CargadorDatasetT02::class)->cargar($this->ds());
        $this->assertSame([], $r2['insertados']);
        $this->assertSame([], $r2['actualizados']);
        $this->assertSame(['fuentes' => 2, 'indicadores' => 3, 'localidades' => 20, 'observaciones' => 60], $r2['sin_cambio']);
        $this->assertSame(['f' => 2, 'i' => 3, 'l' => 20, 'o' => 60], $this->conteos());
    }

    public function test_valores_de_fuente_conservados(): void
    {
        app(CargadorDatasetT02::class)->cargar($this->ds());
        $celaya = Localidad::firstWhere('clave_oficial', '110070001');
        $this->assertSame(['Celaya', 'Celaya', '20.5215239', '-100.8135731'], [$celaya->nombre, $celaya->municipio, $celaya->latitud, $celaya->longitud]);
        $pob = Observacion::where('localidad_id', $celaya->id)->where('indicador_id', Indicador::firstWhere('clave', 'POBTOT')->id)->first();
        $this->assertSame([378143, 2020, 'DISPONIBLE', null], [$pob->valor, $pob->periodo, $pob->estado, $pob->nota]);
        $this->assertSame('INEGI_CENSO_2020', $pob->fuente->codigo);
        $this->assertSame('2026-11-23', Fuente::firstWhere('codigo', 'INEGI_ITER_2020_GUANAJUATO')->fecha_consulta->toDateString());
    }

    public function test_conflicto_no_pisa_y_revierte_todo_salvo_sobrescribir(): void
    {
        app(CargadorDatasetT02::class)->cargar($this->ds());
        $obs = Observacion::query()->orderBy('id')->first();
        $original = $obs->valor;
        $obs->update(['valor' => $original + 1]); // edición administrativa

        try {
            app(CargadorDatasetT02::class)->cargar($this->ds());
            $this->fail('Debió detectar el conflicto');
        } catch (CargaConflicto $e) {
            $this->assertStringContainsString('valor', $e->getMessage());
        }
        $this->assertSame($original + 1, $obs->fresh()->valor);

        $r = app(CargadorDatasetT02::class)->cargar($this->ds(), sobrescribir: true);
        $this->assertSame(['observaciones' => 1], $r['actualizados']);
        $this->assertSame($original, $obs->fresh()->valor);
    }

    public function test_conflicto_tardio_revierte_inserciones_previas(): void
    {
        // Una observación preexistente distinta: las fuentes/indicadores/localidades nuevos deben revertirse.
        $ds = $this->ds();
        app(CargadorDatasetT02::class)->cargar(['localidades' => array_slice($ds['localidades'], 0, 1, true), 'observaciones' => array_slice($ds['observaciones'], 0, 1)]);
        Observacion::query()->update(['valor' => 0]); // cero es dato válido y difiere de la fuente
        $antes = $this->conteos();
        $this->assertSame(['f' => 2, 'i' => 3, 'l' => 1, 'o' => 1], $antes);

        $this->expectException(CargaConflicto::class);
        try {
            app(CargadorDatasetT02::class)->cargar($ds);
        } finally {
            $this->assertSame($antes, $this->conteos());
            $this->assertSame(0, Observacion::first()->valor);
        }
    }

    public function test_fallo_de_base_revierte_todo(): void
    {
        $ds = $this->ds();
        $ds['observaciones'][59]['valor'] = -5; // viola el CHECK de PostgreSQL al final de la carga
        try {
            app(CargadorDatasetT02::class)->cargar($ds);
            $this->fail('Debió fallar');
        } catch (QueryException $e) {
            $this->assertStringContainsString('ck_observaciones_valor_segun_estado', $e->getMessage());
        }
        $this->assertSame(['f' => 0, 'i' => 0, 'l' => 0, 'o' => 0], $this->conteos());
    }

    public function test_valor_cero_se_carga_como_cero_no_nulo(): void
    {
        $cat = D::copia(D::catalogo(), fn ($l) => [$l[0], '110070001,Celaya,POBTOT,2020,persona,0,DISPONIBLE,INEGI_CENSO_2020']);
        $coo = D::copia(D::coordenadas(), fn ($l) => [$l[0]]);
        app(CargadorDatasetT02::class)->cargar(DatasetT02::leer($cat, $coo));
        $o = Observacion::sole();
        $this->assertSame(0, $o->valor);
        $this->assertSame('DISPONIBLE', $o->estado);
        $this->assertNull(Localidad::sole()->latitud);
    }

    public function test_comando_rechaza_host_remoto_y_carga_con_autorizacion(): void
    {
        // Determinista con cualquier DB_HOST: se simula un destino remoto solo en la configuración.
        // El comando decide ANTES de abrir conexión y la conexión de la prueba ya está abierta,
        // por lo que no se intenta conectar a remote.invalid.
        $original = config('database.connections.pgsql');
        config(['database.connections.pgsql.host' => 'remote.invalid']);
        try {
            $this->assertNotNull(DestinoLocal::motivoRechazo(config('database.connections.pgsql'), getenv()));
            $this->assertSame(2, Artisan::call('datos:cargar-t02'));
            $this->assertStringContainsString('no es local', Artisan::output());
        } finally {
            config(['database.connections.pgsql' => $original]);
        }
        $this->assertSame(0, Observacion::count());

        $this->assertSame(0, Artisan::call('datos:cargar-t02', ['--permitir-host-remoto' => true]));
        $this->assertStringContainsString('"observaciones":60', Artisan::output());
        $this->assertSame(0, Artisan::call('datos:cargar-t02', ['--permitir-host-remoto' => true]));
        $this->assertStringContainsString('sin cambio: {"fuentes":2,"indicadores":3,"localidades":20,"observaciones":60}', Artisan::output());
    }

    public function test_comando_conflicto_sale_con_3_y_dataset_invalido_con_2(): void
    {
        Artisan::call('datos:cargar-t02', ['--permitir-host-remoto' => true]);
        Observacion::query()->limit(1)->update(['valor' => 1]);
        $this->assertSame(3, Artisan::call('datos:cargar-t02', ['--permitir-host-remoto' => true]));
        $this->assertStringContainsString('se revirtió todo', Artisan::output());

        $mal = D::copia(D::catalogo(), fn ($l) => array_merge($l, [$l[1]]));
        $this->assertSame(2, Artisan::call('datos:cargar-t02', ['--permitir-host-remoto' => true, '--catalogo' => $mal]));
        $this->assertStringContainsString('no se escribió nada', Artisan::output());
    }

    public function test_comando_exige_esquema_migrado(): void
    {
        DB::table('migrations')->where('migration', 'like', '%observaciones%')->delete();
        $this->assertSame(2, Artisan::call('datos:cargar-t02', ['--permitir-host-remoto' => true]));
        $this->assertStringContainsString('no está migrado', Artisan::output());
    }

    public static function bypasses(): array
    {
        return [
            'query host en DB_URL' => [['host' => 'localhost', 'url' => 'postgresql://pruebas@localhost/consulta_pruebas?host=remote.invalid']],
            'host vacío + url codificada' => [['host' => null, 'url' => 'postgresql://pruebas@remote%2Einvalid/consulta_pruebas']],
            'inyección en sslmode' => [['host' => 'localhost', 'sslmode' => 'prefer;host=remote.invalid']],
            'read remoto' => [['host' => 'localhost', 'read' => ['host' => 'remote.invalid']]],
        ];
    }

    #[DataProvider('bypasses')]
    public function test_bypass_rechazado_sin_conectar_ni_escribir(array $cambios): void
    {
        $original = config('database.connections.pgsql');
        $antes = $this->conteos();
        DB::connection()->enableQueryLog();
        DB::flushQueryLog();
        config(['database.connections.pgsql' => array_merge($original, $cambios)]);
        try {
            // Si intentara conectar a remote.invalid fallaría con excepción, no con código 2.
            $this->assertSame(2, Artisan::call('datos:cargar-t02'));
            $salida = Artisan::output();
        } finally {
            config(['database.connections.pgsql' => $original]);
        }
        $this->assertStringContainsString('no es local', $salida);
        $this->assertStringNotContainsString('remote.invalid', $salida);
        $this->assertSame([], DB::getQueryLog(), 'No debe ejecutar consultas antes de rechazar');
        $this->assertSame($antes, $this->conteos());
    }
}
