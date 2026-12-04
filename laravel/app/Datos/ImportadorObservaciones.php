<?php

namespace App\Datos;

use App\Models\Fuente;
use App\Models\Indicador;
use App\Models\Localidad;
use App\Models\Observacion;
use Illuminate\Support\Facades\DB;

/**
 * Importación atómica de observaciones desde CSV (equivale a backend/app/services/importacion.py).
 * Se valida el archivo completo antes de escribir; un solo error rechaza todo el lote.
 * La inserción corre dentro de la transacción de quien llama; una colisión concurrente la
 * detecta el UNIQUE de PostgreSQL y revierte todo.
 *
 * Valores provisionales (T09, pendientes de acuerdo del equipo): 2 MiB, 20 000 filas, 100 errores,
 * BOM tolerado, solo DISPONIBLE (el CSV no trae `nota`).
 */
class ImportadorObservaciones
{
    public const ENCABEZADO = ['clave_localidad', 'nombre_localidad', 'indicador', 'periodo', 'unidad', 'valor', 'estado', 'fuente'];

    public const MAX_BYTES = 2097152;

    public const MAX_FILAS = 20000;

    public const MAX_ERRORES = 100;

    /** @var list<array{fila:int,columna:?string,codigo:string,mensaje:string}> */
    private array $errores = [];

    /** Valida y, si todo es correcto, inserta. Devuelve cuántas filas insertó o lanza ImportacionInvalida. */
    public function importar(string $contenido): int
    {
        $this->errores = [];
        $filas = $this->leer($contenido);
        if ($filas === [] || $filas[0][1] !== self::ENCABEZADO) {
            $this->fallar(1, null, 'ENCABEZADO_INVALIDO', 'La primera línea debe ser exactamente: '.implode(',', self::ENCABEZADO));
        }
        $datos = array_slice($filas, 1);
        if ($datos === []) {
            $this->fallar(1, null, 'ARCHIVO_SIN_FILAS', 'El archivo no contiene filas de datos.');
        }

        $localidades = Localidad::query()->get()->keyBy('clave_oficial');
        $indicadores = Indicador::query()->get()->keyBy('clave');
        $fuentes = Fuente::query()->get()->keyBy('codigo');
        $validas = [];
        $vistas = [];

        foreach ($datos as [$n, $f]) {
            if (count($f) !== 8) {
                $this->err($n, null, 'COLUMNAS_INCORRECTAS', 'Se esperaban 8 columnas y hay '.count($f).'.');

                continue;
            }
            [$clave, $nombre, $ind, $per, $unidad, $valor, $estado, $fuente] = $f;
            $antes = count($this->errores);

            $loc = null;
            if (! preg_match('/^[0-9]{9}$/D', $clave)) {
                $this->err($n, 'clave_localidad', 'CLAVE_INVALIDA', 'La clave debe tener exactamente nueve dígitos (conserve los ceros iniciales).');
            } elseif (! isset($localidades[$clave])) {
                $this->err($n, 'clave_localidad', 'LOCALIDAD_INEXISTENTE', "La clave {$clave} no existe en el catálogo.");
            } else {
                $loc = $localidades[$clave];
                if ($nombre !== $loc->nombre) {
                    $this->err($n, 'nombre_localidad', 'NOMBRE_NO_COINCIDE', 'El nombre no coincide con el del catálogo para esa clave.');
                }
            }

            $indicador = $indicadores[$ind] ?? null;
            if ($indicador === null) {
                $this->err($n, 'indicador', 'INDICADOR_INEXISTENTE', 'El indicador '.self::corto($ind).' no existe en el catálogo.');
            } elseif ($unidad !== $indicador->unidad) {
                $this->err($n, 'unidad', 'UNIDAD_NO_COINCIDE', 'La unidad no coincide con la del indicador.');
            }

            $periodo = preg_match('/^[0-9]{4}$/D', $per) && (int) $per >= 1900 && (int) $per <= 2100 ? (int) $per : null;
            if ($periodo === null) {
                $this->err($n, 'periodo', 'PERIODO_INVALIDO', 'El periodo debe ser un año entero entre 1900 y 2100.');
            }

            $val = null;
            if (! in_array($estado, Observacion::ESTADOS, true)) {
                $this->err($n, 'estado', 'ESTADO_INVALIDO', 'El estado debe ser DISPONIBLE, SIN_DATO, RESERVADO o NO_APLICA.');
            } elseif ($estado === Observacion::DISPONIBLE) {
                // Longitud acotada y comparación como texto: sin desbordar a float.
                if (! preg_match('/^[0-9]{1,19}$/D', $valor) || (strlen($valor) === 19 && strcmp($valor, (string) PHP_INT_MAX) > 0)) {
                    $valor === ''
                        ? $this->err($n, 'valor', 'ESTADO_VALOR_INCONSISTENTE', 'Estado DISPONIBLE exige un valor (0 es un valor válido).')
                        : $this->err($n, 'valor', 'VALOR_INVALIDO', 'DISPONIBLE exige un entero mayor o igual a 0, sin separadores ni decimales.');
                } else {
                    $val = (int) $valor;
                }
            } else {
                if ($valor !== '') {
                    $this->err($n, 'valor', 'ESTADO_VALOR_INCONSISTENTE', "Estado {$estado} exige valor vacío.");
                }
                $this->err($n, 'estado', 'NOTA_REQUERIDA', "El estado {$estado} exige una nota con el fundamento de la fuente y el CSV no tiene columna nota; registre la observación por la API administrativa.");
            }

            $fu = $fuentes[$fuente] ?? null;
            if ($fu === null) {
                $this->err($n, 'fuente', 'FUENTE_INEXISTENTE', 'La fuente '.self::corto($fuente).' no existe.');
            }

            if (count($this->errores) === $antes && $loc && $indicador && $periodo !== null && $fu) {
                $k = "{$clave}|{$ind}|{$periodo}";
                if (isset($vistas[$k])) {
                    $this->err($n, null, 'DUPLICADO_EN_ARCHIVO', "Combinación localidad/indicador/periodo repetida (ya en la línea {$vistas[$k]}).");
                } else {
                    $vistas[$k] = $n;
                    $validas[] = [$n, ['localidad_id' => $loc->id, 'indicador_id' => $indicador->id, 'fuente_id' => $fu->id, 'periodo' => $periodo, 'valor' => $val, 'estado' => $estado, 'nota' => null]];
                }
            }
        }

        if ($this->errores === []) {
            $existentes = $this->existentes(array_column($validas, 1));
            foreach ($validas as [$n, $o]) {
                if (isset($existentes["{$o['localidad_id']}|{$o['indicador_id']}|{$o['periodo']}"])) {
                    $this->err($n, null, 'DUPLICADO_EN_BD', 'Ya existe una observación para esa localidad, indicador y periodo.');
                }
            }
        }
        if ($this->errores !== []) {
            usort($this->errores, fn ($a, $b) => $a['fila'] <=> $b['fila']);
            throw new ImportacionInvalida(array_slice($this->errores, 0, self::MAX_ERRORES), count($this->errores));
        }

        foreach (array_chunk(array_column($validas, 1), 1000) as $lote) {
            DB::table('observaciones')->insert($lote);
        }

        return count($validas);
    }

    /**
     * CSV RFC 4180 estricto (como csv.reader(strict=True) de Python): separador coma, comillas
     * dobles con "" como escape, fin de línea \n, \r\n o \r. Error si tras una comilla de cierre
     * no sigue separador o fin de línea, o si el archivo termina dentro de comillas.
     * Las líneas en blanco no son filas. Devuelve [[línea de inicio, campos], ...].
     */
    private function leer(string $c): array
    {
        if (! mb_check_encoding($c, 'UTF-8')) {
            $this->fallar(1, null, 'CODIFICACION_INVALIDA', 'El archivo debe estar codificado en UTF-8.');
        }
        if (str_starts_with($c, "\u{FEFF}")) {
            $c = substr($c, 3);
        }
        $filas = [];
        $campo = '';
        $fila = [];
        $linea = 1;
        $inicio = 1;
        $comillas = false;
        $cerrado = false;
        $tieneDatos = false;
        $largo = strlen($c);
        $finFila = function () use (&$filas, &$fila, &$campo, &$tieneDatos, &$inicio, &$linea, &$cerrado) {
            if ($tieneDatos) {
                $fila[] = $campo;
                $filas[] = [$inicio, $fila];
                if (count($filas) > self::MAX_FILAS + 1) {
                    $this->fallar(1, null, 'DEMASIADAS_FILAS', 'El archivo excede '.self::MAX_FILAS.' filas.');
                }
            }
            [$fila, $campo, $tieneDatos, $cerrado] = [[], '', false, false];
            $inicio = $linea;
        };
        for ($i = 0; $i < $largo; $i++) {
            $ch = $c[$i];
            if ($comillas) {
                if ($ch === '"') {
                    if ($i + 1 < $largo && $c[$i + 1] === '"') {
                        $campo .= '"';
                        $i++;
                    } else {
                        $comillas = false;
                        $cerrado = true;
                    }
                } else {
                    if ($ch === "\n" || ($ch === "\r" && ($c[$i + 1] ?? '') !== "\n")) {
                        $linea++;
                    }
                    $campo .= $ch;
                }

                continue;
            }
            if ($ch === ',') {
                $fila[] = $campo;
                [$campo, $tieneDatos, $cerrado] = ['', true, false];
            } elseif ($ch === "\n" || $ch === "\r") {
                if ($ch === "\r" && ($c[$i + 1] ?? '') === "\n") {
                    $i++;
                }
                $linea++;
                $finFila();
            } elseif ($cerrado) {
                $this->fallar($linea, null, 'CSV_MALFORMADO', 'CSV mal formado: se esperaba una coma después de la comilla de cierre.');
            } elseif ($ch === '"' && $campo === '') {
                [$comillas, $tieneDatos] = [true, true];
            } else {
                $campo .= $ch;
                $tieneDatos = true;
            }
        }
        if ($comillas) {
            $this->fallar($linea, null, 'CSV_MALFORMADO', 'CSV mal formado: el archivo termina dentro de un campo entre comillas.');
        }
        $finFila();

        return $filas;
    }

    /** Combinaciones ya guardadas (protegido para simular carreras en pruebas). */
    protected function existentes(array $obs): array
    {
        $hay = [];
        foreach (array_chunk($obs, 500) as $lote) {
            $q = Observacion::query()->select(['localidad_id', 'indicador_id', 'periodo']);
            $q->where(function ($w) use ($lote) {
                foreach ($lote as $o) {
                    $w->orWhere(fn ($x) => $x->where(['localidad_id' => $o['localidad_id'], 'indicador_id' => $o['indicador_id'], 'periodo' => $o['periodo']]));
                }
            });
            foreach ($q->get() as $r) {
                $hay["{$r->localidad_id}|{$r->indicador_id}|{$r->periodo}"] = true;
            }
        }

        return $hay;
    }

    /** Eco acotado del valor recibido (sin volcar celdas enormes en la respuesta). */
    private static function corto(string $v): string
    {
        return "'".(mb_strlen($v) > 60 ? mb_substr($v, 0, 60).'…' : $v)."'";
    }

    private function err(int $fila, ?string $columna, string $codigo, string $mensaje): void
    {
        $this->errores[] = ['fila' => $fila, 'columna' => $columna, 'codigo' => $codigo, 'mensaje' => $mensaje];
    }

    private function fallar(int $fila, ?string $columna, string $codigo, string $mensaje): never
    {
        throw new ImportacionInvalida([['fila' => $fila, 'columna' => $columna, 'codigo' => $codigo, 'mensaje' => $mensaje]], 1);
    }
}
