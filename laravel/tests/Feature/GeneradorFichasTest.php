<?php

namespace Tests\Feature;

use App\Fichas\GeneradorFichas;
use DateTimeImmutable;
use Smalot\PdfParser\Parser;
use Tests\TestCase;

/** Generación real de PDF y extracción de texto, sin base de datos. Datos ficticios de prueba. */
class GeneradorFichasTest extends TestCase
{
    /** El PDF parte líneas donde quiera: se compara sin espacios en ambos lados. */
    private static function compacto(string $s): string
    {
        return preg_replace('/\s+/u', '', $s);
    }

    private function contiene(string $esperado, string $texto, string $msg = ''): void
    {
        $this->assertStringContainsString(self::compacto($esperado), $texto, $msg);
    }

    private function texto(string $pdf): string
    {
        $this->assertStringStartsWith('%PDF-', $pdf);

        return self::compacto((new Parser)->parseContent($pdf)->getText());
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
            $this->contiene($esperado, $t);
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
            $this->contiene($esperado, $t);
        }
    }

    public function test_texto_hostil_se_escapa_y_controles_se_hacen_visibles(): void
    {
        $detalle = ['periodo' => 2020, 'localidad' => $this->loc('000000001', '<b>x</b><img src="http://remoto.invalid/a.png">'),
            'observaciones' => [$this->obs('IND_A', 5, 'DISPONIBLE', "nota\x07con\u{202E}control")], 'fuentes' => []];
        $pdf = (new GeneradorFichas)->localidad($detalle, $this->catalogo(), new DateTimeImmutable('2026-12-03'));
        $t = $this->texto($pdf);
        $this->contiene('<b>x</b><img src=', $t, 'El HTML se muestra como texto, no se interpreta');
        $this->contiene('[U+0007]', $t);
        $this->contiene('[U+202E]', $t);
        $this->contiene('No hay fuentes', $t);
    }

    public function test_muchas_filas_paginan_con_encabezado(): void
    {
        $catalogo = array_map(fn ($n) => ['clave' => "IND_{$n}", 'descripcion' => str_repeat('Texto largo ', 20), 'unidad' => 'persona', 'universo' => str_repeat('Universo extenso ', 30)], range(1, 40));
        $detalle = ['periodo' => 2020, 'localidad' => $this->loc('000000001', 'Larga'), 'observaciones' => [], 'fuentes' => []];
        $t = $this->texto((new GeneradorFichas)->localidad($detalle, $catalogo, new DateTimeImmutable('2026-12-03')));
        $this->assertMatchesRegularExpression('/Página1de([2-9]|\d{2})/', $t);
        $this->contiene('IND_40', $t);
    }

    /** Texto de ~$n caracteres con palabras numeradas únicas ("{$prefijo}00001 ..."). */
    private static function palabras(string $prefijo, int $n): string
    {
        $t = '';
        for ($k = 1; mb_strlen($t) < $n - 8; $k++) {
            $t .= sprintf('%s%05d ', $prefijo, $k);
        }

        return mb_substr(rtrim($t), 0, $n);
    }

    private function cuenta(string $patron, string $texto): int
    {
        return preg_match_all($patron, $texto);
    }

    public function test_fragmentar_no_pierde_ni_agrega_caracteres(): void
    {
        $g = new GeneradorFichas;
        $f = new \ReflectionMethod($g, 'fragmentar');
        foreach ([self::palabras('x', 10000), str_repeat('Ж', 10000), "uno\n\n\ndos ".str_repeat('largo', 900)."\nfin", '', 'corto'] as $texto) {
            foreach ([30.0, 50.0, 110.0] as $porLinea) { // anchos útiles en pt
                $frags = $f->invoke($g, $texto, $porLinea);
                $this->assertSame(self::compacto($texto), self::compacto(implode('', $frags)));
                if (mb_strlen($texto) > 5000) {
                    $this->assertGreaterThan(1, count($frags), 'Un texto largo debe fragmentarse');
                }
            }
        }
    }

    public function test_limites_de_administracion_sin_perdida_en_ficha_individual(): void
    {
        // Límites del backend previo: descripción/universo/nota 10 000; enlace 2 000; título 255; institución y nombre 200; edición 100.
        $catalogo = [
            ['clave' => 'IND_A', 'descripcion' => self::palabras('d', 10000), 'unidad' => str_repeat('U', 100), 'universo' => self::palabras('u', 10000)],
            ['clave' => 'IND_B', 'descripcion' => 'Corto', 'unidad' => 'persona', 'universo' => 'Universo corto'],
        ];
        $detalle = ['periodo' => 2020, 'localidad' => $this->loc('000000001', str_repeat('Ñ', 200)),
            'observaciones' => [
                array_merge($this->obs('IND_A', 9223372036854775807), ['nota' => self::palabras('n', 10000)]),
                array_merge($this->obs('IND_B', null, 'SIN_DATO'), ['nota' => str_repeat('Ж', 10000)]),
            ],
            'fuentes' => [['codigo' => str_repeat('C', 50), 'institucion' => str_repeat('I', 200), 'titulo' => str_repeat('T', 255),
                'enlace' => 'https://ejemplo.invalid/'.str_repeat('Q', 1976), 'edicion' => str_repeat('E', 100), 'fecha_consulta' => '2026-11-23']]];

        $pdf = (new GeneradorFichas)->localidad($detalle, $catalogo, new DateTimeImmutable('2026-12-03'));
        $t = $this->texto($pdf);
        $esperadas = fn ($p, $n) => preg_match_all('/'.$p.'\d{5}/', self::palabras($p, $n));
        foreach (['d', 'u', 'n'] as $p) {
            $this->assertSame($esperadas($p, 10000), $this->cuenta('/'.$p.'\d{5}/', $t), "Palabras {$p} completas");
        }
        $this->assertSame(10000, mb_substr_count($t, 'Ж'), 'Token de 10 000 caracteres sin espacios completo');
        $this->assertSame(1976, substr_count($t, 'Q'), 'Enlace de 2 000 completo');
        $this->assertGreaterThanOrEqual(200, mb_substr_count($t, 'Ñ'));
        $this->assertGreaterThanOrEqual(255, substr_count($t, 'T'));
        $this->contiene('9 223 372 036 854 775 807 (DISPONIBLE)', $t);
        $this->contiene('IND_B (cont.)', $t); // IND_A continúa con su propia descripción larga
        $this->assertMatchesRegularExpression('/Página1de\d+/', $t);
    }

    public function test_comparacion_con_notas_largas_en_ambos_lados(): void
    {
        $ind = ['clave' => 'IND_A', 'descripcion' => 'Indicador', 'unidad' => 'persona', 'universo' => self::palabras('u', 10000)];
        $comp = ['periodo' => 2020, 'localidad_a' => $this->loc('000000001', 'Uno'), 'localidad_b' => $this->loc('000000002', 'Dos'),
            'indicadores' => [['indicador' => $ind,
                'a' => array_merge($this->obs('IND_A', null, 'RESERVADO'), ['nota' => self::palabras('a', 10000)]),
                'b' => array_merge($this->obs('IND_A', null, 'NO_APLICA'), ['nota' => self::palabras('b', 10000)])]],
            'fuentes' => [self::FUENTE]];
        $t = $this->texto((new GeneradorFichas)->comparacion($comp, new DateTimeImmutable('2026-12-03')));
        foreach (['a', 'b', 'u'] as $p) {
            $this->assertSame(preg_match_all('/'.$p.'\d{5}/', self::palabras($p, 10000)), $this->cuenta('/'.$p.'\d{5}/', $t), "Palabras {$p}");
        }
        $this->contiene('IND_A (cont.)', $t);
    }

    /** Ninguna palabra puede quedar bajo el margen inferior (la fila desbordaría la página). */
    public function test_ninguna_fila_desborda_la_pagina_con_glifos_anchos(): void
    {
        if (! is_executable('/usr/bin/pdftotext')) {
            $this->markTestSkipped('Requiere pdftotext (poppler-utils)');
        }
        $catalogo = [['clave' => 'IND_1', 'descripcion' => str_repeat('W', 10000), 'unidad' => str_repeat('Ф', 100), 'universo' => str_repeat('ЖЖЖЖ ЩЩЩЩ ', 1000)]];
        $detalle = ['periodo' => 2020, 'localidad' => $this->loc('000000001', 'Anchos'),
            'observaciones' => [array_merge($this->obs('IND_1', 1), ['nota' => str_repeat('@', 10000)])],
            'fuentes' => [['codigo' => 'F', 'institucion' => str_repeat('Ю', 200), 'titulo' => str_repeat('%', 255), 'enlace' => str_repeat('Q', 2000), 'edicion' => str_repeat('Ы', 100), 'fecha_consulta' => '2026-11-23']]];
        $ruta = tempnam(sys_get_temp_dir(), 'ficha').'.pdf';
        file_put_contents($ruta, (new GeneradorFichas)->localidad($detalle, $catalogo, new DateTimeImmutable('2026-12-03')));
        exec('/usr/bin/pdftotext -bbox '.escapeshellarg($ruta).' -', $salida);
        $palabras = 0;
        foreach ($salida as $linea) {
            // Pie de página (número y leyenda fija, dibujados fuera del flujo) excluido; todo lo demás debe quedar en el área útil.
            if (preg_match('/xMax="([0-9.]+)" yMax="([0-9.]+)">([^<]*)</', $linea, $m) && (float) $m[2] < 805.0) {
                $palabras++;
                $this->assertLessThanOrEqual(792.0, (float) $m[2], "Texto bajo el margen inferior: {$m[3]}");
                $this->assertLessThanOrEqual(553.0, (float) $m[1], "Texto fuera del margen derecho: {$m[3]}");
            } elseif (isset($m[3]) && ! preg_match('/^(Página|de|\d+|Consulta|Territorial|·|datos|tal|como|están|registrados)$/u', $m[3])) {
                $this->fail("Texto inesperado en el pie: {$m[3]}");
            }
        }
        $this->assertGreaterThan(100, $palabras);
        $t = $this->texto(file_get_contents($ruta));
        @unlink($ruta);
        foreach (['W' => 10000 + 1 /* «WGS84» */, '@' => 10000, 'Ж' => 4000, 'Щ' => 4000, 'Ф' => 200 /* unidad junto al indicador y en «Definiciones» */, 'Ю' => 200, '%' => 255, 'Q' => 2000, 'Ы' => 100] as $c => $n) {
            $this->assertSame($n, mb_substr_count($t, $c), "Todos los «{$c}» presentes");
        }
    }

    public function test_caracteres_sin_glifo_se_muestran_explicitamente(): void
    {
        $detalle = ['periodo' => 2020, 'localidad' => $this->loc('000000001', 'Nombre 中文 😀'),
            'observaciones' => [$this->obs('IND_A', 1, 'DISPONIBLE', "e\u{0301} ok · ¿ñ? 𝔸 \u{00AD}")], 'fuentes' => []];
        $t = $this->texto((new GeneradorFichas)->localidad($detalle, $this->catalogo(), new DateTimeImmutable('2026-12-03')));
        foreach (['[U+4E2D][U+6587]', '[U+1F600]', '[U+1D538]', '[U+00AD]', 'é ok · ¿ñ?'] as $e) {
            $this->contiene($e, $t);
        }
    }
}
