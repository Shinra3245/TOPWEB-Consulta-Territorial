<?php

namespace Tests\Feature;

use App\Fichas\GeneradorFichas;
use DateTimeImmutable;
use Smalot\PdfParser\Parser;
use Tests\TestCase;

/** Generación real de PDF y extracción de texto, sin base de datos. Datos ficticios de prueba. */
class GeneradorFichasTest extends TestCase
{
    private function texto(string $pdf): string
    {
        $this->assertStringStartsWith('%PDF-', $pdf);

        return preg_replace('/\s+/u', ' ', (new Parser)->parseContent($pdf)->getText());
    }

    private function loc(string $clave, string $nombre, ?float $lat = 20.5, ?float $lon = -100.8): array
    {
        return ['clave_oficial' => $clave, 'nombre' => $nombre, 'municipio' => 'Municipio de prueba', 'latitud' => $lat, 'longitud' => $lon, 'id' => 1];
    }

    private function obs(string $ind, ?int $valor, string $estado = 'DISPONIBLE', ?string $nota = null): array
    {
        return ['indicador' => $ind, 'unidad' => 'persona', 'periodo' => 2020, 'valor' => $valor, 'estado' => $estado, 'fuente' => 'FUENTE_EJEMPLO', 'universo' => "Universo de {$ind}", 'nota' => $nota];
    }

    private function catalogo(): array
    {
        return array_map(fn ($c) => ['clave' => $c, 'descripcion' => "Descripción {$c}", 'unidad' => 'persona', 'universo' => "Universo de {$c}"], ['IND_A', 'IND_B', 'IND_C']);
    }

    private const FUENTE = ['codigo' => 'FUENTE_EJEMPLO', 'institucion' => 'Institución ficticia', 'titulo' => 'Título ficticio', 'enlace' => null, 'edicion' => null, 'fecha_consulta' => '2026-11-23'];

    public function test_ficha_individual_muestra_cero_faltante_estado_nota_y_fuente(): void
    {
        $detalle = ['periodo' => 2020, 'localidad' => $this->loc('000000001', 'Localidad Ñandú'),
            'observaciones' => [$this->obs('IND_A', 0), $this->obs('IND_C', null, 'RESERVADO', 'Fundamento ficticio')],
            'fuentes' => [self::FUENTE]];
        $t = $this->texto((new GeneradorFichas)->localidad($detalle, $this->catalogo(), new DateTimeImmutable('2026-12-03')));

        foreach (['Ficha de localidad: Localidad Ñandú', 'Periodo de los datos: 2020', 'Fecha de emisión de este documento: 2026-12-03',
            'CVEGEO: 000000001', '0 (DISPONIBLE)', GeneradorFichas::SIN_OBS, '— (RESERVADO)', 'Fundamento ficticio',
            'Universo de IND_A', 'FUENTE_EJEMPLO', 'Institución ficticia', '2026-11-23', 'sin dato', 'Página 1 de 1'] as $esperado) {
            $this->assertStringContainsString($esperado, $t);
        }
        $this->assertDoesNotMatchRegularExpression('/ganador|%|mayor que|menor que/i', $t);
    }

    public function test_ficha_comparativa_lado_a_lado_sin_ganador(): void
    {
        $ind = fn ($c) => ['clave' => $c, 'descripcion' => "Descripción {$c}", 'unidad' => 'persona', 'universo' => "Universo de {$c}"];
        $comp = ['periodo' => 2020, 'localidad_a' => $this->loc('000000001', 'Uno'), 'localidad_b' => $this->loc('000000002', 'Dos', null, null),
            'indicadores' => [
                ['indicador' => $ind('IND_A'), 'a' => $this->obs('IND_A', 1234567), 'b' => $this->obs('IND_A', 0)],
                ['indicador' => $ind('IND_B'), 'a' => null, 'b' => $this->obs('IND_B', null, 'SIN_DATO', 'Sin levantamiento')],
            ], 'fuentes' => [self::FUENTE]];
        $t = $this->texto((new GeneradorFichas)->comparacion($comp, new DateTimeImmutable('2026-12-03')));

        foreach (['Ficha comparativa: Uno y Dos', 'A: 000000001', 'B: 000000002', '1 234 567 (DISPONIBLE)', '0 (DISPONIBLE)',
            GeneradorFichas::SIN_OBS, '— (SIN_DATO)', 'Nota: Sin levantamiento', 'Coordenadas: sin dato', 'sin ordenar ni elegir'] as $esperado) {
            $this->assertStringContainsString($esperado, $t);
        }
    }

    public function test_texto_hostil_se_escapa_y_controles_se_hacen_visibles(): void
    {
        $detalle = ['periodo' => 2020, 'localidad' => $this->loc('000000001', '<b>x</b><img src="http://remoto.invalid/a.png">'),
            'observaciones' => [$this->obs('IND_A', 5, 'DISPONIBLE', "nota\x07con\u{202E}control")], 'fuentes' => []];
        $pdf = (new GeneradorFichas)->localidad($detalle, $this->catalogo(), new DateTimeImmutable('2026-12-03'));
        $t = $this->texto($pdf);
        $this->assertStringContainsString('<b>x</b><img src=', $t, 'El HTML se muestra como texto, no se interpreta');
        $this->assertStringContainsString('[U+0007]', $t);
        $this->assertStringContainsString('[U+202E]', $t);
        $this->assertStringContainsString('No hay fuentes', $t);
    }

    public function test_muchas_filas_paginan_con_encabezado(): void
    {
        $catalogo = array_map(fn ($n) => ['clave' => "IND_{$n}", 'descripcion' => str_repeat('Texto largo ', 20), 'unidad' => 'persona', 'universo' => str_repeat('Universo extenso ', 30)], range(1, 40));
        $detalle = ['periodo' => 2020, 'localidad' => $this->loc('000000001', 'Larga'), 'observaciones' => [], 'fuentes' => []];
        $t = $this->texto((new GeneradorFichas)->localidad($detalle, $catalogo, new DateTimeImmutable('2026-12-03')));
        $this->assertMatchesRegularExpression('/Página 1 de ([2-9]|\d{2})/', $t);
        $this->assertStringContainsString('IND_40', $t);
    }
}
