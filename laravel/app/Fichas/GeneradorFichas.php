<?php

namespace App\Fichas;

use DateTimeInterface;
use Dompdf\Dompdf;
use Dompdf\FontMetrics;
use Dompdf\Options;
use FontLib\Font;

/**
 * Fichas PDF individual y comparativa generadas en el servidor (dompdf, DejaVu Sans incluida).
 * Adaptación de backend/app/services/fichas.py: solo presentan lo que devuelve la API de lectura
 * (valores tal cual con unidad, universo, estado, fuente y nota). Los indicadores sin observación
 * se listan como «Sin observación registrada». Sin porcentajes, diferencias, totales ni ganador.
 *
 * Sin pérdida silenciosa:
 * - Todo carácter que DejaVu Sans (normal y negrita) no dibuja, y todo control o marca
 *   bidireccional, se muestra como `[U+XXXX]`; los datos no se modifican.
 * - Cada celda se fragmenta en filas consecutivas marcadas «(cont.)» para que ninguna fila
 *   supere una página; las palabras sin espacios se parten dentro de la columna
 *   (`word-wrap: break-word`), sin insertar caracteres.
 * Sin recursos remotos, PHP ni JavaScript embebidos.
 */
final class GeneradorFichas
{
    public const SIN_OBS = 'Sin observación registrada';

    /** Anchos de columna en mm (área útil A4 con márgenes de 15 mm: 180 mm). */
    private const ANCHOS_IND = [58, 36, 30, 56];

    /** Comparativa: indicador · A (valor, fuente y nota) · B (valor, fuente y nota). */
    private const ANCHOS_COMP = [50, 26, 39, 26, 39];

    /** Definiciones: clave · unidad · universo íntegro a ancho casi completo. */
    private const ANCHOS_DEF = [32, 22, 126];

    private const ANCHOS_FUENTES = [24, 30, 42, 24, 40, 20];

    /** Tamaño de letra de las celdas (pt) y líneas máximas por fragmento: dompdf usa ~12 pt por línea con DejaVu a 7,5 pt; 40 líneas ≈ 480 pt, con holgura del 40 % frente a los ~700 pt útiles bajo el encabezado repetido. */
    private const PT_CELDA = 7.5;

    private const LINEAS_POR_FRAGMENTO = 40;

    /**
     * El primer fragmento de cada fila es más corto (≈ 170 pt): así cabe bajo la cabecera, tarjetas y
     * aviso de la página 1 en lugar de saltar entero a la página 2 y dejar la tabla solo con su encabezado.
     */
    private const LINEAS_PRIMER_FRAGMENTO = 18;

    /** Margen de seguridad sobre el ancho medido (relleno 3 pt por lado, bordes y redondeos). */
    private const HOLGURA_PT = 9;

    /** @var array<string, float> ancho en pt de cada carácter a PT_CELDA (normal y negrita: el mayor) */
    private static array $anchos = [];

    private static ?FontMetrics $metricas = null;

    private const AVISO = 'Los valores se reproducen tal como están registrados, cada uno con su universo; no se calculan porcentajes, '
        .'diferencias ni totales, y no se compara entre universos distintos. «—» indica que el dato no está disponible '
        .'(ver el estado y la nota); 0 es un valor registrado.';

    private const REF_DEF = 'Universo: ver «Definiciones»';

    /** Alterna el fondo de cada fila lógica (sus continuaciones comparten color). */
    private int $fila = 0;

    /** @var array<int, true>|null */
    private static ?array $glifos = null;

    /** @param list<array{clave:string,descripcion:string,unidad:string,universo:string}> $catalogo */
    public function localidad(array $detalle, array $catalogo, DateTimeInterface $emision): string
    {
        $loc = $detalle['localidad'];
        $periodo = $detalle['periodo'];
        $obs = collect($detalle['observaciones'])->keyBy('indicador');
        $claves = array_column($catalogo, 'clave');

        $filas = '';
        $defs = [];
        $this->fila = 0;
        foreach ($catalogo as $i) {
            $o = $obs[$i['clave']] ?? null;
            $filas .= $this->filas([$this->indicador($i['clave'], $i['descripcion'], $i['unidad']), $this->celdaValor($o), $o['fuente'] ?? '—', ($o['nota'] ?? null) ?: '—'], self::ANCHOS_IND, $i['clave']);
            $defs[] = [$i['clave'], $i['unidad'], $i['universo']];
        }
        foreach ($obs as $clave => $o) { // observaciones de indicadores fuera del catálogo (no debería ocurrir)
            if (! in_array($clave, $claves, true)) {
                $filas .= $this->filas([$this->indicador($o['indicador'], '', $o['unidad']), $this->celdaValor($o), $o['fuente'], $o['nota'] ?: '—'], self::ANCHOS_IND, (string) $clave);
                $defs[] = [$o['indicador'], $o['unidad'], $o['universo']];
            }
        }

        $cuerpo = $this->cabecera("Ficha de localidad: {$loc['nombre']}", 'Ficha individual', $periodo, $emision)
            .$this->tarjetas([['', 'a', $loc]])
            .$this->aviso(self::AVISO)
            .'<h2>Indicadores</h2>'.$this->tabla(['Indicador', 'Valor (estado)', 'Fuente', 'Nota'], self::ANCHOS_IND, $filas)
            .$this->definiciones($defs)
            .$this->fuentes($detalle['fuentes']);

        return $this->pdf("Ficha {$loc['clave_oficial']} {$periodo}", $cuerpo);
    }

    public function comparacion(array $comp, DateTimeInterface $emision): string
    {
        [$a, $b, $periodo] = [$comp['localidad_a'], $comp['localidad_b'], $comp['periodo']];
        $detalle = fn (?array $o) => $o === null ? '—'
            : "Fuente: {$o['fuente']}".($o['nota'] ? "\nNota: {$o['nota']}" : '');

        $filas = '';
        $defs = [];
        $this->fila = 0;
        foreach ($comp['indicadores'] as $c) {
            $i = $c['indicador'];
            $filas .= $this->filas([$this->indicador($i['clave'], $i['descripcion'], $i['unidad']), $this->celdaValor($c['a'], 'a'), $detalle($c['a']), $this->celdaValor($c['b'], 'b'), $detalle($c['b'])], self::ANCHOS_COMP, $i['clave'], [null, 'lado-a', 'lado-a', 'lado-b', 'lado-b']);
            $defs[] = [$i['clave'], $i['unidad'], $i['universo']];
        }

        $cuerpo = $this->cabecera("Ficha comparativa: {$a['nombre']} y {$b['nombre']}", 'Ficha comparativa A/B', $periodo, $emision)
            .$this->tarjetas([['A', 'a', $a], ['B', 'b', $b]])
            .$this->aviso(self::AVISO.' Los valores de A y B se muestran lado a lado sin ordenar ni elegir una localidad.')
            .'<h2>Indicadores</h2>'.$this->tabla(['Indicador', "A: {$a['clave_oficial']}", 'Fuente y nota (A)', "B: {$b['clave_oficial']}", 'Fuente y nota (B)'], self::ANCHOS_COMP, $filas, [null, 'th-a', 'th-a', 'th-b', 'th-b'])
            .$this->definiciones($defs)
            .$this->fuentes($comp['fuentes']);

        return $this->pdf("Ficha comparativa {$a['clave_oficial']} {$b['clave_oficial']} {$periodo}", $cuerpo);
    }

    /** Cero se muestra como 0; no disponible, como guion con su estado; fila ausente, explícita. */
    private function valor(?array $o): string
    {
        if ($o === null) {
            return self::SIN_OBS;
        }
        // Agrupación sobre el texto decimal: number_format pasa por float y redondea > 2^53.
        $n = $o['valor'] === null ? '—' : preg_replace('/\B(?=(\d{3})+(?!\d))/', ' ', (string) $o['valor']);

        return "{$n} ({$o['estado']})";
    }

    /** Indicador: clave, descripción, unidad y referencia a su universo en «Definiciones». */
    private function indicador(string $clave, string $descripcion, string $unidad): string
    {
        return $clave.($descripcion !== '' ? "\n{$descripcion}" : '')."\nUnidad: {$unidad}\n".self::REF_DEF;
    }

    /**
     * Celda de valor ya maquetada: número destacado y estado como etiqueta. El texto plano
     * (para medir y fragmentar) es exactamente valor(): «N (ESTADO)» o SIN_OBS.
     *
     * @return array{texto:string,html:string}
     */
    private function celdaValor(?array $o, string $lado = ''): array
    {
        $texto = $this->valor($o);
        if ($o === null) {
            return ['texto' => $texto, 'html' => '<span class="sinobs">'.$this->e(self::SIN_OBS).'</span>'];
        }
        $n = $o['valor'] === null ? '—' : preg_replace('/\B(?=(\d{3})+(?!\d))/', ' ', (string) $o['valor']);
        $clase = $o['valor'] === null ? 'num falta' : 'num'.($lado ? " num-{$lado}" : '');
        $estado = $this->seguro($o['estado']);
        $tipo = $estado === 'DISPONIBLE' ? 'ok' : 'otro';

        return ['texto' => $texto, 'html' => "<span class=\"{$clase}\">{$this->e($n)}</span><br><span class=\"est est-{$tipo}\">({$this->e($estado)})</span>"];
    }

    private function e(string $t): string
    {
        return htmlspecialchars($this->seguro($t), ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8');
    }

    /** @param list<array{0:string,1:string,2:array}> $locs [etiqueta, lado, localidad] */
    private function tarjetas(array $locs): string
    {
        $celdas = '';
        foreach ($locs as [$etq, $lado, $l]) {
            $marca = $etq !== '' ? "<span class=\"marca marca-{$lado}\">{$etq}</span> " : '';
            $ancho = count($locs) > 1 ? 88 - 5.7 : 180 - 5.7; // menos relleno 8 pt por lado
            $celdas .= "<td class=\"tarjeta tarjeta-{$lado}\" style=\"width: {$ancho}mm\">{$marca}<span class=\"t-nombre\">".$this->html($this->seguro($l['nombre']), 0).'</span><br>'
                .'<span class="t-dato">'.$this->html($this->seguro("CVEGEO: {$l['clave_oficial']} · Municipio: {$l['municipio']}"), 0).'</span><br>'
                .'<span class="t-dato">'.$this->html($this->seguro($this->coords($l)), 0).'</span></td>';
        }
        $sep = count($locs) > 1 ? str_replace('</td><td', '</td><td class="hueco"></td><td', $celdas) : $celdas;

        return "<table class=\"tarjetas\"><tr>{$sep}</tr></table>";
    }

    /**
     * Título + tabla. Si la sección es breve (≈ menos de media página) se mantiene unida para que
     * el título y el encabezado no queden solos al pie; las largas fluyen y se fragmentan.
     */
    private function seccion(string $titulo, string $tabla): string
    {
        $h2 = '<h2>'.$this->e($titulo).'</h2>';

        return mb_strlen(strip_tags($tabla)) < 1800
            ? '<div class="junta">'.$h2.$tabla.'</div>'
            : $h2.$tabla;
    }

    private function aviso(string $texto): string
    {
        return '<div class="aviso">'.$this->html($this->seguro($texto), 0).'</div>';
    }

    /** Unidad y universo íntegros de cada indicador, a ancho legible (referenciados desde la tabla). */
    private function definiciones(array $defs): string
    {
        $filas = '';
        $this->fila = 0;
        foreach ($defs as [$clave, $unidad, $universo]) {
            $filas .= $this->filas([$clave, $unidad, $universo], self::ANCHOS_DEF, $clave);
        }

        return $this->seccion('Definiciones: unidad y universo', $this->tabla(['Indicador', 'Unidad', 'Universo'], self::ANCHOS_DEF, $filas));
    }

    private function coords(array $l): string
    {
        return $l['latitud'] === null || $l['longitud'] === null
            ? 'Coordenadas: sin dato'
            : "Coordenadas (WGS84): {$l['latitud']}, {$l['longitud']}";
    }

    private function fuentes(array $fuentes): string
    {
        if ($fuentes === []) {
            return '<h2>Fuentes</h2>'.$this->p('No hay fuentes: no existen observaciones para citar.');
        }
        $filas = '';
        $this->fila = 0;
        foreach ($fuentes as $f) {
            $filas .= $this->filas([$f['codigo'], $f['institucion'], $f['titulo'], $f['edicion'] ?? 'sin dato', $f['enlace'] ?? 'sin dato', $f['fecha_consulta'] ?? 'sin dato'], self::ANCHOS_FUENTES, $f['codigo']);
        }

        return $this->seccion('Fuentes', $this->tabla(['Código', 'Institución', 'Título', 'Edición', 'Enlace', 'Fecha de consulta'], self::ANCHOS_FUENTES, $filas));
    }

    private function cabecera(string $titulo, string $tipo, int $periodo, DateTimeInterface $emision): string
    {
        return '<div class="banda"><div class="marca-sitio">CONSULTA TERRITORIAL · CELAYA · ITER 2020 · '.$this->e(mb_strtoupper($tipo)).'</div>'
            .'<h1>'.$this->html($this->seguro($titulo), 100).'</h1></div>'
            .'<table class="fechas"><tr><td class="f-periodo"><span class="f-etq">Periodo de los datos: </span><span class="f-val">'.$periodo.'</span>.</td>'
            .'<td class="f-emision"><span class="f-etq">Fecha de emisión de este documento: </span><span class="f-val2">'.$emision->format('Y-m-d').'</span>.</td></tr></table>'
            .'<p class="nota-fechas">El periodo es el año al que corresponden los datos; la fecha de emisión es el día en que se generó el PDF.</p>';
    }

    private function tabla(array $titulos, array $anchos, string $filas, array $clases = []): string
    {
        $col = implode('', array_map(fn ($w) => "<col style=\"width: {$w}mm\">", $anchos));
        $th = '';
        foreach ($titulos as $k => $t) {
            // dompdf no aplica <col>: el ancho va en la celda de encabezado (primera fila, diseño fijo).
            $th .= '<th'.(isset($clases[$k]) ? " class=\"{$clases[$k]}\"" : '')." style=\"width: ".$this->anchoContenido($anchos[$k])."mm\">".$this->html($this->seguro($t), $this->porLinea($anchos[$k])).'</th>';
        }

        return "<table><colgroup>{$col}</colgroup><thead><tr>{$th}</tr></thead><tbody>{$filas}</tbody></table>";
    }

    /**
     * Una fila lógica → una o más filas físicas: ninguna celda supera LINEAS_POR_FRAGMENTO líneas
     * estimadas. Las filas de continuación repiten la clave seguida de «(cont.)» en la primera
     * columna cuando esta ya terminó, y dejan vacías las celdas agotadas.
     */
    private function filas(array $celdas, array $anchos, string $clave, array $clases = []): string
    {
        $partes = [];
        $maquetadas = [];
        foreach (array_values($celdas) as $k => $c) {
            if (is_array($c)) { // celda corta ya maquetada (valor): se mide con su texto plano
                $partes[] = $this->fragmentar($this->seguro($c['texto']), $this->porLinea($anchos[$k]));
                $maquetadas[$k] = $c['html'];

                continue;
            }
            $partes[] = $this->fragmentar($this->seguro($c), $this->porLinea($anchos[$k]));
        }
        $zebra = ($this->fila++ % 2) === 1 ? ' par' : '';
        $n = max(array_map('count', $partes));
        $html = '';
        for ($f = 0; $f < $n; $f++) {
            $tr = '';
            foreach ($partes as $k => $trozos) {
                $texto = $trozos[$f] ?? '';
                if ($k === 0 && $f > 0 && ! isset($trozos[$f])) {
                    $texto = $this->seguro($clave).' (cont.)';
                }
                $contenido = isset($maquetadas[$k]) && count($partes[$k]) === 1 && $f === 0
                    ? $maquetadas[$k]
                    : $this->html($texto, $this->porLinea($anchos[$k]));
                $clase = trim(($k === 0 ? 'c-ind' : '').' '.($clases[$k] ?? ''));
                $tr .= ($clase !== '' ? "<td class=\"{$clase}\">" : '<td>').$contenido.'</td>';
            }
            $html .= $f > 0 ? "<tr class=\"cont{$zebra}\">{$tr}</tr>" : "<tr class=\"fila{$zebra}\">{$tr}</tr>";
        }

        return $html;
    }

    /** Ancho de contenido de una celda en mm: columna menos relleno (3 pt por lado) y borde (0,4 pt). */
    private function anchoContenido(float $anchoMm): string
    {
        return number_format($anchoMm - 6.4 * 25.4 / 72, 2, '.', '');
    }

    /** Ancho útil de una columna en puntos tipográficos. */
    private function porLinea(float $anchoMm): float
    {
        return $anchoMm * 72 / 25.4 - self::HOLGURA_PT;
    }

    /** Ancho medido de un carácter con la métrica real de DejaVu Sans (el mayor entre normal y negrita). */
    private static function ancho(string $c): float
    {
        if (! isset(self::$anchos[$c])) {
            self::$metricas ??= (new Dompdf(self::opciones()))->getFontMetrics();
            $normal = self::$metricas->getFont('DejaVu Sans');
            $negrita = self::$metricas->getFont('DejaVu Sans', 'bold');
            self::$anchos[$c] = max(self::$metricas->getTextWidth($c, $normal, self::PT_CELDA), self::$metricas->getTextWidth($c, $negrita, self::PT_CELDA));
        }

        return self::$anchos[$c];
    }

    private static function anchoTexto(string $t): float
    {
        $w = 0.0;
        foreach (mb_str_split($t) as $c) {
            $w += self::ancho($c);
        }

        return $w;
    }

    /**
     * Parte el texto (sin perder ni añadir caracteres) en fragmentos de como máximo
     * LINEAS_POR_FRAGMENTO líneas medidas de ancho $porLinea pt.
     *
     * @return list<string>
     */
    private function fragmentar(string $texto, float $porLinea): array
    {
        $fragmentos = [];
        $actual = '';
        $lineas = 0;
        foreach (explode("\n", $texto) as $i => $parrafo) {
            $piezas = $this->lineas($parrafo, $porLinea);
            foreach ($piezas as $j => $pieza) {
                if ($lineas >= ($fragmentos === [] ? self::LINEAS_PRIMER_FRAGMENTO : self::LINEAS_POR_FRAGMENTO)) {
                    $fragmentos[] = $actual;
                    $actual = '';
                    $lineas = 0;
                    // El salto que separaba párrafos se conserva al inicio del siguiente fragmento implícitamente.
                } elseif ($j === 0 && $i > 0) {
                    $actual .= "\n";
                }
                $actual .= $pieza;
                $lineas++;
            }
        }
        $fragmentos[] = $actual;

        return $fragmentos;
    }

    /**
     * Ajuste de línea estimado por palabras (con su espacio final); una palabra más larga que la
     * línea se corta. La concatenación de las líneas devuelve exactamente el párrafo.
     *
     * @return list<string>
     */
    private function lineas(string $parrafo, float $porLinea): array
    {
        if ($parrafo === '') {
            return [''];
        }
        $lineas = [];
        $actual = '';
        $ancho = 0.0;
        foreach (preg_split('/(?<= )/u', $parrafo, -1, PREG_SPLIT_NO_EMPTY) as $palabra) {
            $wPalabra = self::anchoTexto(rtrim($palabra));
            if ($actual !== '' && $ancho + $wPalabra > $porLinea) {
                $lineas[] = $actual;
                [$actual, $ancho] = ['', 0.0];
            }
            if ($wPalabra <= $porLinea) {
                $actual .= $palabra;
                $ancho += self::anchoTexto($palabra);

                continue;
            }
            foreach (mb_str_split($palabra) as $c) { // palabra más ancha que la columna: se corta por carácter
                $wc = self::ancho($c);
                if ($actual !== '' && $ancho + $wc > $porLinea && $c !== ' ') {
                    $lineas[] = $actual;
                    [$actual, $ancho] = ['', 0.0];
                }
                $actual .= $c;
                $ancho += $wc;
            }
        }
        $lineas[] = $actual;

        return $lineas;
    }

    private function p(string $texto): string
    {
        return '<p>'.$this->html($this->seguro($texto), 110).'</p>';
    }

    /**
     * Texto presentable sin pérdida: NFC; \r y \t como espacio; controles, marcas bidireccionales y
     * todo carácter sin glifo en DejaVu Sans (normal y negrita) → `[U+XXXX]`.
     */
    private function seguro(mixed $valor): string
    {
        $texto = (string) ($valor ?? '');
        if (! mb_check_encoding($texto, 'UTF-8')) {
            $texto = mb_scrub($texto, 'UTF-8');
        }
        if (class_exists(\Normalizer::class)) {
            $texto = \Normalizer::normalize($texto, \Normalizer::FORM_C) ?: $texto;
        }
        $texto = str_replace(["\r\n", "\r", "\t"], ["\n", ' ', ' '], $texto);
        $glifos = self::glifos();

        return preg_replace_callback('/[^\n]/u', function ($m) use ($glifos) {
            $cp = mb_ord($m[0]);
            $invisible = $cp < 0x20 || ($cp >= 0x7F && $cp <= 0x9F) || ($cp >= 0x200B && $cp <= 0x200F)
                || ($cp >= 0x2028 && $cp <= 0x202E) || ($cp >= 0x2066 && $cp <= 0x2069) || $cp === 0xFEFF || $cp === 0xAD;

            return ($invisible || ! isset($glifos[$cp])) ? sprintf('[U+%04X]', $cp) : $m[0];
        }, $texto) ?? '';
    }

    /** Escapa y conserva saltos. Las palabras sin espacios las parte dompdf (`word-wrap: break-word`). */
    private function html(string $seguro, float $porLinea): string
    {
        return nl2br(htmlspecialchars($seguro, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'), false);
    }

    /** @return array<int, true> code points con glifo en DejaVu Sans normal y negrita. */
    private static function glifos(): array
    {
        if (self::$glifos !== null) {
            return self::$glifos;
        }
        $dir = base_path('vendor/dompdf/dompdf/lib/fonts');
        $sets = [];
        foreach (['DejaVuSans.ttf', 'DejaVuSans-Bold.ttf'] as $archivo) {
            $fuente = Font::load("{$dir}/{$archivo}");
            $fuente->parse();
            $sets[] = $fuente->getUnicodeCharMap();
            $fuente->close();
        }

        return self::$glifos = array_fill_keys(array_keys(array_intersect_key($sets[0], $sets[1])), true);
    }

    /** Sin recursos remotos, PHP ni JavaScript; acceso a archivos limitado al paquete dompdf. */
    private static function opciones(): Options
    {
        $opciones = new Options;
        $opciones->setIsRemoteEnabled(false);
        $opciones->setIsPhpEnabled(false);
        $opciones->setIsJavascriptEnabled(false);
        $opciones->setDefaultFont('DejaVu Sans');
        $opciones->setChroot([base_path('vendor/dompdf/dompdf')]);
        $opciones->setTempDir(sys_get_temp_dir());
        $opciones->setFontCache(storage_path('framework/cache'));

        return $opciones;
    }

    private function pdf(string $titulo, string $cuerpo): string
    {
        $html = '<!doctype html><html lang="es"><head><meta charset="utf-8"><title>'.htmlspecialchars($this->seguro($titulo)).'</title><style>
            @page { size: A4; margin: 15mm 15mm 18mm 15mm; }
            body { font-family: "DejaVu Sans"; font-size: 8.5pt; line-height: 1.3; color: #1b2b3a; }
            p, div { word-wrap: break-word; }
            .banda { background: #0b2a4a; color: #ffffff; padding: 9pt 11pt 8pt; border-bottom: 3pt solid #13a3b4; }
            .marca-sitio { font-size: 7pt; letter-spacing: 1pt; color: #8fe3ec; font-weight: bold; margin-bottom: 3pt; }
            h1 { font-size: 15pt; margin: 0; color: #ffffff; word-wrap: break-word; }
            h2 { font-size: 10.5pt; margin: 12pt 0 4pt; color: #0b2a4a; border-left: 3pt solid #13a3b4; padding-left: 5pt; }
            table { width: 180mm; border-collapse: collapse; } thead { display: table-header-group; }
            th, td { border: 0.4pt solid #c9d6e2; padding: 2pt 3pt; vertical-align: top; font-size: 7.5pt; line-height: 9.4pt; text-align: left; word-wrap: break-word; overflow-wrap: anywhere; }
            th { background: #0b2a4a; color: #ffffff; border-color: #0b2a4a; } th.th-a { background: #0d7480; border-color: #0d7480; } th.th-b { background: #2f4f99; border-color: #2f4f99; }
            tr { page-break-inside: avoid; } tr.par td { background: #f1f6fa; } tr.cont td { border-top: 0.4pt dashed #9fb3c4; }
            td.c-ind { color: #0b2a4a; } td.lado-a { border-left-color: #8fd0d6; } td.lado-b { border-left-color: #a9b9e0; }
            .num { font-size: 10pt; line-height: 12pt; font-weight: bold; color: #0b2a4a; } .num-a { color: #0d6670; } .num-b { color: #2a4689; }
            .num.falta { color: #7a8794; }
            .est { font-size: 6.5pt; font-weight: bold; } .est-ok { color: #0d6670; } .est-otro { color: #8a5a00; }
            .sinobs { color: #6b7785; font-style: italic; }
            table.fechas { margin: 6pt 0 2pt; } table.fechas td { border: 0; padding: 4pt 6pt; font-size: 8pt; }
            td.f-periodo { background: #e3f5f7; border-left: 3pt solid #13a3b4; } td.f-emision { background: #eef1f5; border-left: 3pt solid #8a99a8; }
            .f-etq { color: #3f5568; } .f-val { font-size: 11pt; font-weight: bold; color: #0d6670; } .f-val2 { font-weight: bold; color: #3f5568; }
            .nota-fechas { font-size: 7pt; color: #5a6b7b; margin: 2pt 0 6pt; }
            table.tarjetas td { border: 0; padding: 6pt 8pt; vertical-align: top; font-size: 7.5pt; } table.tarjetas td.hueco { width: 4mm; padding: 0; background: #ffffff; }
            td.tarjeta-a { background: #e6f5f6; border-top: 3pt solid #13a3b4; } td.tarjeta-b { background: #e9eef9; border-top: 3pt solid #3f63b5; }
            .t-nombre { font-size: 11.5pt; font-weight: bold; color: #0b2a4a; } .t-dato { color: #3f5568; }
            .marca { font-weight: bold; color: #ffffff; padding: 1pt 4pt; font-size: 9pt; } .marca-a { background: #0d7480; } .marca-b { background: #2f4f99; }
            .junta { page-break-inside: avoid; }
            .aviso { margin: 8pt 0 2pt; padding: 5pt 7pt; background: #fff8e6; border-left: 3pt solid #e0a526; font-size: 7.5pt; color: #4a3b12; }
        </style></head><body>'.$cuerpo.'</body></html>';

        $dompdf = new Dompdf(self::opciones());
        $dompdf->loadHtml($html, 'UTF-8');
        $dompdf->setPaper('A4');
        $dompdf->addInfo('Title', $this->seguro($titulo));
        $dompdf->addInfo('Author', 'Consulta Territorial');
        $dompdf->addInfo('Subject', 'Ficha de consulta territorial');
        $dompdf->render();
        $dompdf->getCanvas()->page_text(42, 815, 'Consulta Territorial · datos tal como están registrados', $dompdf->getFontMetrics()->getFont('DejaVu Sans'), 7, [0.35, 0.42, 0.48]);
        $dompdf->getCanvas()->page_text(500, 815, 'Página {PAGE_NUM} de {PAGE_COUNT}', $dompdf->getFontMetrics()->getFont('DejaVu Sans'), 8, [0.04, 0.16, 0.29]);

        return $dompdf->output();
    }
}
