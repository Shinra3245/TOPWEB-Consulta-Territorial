<?php

namespace App\Datos;

/**
 * Metadatos documentados del dataset T02 (ITER 2020, 20 localidades de Celaya) y su validación.
 * Copia fiel de backend/app/services/carga_dataset.py: misma fuente, edición, fecha de consulta,
 * descripción y universo (texto literal del diccionario oficial del ZIP ITER Guanajuato,
 * ver docs/semana-1/04-fuentes-calidad.md §7–§8). No descarga nada ni modifica los CSV.
 */
final class DatasetT02
{
    public const COLUMNAS_CATALOGO = ['clave_localidad', 'nombre_localidad', 'indicador', 'periodo', 'unidad', 'valor', 'estado', 'fuente'];

    public const COLUMNAS_COORDENADAS = ['clave_localidad', 'nombre_localidad', 'latitud', 'longitud', 'fuente'];

    public const MUNICIPIO_CLAVE = '11007';

    public const MUNICIPIO_NOMBRE = 'Celaya';

    public const FUENTE_OBSERVACIONES = 'INEGI_CENSO_2020';

    public const FUENTE_COORDENADAS = 'INEGI_ITER_2020_GUANAJUATO';

    /** Caja holgada de Guanajuato: detecta signos o ejes invertidos, no valida el punto. */
    public const LATITUD = ['19.8', '21.9'];

    public const LONGITUD = ['-102.2', '-99.5'];

    private const INSTITUCION = 'Instituto Nacional de Estadística y Geografía, INEGI';

    private const ENLACE = 'https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/iter/iter_11_cpv2020_csv.zip';

    private const EDICION = 'Datos oportunos; diccionario cuarta edición; metadatos modificados el 2022-05-19';

    /** Fecha de la consulta efectivamente usada (04-fuentes-calidad.md §7); no se atribuye otra. */
    private const FECHA_CONSULTA = '2026-11-23';

    public const INDICADORES = [
        'POBTOT' => [
            'descripcion' => 'Población total',
            'unidad' => 'persona',
            'universo' => 'Total de personas que residen habitualmente en el país, la entidad federativa, el municipio o la demarcación territorial y la localidad. Incluye la estimación del número de personas en viviendas particulares sin información de ocupantes. Incluye a la población que no especificó su edad.',
        ],
        'VIVPAR_HAB' => [
            'descripcion' => 'Viviendas particulares habitadas',
            'unidad' => 'vivienda',
            'universo' => 'Viviendas particulares habitadas de cualquier clase: casa única en el terreno; casa que comparte terreno con otra(s); casa dúplex; departamento en edificio; vivienda en vecindad o cuartería; vivienda en cuarto de azotea de un edificio; local no construido para habitación, vivienda móvil; refugio y no especificado de vivienda particular. Excluye a las viviendas particulares sin información de ocupantes.',
        ],
        'VPH_C_ELEC' => [
            'descripcion' => 'Viviendas particulares habitadas que disponen de energía eléctrica',
            'unidad' => 'vivienda',
            'universo' => 'Viviendas particulares habitadas que tienen energía eléctrica. Comprende las viviendas particulares para las que se captaron las características de la vivienda, clasificadas como: casa única en el terreno; casa que comparte terreno con otra(s); casa dúplex; departamento en edificio; vivienda en vecindad o cuartería; vivienda en cuarto de azotea de un edificio y no especificado de vivienda particular. Incluye a las viviendas particulares sin información de ocupantes.',
        ],
    ];

    /** @return array<string, array<string, string>> */
    public static function fuentes(): array
    {
        $comun = ['institucion' => self::INSTITUCION, 'enlace' => self::ENLACE, 'edicion' => self::EDICION, 'fecha_consulta' => self::FECHA_CONSULTA];

        return [
            self::FUENTE_OBSERVACIONES => ['titulo' => 'Principales resultados por localidad (ITER) del Censo de Población y Vivienda 2020. Datos oportunos. Guanajuato'] + $comun,
            self::FUENTE_COORDENADAS => ['titulo' => 'ITER 2020 Guanajuato: LATITUD y LONGITUD de localidad (grados, minutos y segundos del ITER convertidos a grados decimales)'] + $comun,
        ];
    }

    /**
     * Lee y valida ambos CSV por completo; reúne TODOS los errores antes de fallar.
     *
     * @return array{localidades: array<string, array{clave:string, nombre:string, latitud:?string, longitud:?string}>, observaciones: list<array{clave:string, indicador:string, periodo:int, valor:int, fuente:string}>}
     *
     * @throws DatasetInvalido
     */
    public static function leer(string $catalogo, string $coordenadas): array
    {
        $errores = [];
        $locs = [];
        $obs = [];
        $vistos = [];

        foreach (self::filas($catalogo, self::COLUMNAS_CATALOGO, $errores) as $n => $f) {
            $donde = "catálogo fila {$n}";
            $clave = $f['clave_localidad'];
            $nombre = trim($f['nombre_localidad']);
            $ind = $f['indicador'];
            if (! preg_match('/^[0-9]{9}$/', $clave)) {
                $errores[] = "{$donde}: clave_localidad debe ser texto de nueve dígitos";

                continue;
            }
            if (! str_starts_with($clave, self::MUNICIPIO_CLAVE)) {
                $errores[] = "{$donde}: la clave {$clave} no pertenece al municipio ".self::MUNICIPIO_CLAVE;
            }
            if ($nombre === '') {
                $errores[] = "{$donde}: nombre_localidad vacío";
            }
            $locs[$clave] ??= ['clave' => $clave, 'nombre' => $nombre, 'latitud' => null, 'longitud' => null];
            if ($locs[$clave]['nombre'] !== $nombre) {
                $errores[] = "{$donde}: nombre distinto para la clave {$clave}";
            }
            if (! isset(self::INDICADORES[$ind])) {
                $errores[] = "{$donde}: indicador desconocido '{$ind}'";

                continue;
            }
            if ($f['unidad'] !== self::INDICADORES[$ind]['unidad']) {
                $errores[] = "{$donde}: unidad '{$f['unidad']}' no coincide con la del indicador";
            }
            if (! ctype_digit($f['periodo']) || (int) $f['periodo'] < 1900 || (int) $f['periodo'] > 2100) {
                $errores[] = "{$donde}: periodo inválido";

                continue;
            }
            if ($f['fuente'] !== self::FUENTE_OBSERVACIONES) {
                $errores[] = "{$donde}: fuente '{$f['fuente']}' no es la fuente de observaciones documentada";
            }
            if ($f['estado'] !== 'DISPONIBLE') {
                $errores[] = "{$donde}: estado '{$f['estado']}' no admitido: el CSV no incluye el fundamento (nota) que exigen los estados no disponibles";

                continue;
            }
            if (! preg_match('/^(0|[1-9][0-9]*)$/', $f['valor']) || strlen($f['valor']) > 18) {
                $errores[] = "{$donde}: valor debe ser un entero no negativo sin signo ni decimales";

                continue;
            }
            $llave = "{$clave}/{$ind}/{$f['periodo']}";
            if (isset($vistos[$llave])) {
                $errores[] = "{$donde}: duplicado de {$llave}";

                continue;
            }
            $vistos[$llave] = true;
            $obs[] = ['clave' => $clave, 'indicador' => $ind, 'periodo' => (int) $f['periodo'], 'valor' => (int) $f['valor'], 'fuente' => $f['fuente']];
        }

        $coordsVistas = [];
        foreach (self::filas($coordenadas, self::COLUMNAS_COORDENADAS, $errores) as $n => $f) {
            $donde = "coordenadas fila {$n}";
            $clave = $f['clave_localidad'];
            if (! isset($locs[$clave])) {
                $errores[] = "{$donde}: la clave '{$clave}' no está en el catálogo";

                continue;
            }
            if (isset($coordsVistas[$clave])) {
                $errores[] = "{$donde}: coordenadas duplicadas para {$clave}";

                continue;
            }
            $coordsVistas[$clave] = true;
            if (trim($f['nombre_localidad']) !== $locs[$clave]['nombre']) {
                $errores[] = "{$donde}: nombre distinto del catálogo";
            }
            if ($f['fuente'] !== self::FUENTE_COORDENADAS) {
                $errores[] = "{$donde}: fuente de coordenadas inesperada";
            }
            $lat = self::decimal($f['latitud']);
            $lon = self::decimal($f['longitud']);
            if ($lat === null || $lon === null) {
                $errores[] = "{$donde}: latitud/longitud no numéricas o con más de 7 decimales";

                continue;
            }
            // Comparación en coma flotante: suficiente para una caja holgada; el valor guardado es la cadena exacta.
            if ((float) $lat < (float) self::LATITUD[0] || (float) $lat > (float) self::LATITUD[1]
                || (float) $lon < (float) self::LONGITUD[0] || (float) $lon > (float) self::LONGITUD[1]) {
                $errores[] = "{$donde}: coordenadas fuera del rango esperado para Guanajuato";

                continue;
            }
            $locs[$clave]['latitud'] = $lat;
            $locs[$clave]['longitud'] = $lon;
        }

        if ($obs === [] && $errores === []) {
            $errores[] = 'el catálogo no contiene observaciones';
        }
        if ($errores !== []) {
            throw new DatasetInvalido($errores);
        }
        // Las claves numéricas de un array PHP se vuelven enteros: usar SIEMPRE el campo 'clave' (texto).
        ksort($locs, SORT_STRING);

        return ['localidades' => $locs, 'observaciones' => $obs];
    }

    /** Normaliza a 7 decimales exactos (la precisión de la columna) sin redondear. */
    private static function decimal(string $v): ?string
    {
        if (! preg_match('/^(-?)([0-9]{1,3})(?:\.([0-9]{1,7}))?$/', trim($v), $m)) {
            return null;
        }

        return $m[1].ltrim($m[2], '0').($m[2] === str_repeat('0', strlen($m[2])) ? '0' : '').'.'.str_pad($m[3] ?? '', 7, '0');
    }

    /** @return array<int, array<string, string>> número de línea => fila */
    private static function filas(string $ruta, array $columnas, array &$errores): array
    {
        $nombre = basename($ruta);
        $fh = is_file($ruta) && is_readable($ruta) ? fopen($ruta, 'rb') : false;
        if ($fh === false) {
            $errores[] = "{$nombre}: no se pudo leer";

            return [];
        }
        $filas = [];
        try {
            $encabezado = fgetcsv($fh, escape: '');
            if (is_array($encabezado) && isset($encabezado[0])) {
                $encabezado[0] = preg_replace('/^\xEF\xBB\xBF/', '', (string) $encabezado[0]);
            }
            if ($encabezado !== $columnas) {
                $errores[] = "{$nombre}: encabezado inválido; se esperaba ".implode(',', $columnas);

                return [];
            }
            $n = 1;
            while (($fila = fgetcsv($fh, escape: '')) !== false) {
                $n++;
                if ($fila === [null]) {
                    continue; // línea vacía
                }
                if (count($fila) !== count($columnas) || ! mb_check_encoding(implode('', $fila), 'UTF-8')) {
                    $errores[] = "{$nombre} fila {$n}: número de columnas o codificación inválidos";

                    continue;
                }
                $filas[$n] = array_combine($columnas, $fila);
            }
        } finally {
            fclose($fh);
        }

        return $filas;
    }
}
