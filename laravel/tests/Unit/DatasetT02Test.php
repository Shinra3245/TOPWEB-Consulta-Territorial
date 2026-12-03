<?php

namespace Tests\Unit;

use App\Datos\DatasetInvalido;
use App\Datos\DatasetT02;
use PHPUnit\Framework\Attributes\DataProvider;
use PHPUnit\Framework\TestCase;
use Tests\Support\DatosT02 as D;

class DatasetT02Test extends TestCase
{
    public function test_dataset_versionado_es_valido_20_localidades_60_observaciones(): void
    {
        $ds = DatasetT02::leer(D::catalogo(), D::coordenadas());
        $this->assertCount(20, $ds['localidades']);
        $this->assertCount(60, $ds['observaciones']);
        $this->assertSame(['INEGI_CENSO_2020', 'INEGI_ITER_2020_GUANAJUATO'], array_keys(DatasetT02::fuentes()));
        $this->assertSame(['POBTOT', 'VIVPAR_HAB', 'VPH_C_ELEC'], array_keys(DatasetT02::INDICADORES));
        foreach ($ds['localidades'] as $l) {
            $this->assertIsString($l['clave']);
            $this->assertMatchesRegularExpression('/^11007[0-9]{4}$/', $l['clave']);
            $this->assertMatchesRegularExpression('/^-?[0-9]+\.[0-9]{7}$/', $l['latitud']);
        }
        $this->assertSame('20.5215239', $ds['localidades']['110070001']['latitud']);
    }

    public function test_metadatos_coinciden_con_el_cargador_previo(): void
    {
        $ruta = dirname(__DIR__, 3).'/backend/app/services/carga_dataset.py';
        if (! is_file($ruta)) {
            $this->markTestSkipped('backend/ no disponible en este entorno');
        }
        $py = file_get_contents($ruta);
        foreach (DatasetT02::INDICADORES as $i) {
            $this->assertStringContainsString($i['universo'], $py);
            $this->assertStringContainsString($i['descripcion'], $py);
        }
        foreach (DatasetT02::fuentes() as $f) {
            $this->assertStringContainsString($f['titulo'], $py);
        }
        $this->assertStringContainsString('dt.date(2026, 11, 23)', $py);
    }

    public function test_ceros_de_clave_y_valor_cero_se_conservan(): void
    {
        $cat = D::copia(D::catalogo(), fn ($l) => [$l[0], '110070001,Celaya,POBTOT,2020,persona,0,DISPONIBLE,INEGI_CENSO_2020']);
        $coo = D::copia(D::coordenadas(), fn ($l) => [$l[0]]);
        $ds = DatasetT02::leer($cat, $coo);
        $this->assertSame(0, $ds['observaciones'][0]['valor']);
        $this->assertNull($ds['localidades']['110070001']['latitud'], 'Sin coordenadas quedan nulas, no inventadas');
    }

    public static function catalogosInvalidos(): array
    {
        $r = fn (string $de, string $a) => fn ($l) => array_merge([$l[0]], [str_replace($de, $a, $l[1])], array_slice($l, 2));

        return [
            'clave corta' => [$r('110070001,', '11007001,'), 'nueve dígitos'],
            'otro municipio' => [$r('110070001,', '110080001,'), 'no pertenece al municipio'],
            'indicador' => [$r(',POBTOT,', ',POBFEM,'), 'indicador desconocido'],
            'unidad' => [$r(',persona,', ',habitante,'), 'unidad'],
            'periodo' => [$r(',2020,', ',20x0,'), 'periodo inválido'],
            'fuente' => [$r(',INEGI_CENSO_2020', ',OTRA'), 'fuente'],
            'estado' => [$r(',DISPONIBLE,', ',SIN_DATO,'), 'nota'],
            'valor negativo' => [$r(',378143,', ',-1,'), 'entero no negativo'],
            'valor decimal' => [$r(',378143,', ',1.5,'), 'entero no negativo'],
            'valor con cero inicial' => [$r(',378143,', ',0378143,'), 'entero no negativo'],
            'nombre distinto' => [$r(',Celaya,', ',Celaya Centro,'), 'nombre distinto'],
            'duplicado' => [fn ($l) => array_merge($l, [$l[1]]), 'duplicado'],
            'encabezado' => [fn ($l) => array_merge(['clave,nombre'], array_slice($l, 1)), 'encabezado'],
            'columnas' => [fn ($l) => array_merge([$l[0], $l[1].',extra'], array_slice($l, 2)), 'columnas'],
        ];
    }

    #[DataProvider('catalogosInvalidos')]
    public function test_catalogo_invalido_rechazado(callable $mutar, string $texto): void
    {
        $this->assertRechazo(D::copia(D::catalogo(), $mutar), D::coordenadas(), $texto);
    }

    public static function coordenadasInvalidas(): array
    {
        $r = fn (string $de, string $a) => fn ($l) => array_merge([$l[0]], [str_replace($de, $a, $l[1])], array_slice($l, 2));

        return [
            'ejes invertidos' => [$r('20.5215239,-100.8135731', '-100.8135731,20.5215239'), 'fuera del rango'],
            'signo' => [$r('-100.8135731', '100.8135731'), 'fuera del rango'],
            'no numérica' => [$r('20.5215239', 'veinte'), 'no numéricas'],
            'ocho decimales' => [$r('20.5215239', '20.52152391'), 'más de 7 decimales'],
            'clave ajena' => [$r('110070001', '110079999'), 'no está en el catálogo'],
            'fuente' => [$r('INEGI_ITER_2020_GUANAJUATO', 'OTRA'), 'fuente de coordenadas'],
            'duplicada' => [fn ($l) => array_merge($l, [$l[1]]), 'duplicadas'],
        ];
    }

    #[DataProvider('coordenadasInvalidas')]
    public function test_coordenadas_invalidas_rechazadas(callable $mutar, string $texto): void
    {
        $this->assertRechazo(D::catalogo(), D::copia(D::coordenadas(), $mutar), $texto);
    }

    private function assertRechazo(string $cat, string $coo, string $texto): void
    {
        try {
            DatasetT02::leer($cat, $coo);
            $this->fail('Debió rechazarse');
        } catch (DatasetInvalido $e) {
            $this->assertStringContainsString($texto, implode("\n", $e->errores));
        }
    }
}
