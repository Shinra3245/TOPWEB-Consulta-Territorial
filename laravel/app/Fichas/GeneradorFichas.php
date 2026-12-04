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
    private const ANCHOS_IND = [28, 18, 48, 28, 22, 36];

    private const ANCHOS_COMP = [32, 18, 48, 41, 41];

    private const ANCHOS_FUENTES = [24, 30, 42, 24, 40, 20];

    /** Tamaño de letra de las celdas (pt) y líneas máximas por fragmento: dompdf usa ~12 pt por línea con DejaVu a 7,5 pt; 40 líneas ≈ 480 pt, con holgura del 40 % frente a los ~700 pt útiles bajo el encabezado repetido. */
    private const PT_CELDA = 7.5;

    private const LINEAS_POR_FRAGMENTO = 40;

    /** Margen de seguridad sobre el ancho medido (relleno 3 pt por lado, bordes y redondeos). */
    private const HOLGURA_PT = 9;

    /** @var array<string, float> ancho en pt de cada carácter a PT_CELDA (normal y negrita: el mayor) */
    private static array $anchos = [];

    private static ?FontMetrics $metricas = null;

    private const AVISO = 'Los valores se reproducen tal como están registrados, cada uno con su universo; no se calculan porcentajes, '
        .'diferencias ni totales, y no se compara entre universos distintos. «—» indica que el dato no está disponible '
        .'(ver el estado y la nota); 0 es un valor registrado.';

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
        foreach ($catalogo as $i) {
            $o = $obs[$i['clave']] ?? null;
            $filas .= $this->filas(["{$i['clave']}\n{$i['descripcion']}", $i['unidad'], $i['universo'], $this->valor($o), $o['fuente'] ?? '—', ($o['nota'] ?? null) ?: '—'], self::ANCHOS_IND, $i['clave']);
        }
        foreach ($obs as $clave => $o) { // observaciones de indicadores fuera del catálogo (no debería ocurrir)
            if (! in_array($clave, $claves, true)) {
                $filas .= $this->filas([$o['indicador'], $o['unidad'], $o['universo'], $this->valor($o), $o['fuente'], $o['nota'] ?: '—'], self::ANCHOS_IND, (string) $clave);
            }
        }

        $cuerpo = $this->cabecera("Ficha de localidad: {$loc['nombre']}", $periodo, $emision)
            .$this->p("CVEGEO: {$loc['clave_oficial']} · Municipio: {$loc['municipio']} · ".$this->coords($loc))
            .$this->p(self::AVISO)
            .'<h2>Indicadores</h2>'.$this->tabla(['Indicador', 'Unidad', 'Universo', 'Valor (estado)', 'Fuente', 'Nota'], self::ANCHOS_IND, $filas)
            .$this->fuentes($detalle['fuentes']);

        return $this->pdf("Ficha {$loc['clave_oficial']} {$periodo}", $cuerpo);
    }

    public function comparacion(array $comp, DateTimeInterface $emision): string
    {
        [$a, $b, $periodo] = [$comp['localidad_a'], $comp['localidad_b'], $comp['periodo']];
        $lado = fn (?array $o) => $o === null ? self::SIN_OBS
            : $this->valor($o)."\nFuente: {$o['fuente']}".($o['nota'] ? "\nNota: {$o['nota']}" : '');

        $filas = '';
        foreach ($comp['indicadores'] as $c) {
            $i = $c['indicador'];
            $filas .= $this->filas(["{$i['clave']}\n{$i['descripcion']}", $i['unidad'], $i['universo'], $lado($c['a']), $lado($c['b'])], self::ANCHOS_COMP, $i['clave']);
        }

        $cuerpo = $this->cabecera("Ficha comparativa: {$a['nombre']} y {$b['nombre']}", $periodo, $emision)
            .$this->p("A: {$a['nombre']} (CVEGEO {$a['clave_oficial']}, {$a['municipio']}) · ".$this->coords($a))
            .$this->p("B: {$b['nombre']} (CVEGEO {$b['clave_oficial']}, {$b['municipio']}) · ".$this->coords($b))
            .$this->p(self::AVISO)
            .$this->p('Los valores de A y B se muestran lado a lado sin ordenar ni elegir una localidad.')
            .'<h2>Indicadores</h2>'.$this->tabla(['Indicador', 'Unidad', 'Universo', "A: {$a['clave_oficial']}", "B: {$b['clave_oficial']}"], self::ANCHOS_COMP, $filas)
            .$this->fuentes($comp['fuentes']);

        return $this->pdf("Ficha comparativa {$a['clave_oficial']} {$b['clave_oficial']} {$periodo}", $cuerpo);
    }

    /** Cero se muestra como 0; no disponible, como guion con su estado; fila ausente, explícita. */
    private function valor(?array $o): string
    {
        if ($o === null) {
            return self::SIN_OBS;
        }
        $n = $o['valor'] === null ? '—' : number_format($o['valor'], 0, '', ' ');

        return "{$n} ({$o['estado']})";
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
        foreach ($fuentes as $f) {
            $filas .= $this->filas([$f['codigo'], $f['institucion'], $f['titulo'], $f['edicion'] ?? 'sin dato', $f['enlace'] ?? 'sin dato', $f['fecha_consulta'] ?? 'sin dato'], self::ANCHOS_FUENTES, $f['codigo']);
        }

        return '<h2>Fuentes</h2>'.$this->tabla(['Código', 'Institución', 'Título', 'Edición', 'Enlace', 'Fecha de consulta'], self::ANCHOS_FUENTES, $filas);
    }

    private function cabecera(string $titulo, int $periodo, DateTimeInterface $emision): string
    {
        return '<h1>'.$this->html($this->seguro($titulo), 100).'</h1>'
            .$this->p("Periodo de los datos: {$periodo}. Fecha de emisión de este documento: {$emision->format('Y-m-d')}. "
                .'El periodo es el año al que corresponden los datos; la fecha de emisión es el día en que se generó el PDF.');
    }

    private function tabla(array $titulos, array $anchos, string $filas): string
    {
        $col = implode('', array_map(fn ($w) => "<col style=\"width: {$w}mm\">", $anchos));
        $th = '';
        foreach ($titulos as $k => $t) {
            $th .= '<th>'.$this->html($this->seguro($t), $this->porLinea($anchos[$k])).'</th>';
        }

        return "<table><colgroup>{$col}</colgroup><thead><tr>{$th}</tr></thead><tbody>{$filas}</tbody></table>";
    }

    /**
     * Una fila lógica → una o más filas físicas: ninguna celda supera LINEAS_POR_FRAGMENTO líneas
     * estimadas. Las filas de continuación repiten la clave seguida de «(cont.)» en la primera
     * columna cuando esta ya terminó, y dejan vacías las celdas agotadas.
     */
    private function filas(array $celdas, array $anchos, string $clave): string
    {
        $partes = [];
        foreach (array_values($celdas) as $k => $c) {
            $partes[] = $this->fragmentar($this->seguro($c), $this->porLinea($anchos[$k]));
        }
        $n = max(array_map('count', $partes));
        $html = '';
        for ($f = 0; $f < $n; $f++) {
            $tr = '';
            foreach ($partes as $k => $trozos) {
                $texto = $trozos[$f] ?? '';
                if ($k === 0 && $f > 0 && ! isset($trozos[$f])) {
                    $texto = $this->seguro($clave).' (cont.)';
                }
                $tr .= '<td>'.$this->html($texto, $this->porLinea($anchos[$k])).'</td>';
            }
            $html .= $f > 0 ? "<tr class=\"cont\">{$tr}</tr>" : "<tr>{$tr}</tr>";
        }

        return $html;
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
                if ($lineas >= self::LINEAS_POR_FRAGMENTO) {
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
            body { font-family: "DejaVu Sans"; font-size: 8.5pt; line-height: 1.3; }
            h1 { font-size: 15pt; margin: 0 0 4pt; word-wrap: break-word; } p { word-wrap: break-word; } h2 { font-size: 11pt; margin: 10pt 0 4pt; }
            table { width: 180mm; border-collapse: collapse; table-layout: fixed; } thead { display: table-header-group; }
            th, td { border: 0.4pt solid #9ca3af; padding: 2pt 3pt; vertical-align: top; font-size: 7.5pt; line-height: 9.4pt; text-align: left; word-wrap: break-word; overflow-wrap: anywhere; }
            th { background: #e5e7eb; } tr { page-break-inside: avoid; } tr.cont td { border-top: 0.4pt dashed #9ca3af; }
        </style></head><body>'.$cuerpo.'</body></html>';

        $dompdf = new Dompdf(self::opciones());
        $dompdf->loadHtml($html, 'UTF-8');
        $dompdf->setPaper('A4');
        $dompdf->addInfo('Title', $this->seguro($titulo));
        $dompdf->addInfo('Author', 'Consulta Territorial');
        $dompdf->addInfo('Subject', 'Ficha de consulta territorial');
        $dompdf->render();
        $dompdf->getCanvas()->page_text(500, 815, 'Página {PAGE_NUM} de {PAGE_COUNT}', $dompdf->getFontMetrics()->getFont('DejaVu Sans'), 8);

        return $dompdf->output();
    }
}
