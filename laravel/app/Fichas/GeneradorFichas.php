<?php

namespace App\Fichas;

use DateTimeInterface;
use Dompdf\Dompdf;
use Dompdf\Options;

/**
 * Fichas PDF individual y comparativa generadas en el servidor (dompdf, fuente DejaVu Sans incluida).
 * Adaptación de backend/app/services/fichas.py: solo presentan lo que devuelve la API de lectura
 * (valores tal cual con unidad, universo, estado, fuente y nota). Los indicadores sin observación
 * se listan como «Sin observación registrada». Sin porcentajes, diferencias, totales ni ganador.
 * Todo texto se escapa; los caracteres de control se muestran como [U+XXXX] (no se pierden).
 * Sin recursos remotos ni PHP embebido.
 */
final class GeneradorFichas
{
    public const SIN_OBS = 'Sin observación registrada';

    private const AVISO = 'Los valores se reproducen tal como están registrados, cada uno con su universo; no se calculan porcentajes, '
        .'diferencias ni totales, y no se compara entre universos distintos. «—» indica que el dato no está disponible '
        .'(ver el estado y la nota); 0 es un valor registrado.';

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
            $filas .= $this->fila(["{$i['clave']}\n{$i['descripcion']}", $i['unidad'], $i['universo'], $this->valor($o), $o['fuente'] ?? '—', ($o['nota'] ?? null) ?: '—']);
        }
        foreach ($obs as $clave => $o) { // observaciones de indicadores fuera del catálogo (no debería ocurrir)
            if (! in_array($clave, $claves, true)) {
                $filas .= $this->fila([$o['indicador'], $o['unidad'], $o['universo'], $this->valor($o), $o['fuente'], $o['nota'] ?: '—']);
            }
        }

        $cuerpo = $this->cabecera("Ficha de localidad: {$loc['nombre']}", $periodo, $emision)
            .$this->p("CVEGEO: {$loc['clave_oficial']} · Municipio: {$loc['municipio']} · ".$this->coords($loc))
            .$this->p(self::AVISO)
            .'<h2>Indicadores</h2><table>'.$this->encabezado(['Indicador', 'Unidad', 'Universo', 'Valor (estado)', 'Fuente', 'Nota']).$filas.'</table>'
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
            $filas .= $this->fila(["{$i['clave']}\n{$i['descripcion']}", $i['unidad'], $i['universo'], $lado($c['a']), $lado($c['b'])]);
        }

        $cuerpo = $this->cabecera("Ficha comparativa: {$a['nombre']} y {$b['nombre']}", $periodo, $emision)
            .$this->p("A: {$a['nombre']} (CVEGEO {$a['clave_oficial']}, {$a['municipio']}) · ".$this->coords($a))
            .$this->p("B: {$b['nombre']} (CVEGEO {$b['clave_oficial']}, {$b['municipio']}) · ".$this->coords($b))
            .$this->p(self::AVISO)
            .$this->p('Los valores de A y B se muestran lado a lado sin ordenar ni elegir una localidad.')
            .'<h2>Indicadores</h2><table>'.$this->encabezado(['Indicador', 'Unidad', 'Universo', "A: {$a['clave_oficial']}", "B: {$b['clave_oficial']}"]).$filas.'</table>'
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
            $filas .= $this->fila([$f['codigo'], $f['institucion'], $f['titulo'], $f['edicion'] ?? 'sin dato', $f['enlace'] ?? 'sin dato', $f['fecha_consulta'] ?? 'sin dato'], [5]);
        }

        return '<h2>Fuentes</h2><table>'.$this->encabezado(['Código', 'Institución', 'Título', 'Edición', 'Enlace', 'Fecha de consulta']).$filas.'</table>';
    }

    private function cabecera(string $titulo, int $periodo, DateTimeInterface $emision): string
    {
        return '<h1>'.$this->t($titulo).'</h1>'
            .$this->p("Periodo de los datos: {$periodo}. Fecha de emisión de este documento: {$emision->format('Y-m-d')}. "
                .'El periodo es el año al que corresponden los datos; la fecha de emisión es el día en que se generó el PDF.');
    }

    private function encabezado(array $titulos): string
    {
        return '<thead><tr>'.implode('', array_map(fn ($t) => '<th>'.$this->t($t).'</th>', $titulos)).'</tr></thead>';
    }

    /** @param list<int> $sinCorte índices de columnas que no deben partirse (fechas) */
    private function fila(array $celdas, array $sinCorte = []): string
    {
        $html = '';
        foreach (array_values($celdas) as $k => $c) {
            $html .= (in_array($k, $sinCorte, true) ? '<td class="nw">' : '<td>').$this->t($c).'</td>';
        }

        return "<tr>{$html}</tr>";
    }

    private function p(string $texto): string
    {
        return '<p>'.$this->t($texto).'</p>';
    }

    /** Escapa HTML; conserva saltos; controles y no imprimibles → [U+XXXX]. */
    private function t(mixed $valor): string
    {
        $texto = (string) ($valor ?? '');
        if (! mb_check_encoding($texto, 'UTF-8')) {
            $texto = mb_convert_encoding($texto, 'UTF-8', 'UTF-8');
        }
        if (class_exists(\Normalizer::class)) {
            $texto = \Normalizer::normalize($texto, \Normalizer::FORM_C) ?: $texto;
        }
        $texto = preg_replace_callback('/[\x{0}-\x{8}\x{B}-\x{1F}\x{7F}-\x{9F}\x{200B}-\x{200F}\x{2028}-\x{202E}\x{2066}-\x{2069}\x{FEFF}]/u',
            fn ($m) => sprintf('[U+%04X]', mb_ord($m[0])), str_replace(["\r", "\t"], ' ', $texto));

        return nl2br(htmlspecialchars($texto, ENT_QUOTES | ENT_SUBSTITUTE, 'UTF-8'), false);
    }

    private function pdf(string $titulo, string $cuerpo): string
    {
        $html = '<!doctype html><html lang="es"><head><meta charset="utf-8"><title>'.$this->t($titulo).'</title><style>
            @page { size: A4; margin: 15mm 15mm 18mm 15mm; }
            body { font-family: "DejaVu Sans"; font-size: 8.5pt; line-height: 1.3; }
            h1 { font-size: 15pt; margin: 0 0 4pt; } h2 { font-size: 11pt; margin: 10pt 0 4pt; }
            table { width: 100%; border-collapse: collapse; } thead { display: table-header-group; }
            th, td { border: 0.4pt solid #9ca3af; padding: 2pt 3pt; vertical-align: top; font-size: 7.5pt; text-align: left; word-wrap: break-word; }
            th { background: #e5e7eb; } td.nw { white-space: nowrap; } tr { page-break-inside: auto; }
        </style></head><body>'.$cuerpo.'</body></html>';

        $opciones = new Options;
        $opciones->setIsRemoteEnabled(false);
        $opciones->setIsPhpEnabled(false);
        $opciones->setIsJavascriptEnabled(false);
        $opciones->setDefaultFont('DejaVu Sans');
        $opciones->setChroot([base_path('vendor/dompdf/dompdf')]);
        $opciones->setTempDir(sys_get_temp_dir());
        $opciones->setFontCache(storage_path('framework/cache'));

        $dompdf = new Dompdf($opciones);
        $dompdf->loadHtml($html, 'UTF-8');
        $dompdf->setPaper('A4');
        $dompdf->addInfo('Title', $titulo);
        $dompdf->addInfo('Author', 'Consulta Territorial');
        $dompdf->addInfo('Subject', 'Ficha de consulta territorial');
        $dompdf->render();
        $dompdf->getCanvas()->page_text(500, 815, 'Página {PAGE_NUM} de {PAGE_COUNT}', $dompdf->getFontMetrics()->getFont('DejaVu Sans'), 8);

        return $dompdf->output();
    }
}
