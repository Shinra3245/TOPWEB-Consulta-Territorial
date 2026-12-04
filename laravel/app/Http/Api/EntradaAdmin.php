<?php

namespace App\Http\Api;

use App\Models\Observacion;
use DateTimeImmutable;
use Illuminate\Http\Request;
use stdClass;

/**
 * Cuerpos JSON de las operaciones administrativas, con las mismas reglas que los esquemas
 * Pydantic previos (backend/app/schemas/admin.py): estrictos (campo desconocido → 422),
 * textos recortados de 1..n caracteres sin NUL, enteros estrictos y fechas ISO no futuras.
 * Los máximos son los que la ficha PDF ya prueba sin pérdida (docs/FICHAS-PDF.md).
 */
final class EntradaAdmin
{
    public const MAX_BYTES = 1048576;

    public const MAX_TEXTO_LARGO = 10000;

    public const BIGINT_MAX = PHP_INT_MAX;

    /** Lee el cuerpo: >1 MiB → 413, JSON inválido → 400, no objeto → 422. Se llama ya autenticado. */
    public static function cuerpo(Request $request): array
    {
        $largo = $request->headers->get('Content-Length');
        $contenido = $request->getContent();
        if (($largo !== null && (int) $largo > self::MAX_BYTES) || strlen($contenido) > self::MAX_BYTES) {
            throw new ErrorApi(413, 'PAYLOAD_TOO_LARGE', 'El cuerpo de la solicitud excede el tamaño permitido.');
        }
        try {
            $datos = json_decode($contenido, false, 64, JSON_BIGINT_AS_STRING | JSON_THROW_ON_ERROR);
        } catch (\JsonException) {
            throw new ErrorApi(400, 'BAD_REQUEST', 'El cuerpo de la solicitud no es JSON válido.');
        }
        if (! $datos instanceof stdClass) {
            throw self::invalido([self::error('body', 'El cuerpo debe ser un objeto JSON.')]);
        }

        return get_object_vars($datos);
    }

    /**
     * Valida $datos contra $esquema [campo => [tipo, obligatorio, anulable]]; devuelve solo los
     * campos enviados, normalizados. Tipos: texto:N, cvegeo, nota, coord, entero, periodo, estado, fecha.
     */
    public static function validar(array $datos, array $esquema): array
    {
        $errores = [];
        foreach (array_diff(array_keys($datos), array_keys($esquema)) as $extra) {
            $errores[] = self::error((string) $extra, 'Campo no permitido.', 'extra_forbidden');
        }
        $salida = [];
        foreach ($esquema as $campo => [$tipo, $obligatorio, $anulable]) {
            if (! array_key_exists($campo, $datos)) {
                if ($obligatorio) {
                    $errores[] = self::error($campo, 'Campo obligatorio.', 'missing');
                }

                continue;
            }
            $v = $datos[$campo];
            if ($v === null) {
                $anulable ? $salida[$campo] = null : $errores[] = self::error($campo, "{$campo} no puede ser null.");

                continue;
            }
            $r = self::tipo($tipo, $v);
            is_array($r) ? $errores[] = self::error($campo, $r[0]) : $salida[$campo] = $r;
        }
        if ($errores) {
            throw self::invalido($errores);
        }

        return $salida;
    }

    /** Devuelve el valor normalizado o [mensaje] si no es válido. */
    private static function tipo(string $tipo, mixed $v): mixed
    {
        if (str_starts_with($tipo, 'texto:')) {
            $n = (int) substr($tipo, 6);
            if (! is_string($v)) {
                return ['Debe ser texto.'];
            }
            $v = preg_replace('/^\s+|\s+$/u', '', $v);
            if ($v === '') {
                return ['No puede estar vacío.'];
            }
            if (str_contains($v, "\0")) {
                return ['El texto no puede contener el carácter NUL.'];
            }

            return mb_strlen($v) > $n ? ["Máximo {$n} caracteres."] : $v;
        }

        if ($tipo === 'clave') {
            // Altas de indicador/fuente: la clave viaja en la ruta de PATCH/DELETE; "/", "%", "?", "#"
            // o espacios la volverían inoperable (Apache rechaza %2F). Las claves existentes no se tocan.
            $t = self::tipo('texto:50', $v);

            return is_array($t) || preg_match('/^[A-Za-z0-9_.-]+$/D', $t) ? $t : ['Solo letras ASCII, dígitos, «_», «.» o «-» (sin «/» ni espacios).'];
        }
        if ($tipo === 'enlace') {
            $t = self::tipo('texto:2000', $v);
            if (is_array($t)) {
                return $t;
            }
            $u = parse_url($t);
            $esquema = strtolower((string) ($u['scheme'] ?? ''));

            return $u !== false && in_array($esquema, ['http', 'https'], true) && ($u['host'] ?? '') !== '' && ! preg_match('/\s/u', $t)
                ? $t : ['Debe ser una URL absoluta http:// o https://.'];
        }

        return match ($tipo) {
            'cvegeo' => is_string($v) && preg_match('/^[0-9]{9}$/D', $v) ? $v : ['Debe tener exactamente nueve dígitos.'],
            'nota' => match (true) {
                ! is_string($v) => ['Debe ser texto.'],
                str_contains($v, "\0") => ['El texto no puede contener el carácter NUL.'],
                mb_strlen($v) > self::MAX_TEXTO_LARGO => ['Máximo '.self::MAX_TEXTO_LARGO.' caracteres.'],
                default => trim($v) === '' ? null : $v,
            },
            'coord' => (is_int($v) || is_float($v)) && is_finite((float) $v) ? (float) $v : ['Debe ser un número finito.'],
            'entero' => is_int($v) ? $v : ['Debe ser un entero representable (máximo '.self::BIGINT_MAX.').'],
            'periodo' => is_int($v) && $v >= 1900 && $v <= 2100 ? $v : ['Debe ser un entero entre 1900 y 2100.'],
            'estado' => is_string($v) && in_array($v, Observacion::ESTADOS, true) ? $v : ['Estado no válido: '.implode(', ', Observacion::ESTADOS).'.'],
            'fecha' => self::fecha($v),
        };
    }

    private static function fecha(mixed $v): string|array
    {
        $f = is_string($v) && preg_match('/^\d{4}-\d{2}-\d{2}$/D', $v) ? DateTimeImmutable::createFromFormat('!Y-m-d', $v) : false;
        if (! $f || $f->format('Y-m-d') !== $v) {
            return ['fecha_consulta debe ser una fecha ISO AAAA-MM-DD.'];
        }

        return $v > now()->toDateString() ? ['fecha_consulta no puede ser futura: es la fecha real de consulta.'] : $v;
    }

    /** Coordenadas como par y en rango; $enviados limita la regla de par al PATCH. */
    public static function coordenadas(array $d, bool $cambio = false): void
    {
        $lat = array_key_exists('latitud', $d);
        $lon = array_key_exists('longitud', $d);
        if ($cambio && $lat !== $lon) {
            throw self::invalido([self::error('latitud', 'Las coordenadas se modifican siempre como par (latitud y longitud juntas).')]);
        }
        $la = $d['latitud'] ?? null;
        $lo = $d['longitud'] ?? null;
        if (($la === null) !== ($lo === null)) {
            throw self::invalido([self::error('latitud', 'Las coordenadas deben enviarse como par (ambas con valor o ambas null).')]);
        }
        if ($la !== null && ($la < -90 || $la > 90 || $lo < -180 || $lo > 180)) {
            throw self::invalido([self::error('latitud', 'Coordenadas fuera de rango (latitud -90..90, longitud -180..180).')]);
        }
    }

    /** DISPONIBLE ⇒ valor ≥ 0; otro estado ⇒ valor null y nota (misma regla que la base). */
    public static function reglaEstadoValor(string $estado, ?int $valor, ?string $nota): void
    {
        [$campo, $msg] = match (true) {
            $estado === Observacion::DISPONIBLE && ($valor === null || $valor < 0) => ['valor', 'El estado DISPONIBLE exige un valor entero mayor o igual a 0.'],
            $estado !== Observacion::DISPONIBLE && $valor !== null => ['valor', "El estado {$estado} exige valor null (cero no es faltante, pero tampoco se rellena)."],
            $estado !== Observacion::DISPONIBLE && ($nota === null || trim($nota) === '') => ['nota', "El estado {$estado} exige una nota con el fundamento de la fuente."],
            default => [null, null],
        };
        if ($msg !== null) {
            throw self::invalido([self::error($campo, $msg)]);
        }
    }

    public static function error(string $campo, string $msg, string $tipo = 'value_error'): array
    {
        return ['loc' => $campo === 'body' ? ['body'] : ['body', $campo], 'msg' => $msg, 'type' => $tipo];
    }

    public static function invalido(array $detalles): ErrorApi
    {
        return new ErrorApi(422, 'VALIDATION_ERROR', 'La solicitud no cumple con el esquema establecido.', $detalles);
    }
}
