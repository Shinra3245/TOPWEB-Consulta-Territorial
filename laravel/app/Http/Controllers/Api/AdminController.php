<?php

namespace App\Http\Controllers\Api;

use App\Http\Api\EntradaAdmin as E;
use App\Http\Api\ErrorApi;
use App\Http\Api\Presentador as P;
use App\Http\Controllers\Controller;
use App\Models\Fuente;
use App\Models\Indicador;
use App\Models\Localidad;
use App\Models\Observacion;
use Closure;
use Illuminate\Database\QueryException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Http\Response;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Log;

/**
 * Altas, modificaciones y bajas administrativas (contrato /api/v1/admin, rol `administrador`
 * verificado en servidor por el middleware antes de leer el cuerpo). Equivale a
 * backend/app/api/v1/admin.py sin la importación CSV. Cada operación corre en una transacción;
 * las filas se bloquean (FOR UPDATE) antes de modificar o borrar, y UNIQUE/FK/CHECK de
 * PostgreSQL siguen siendo la última barrera también bajo concurrencia (→ 409 o 422).
 */
final class AdminController extends Controller
{
    private const LOCALIDAD = [
        'clave_oficial' => ['cvegeo', true, false],
        'nombre' => ['texto:200', true, false],
        'municipio' => ['texto:100', true, false],
        'latitud' => ['coord', false, true],
        'longitud' => ['coord', false, true],
    ];

    private const INDICADOR = [
        'clave' => ['texto:50', true, false],
        'descripcion' => ['texto:'.E::MAX_TEXTO_LARGO, true, false],
        'unidad' => ['texto:100', true, false],
        'universo' => ['texto:'.E::MAX_TEXTO_LARGO, true, false],
    ];

    private const FUENTE = [
        'codigo' => ['texto:50', true, false],
        'institucion' => ['texto:200', true, false],
        'titulo' => ['texto:255', true, false],
        'enlace' => ['texto:2000', false, true],
        'edicion' => ['texto:100', false, true],
        'fecha_consulta' => ['fecha', true, false],
    ];

    private const OBSERVACION = [
        'localidad' => ['cvegeo', true, false],
        'indicador' => ['texto:50', true, false],
        'unidad' => ['texto:100', false, true],
        'periodo' => ['periodo', true, false],
        'valor' => ['entero', false, true],
        'estado' => ['estado', true, false],
        'fuente' => ['texto:100', true, false],
        'nota' => ['nota', false, true],
    ];

    // ── Localidades ──────────────────────────────────────────────────────
    public function crearLocalidad(Request $r): JsonResponse
    {
        $d = E::validar(E::cuerpo($r), self::LOCALIDAD);
        E::coordenadas($d);
        $msg = 'Ya existe una localidad con esa clave oficial.';

        return $this->tx(function () use ($d, $msg) {
            if (Localidad::query()->where('clave_oficial', $d['clave_oficial'])->exists()) {
                throw new ErrorApi(409, 'CONFLICT', $msg);
            }

            return response()->json(P::localidad(Localidad::query()->create($d)->refresh()), 201);
        }, $msg);
    }

    public function modificarLocalidad(Request $r, string $cvegeo): JsonResponse
    {
        $this->ruta('cvegeo', $cvegeo, 'cvegeo');
        $d = $this->cambio($r, array_diff_key(self::LOCALIDAD, ['clave_oficial' => 0]));
        E::coordenadas($d, true);

        return $this->tx(function () use ($cvegeo, $d) {
            $l = $this->bloquear(Localidad::query()->where('clave_oficial', $cvegeo), 'La localidad no existe.');
            $l->fill($d)->save();

            return response()->json(P::localidad($l->refresh()));
        });
    }

    public function eliminarLocalidad(string $cvegeo): Response
    {
        $this->ruta('cvegeo', $cvegeo, 'cvegeo');

        return $this->borrar(Localidad::query()->where('clave_oficial', $cvegeo), 'localidad_id', 'La localidad no existe.', 'La localidad tiene observaciones y no puede eliminarse.');
    }

    // ── Indicadores ──────────────────────────────────────────────────────
    public function crearIndicador(Request $r): JsonResponse
    {
        $d = E::validar(E::cuerpo($r), self::INDICADOR);
        $msg = 'Ya existe un indicador con esa clave.';

        return $this->tx(function () use ($d, $msg) {
            if (Indicador::query()->where('clave', $d['clave'])->exists()) {
                throw new ErrorApi(409, 'CONFLICT', $msg);
            }

            return response()->json(P::indicador(Indicador::query()->create($d)), 201);
        }, $msg);
    }

    public function modificarIndicador(Request $r, string $clave): JsonResponse
    {
        $this->ruta('clave', $clave, 'texto:50');
        $d = $this->cambio($r, array_diff_key(self::INDICADOR, ['clave' => 0]));

        return $this->tx(function () use ($clave, $d) {
            $i = $this->bloquear(Indicador::query()->where('clave', $clave), 'El indicador no existe.');
            $i->fill($d)->save();

            return response()->json(P::indicador($i));
        });
    }

    public function eliminarIndicador(string $clave): Response
    {
        $this->ruta('clave', $clave, 'texto:50');

        return $this->borrar(Indicador::query()->where('clave', $clave), 'indicador_id', 'El indicador no existe.', 'El indicador tiene observaciones y no puede eliminarse.');
    }

    // ── Fuentes ──────────────────────────────────────────────────────────
    public function crearFuente(Request $r): JsonResponse
    {
        $d = E::validar(E::cuerpo($r), self::FUENTE);
        $msg = 'Ya existe una fuente con ese código.';

        return $this->tx(function () use ($d, $msg) {
            if (Fuente::query()->where('codigo', $d['codigo'])->exists()) {
                throw new ErrorApi(409, 'CONFLICT', $msg);
            }

            return response()->json(P::fuente(Fuente::query()->create($d)->refresh()), 201);
        }, $msg);
    }

    public function modificarFuente(Request $r, string $codigo): JsonResponse
    {
        $this->ruta('codigo', $codigo, 'texto:50');
        $d = $this->cambio($r, array_diff_key(self::FUENTE, ['codigo' => 0]));

        return $this->tx(function () use ($codigo, $d) {
            $f = $this->bloquear(Fuente::query()->where('codigo', $codigo), 'La fuente no existe.');
            $f->fill($d)->save();

            return response()->json(P::fuente($f->refresh()));
        });
    }

    public function eliminarFuente(string $codigo): Response
    {
        $this->ruta('codigo', $codigo, 'texto:50');

        return $this->borrar(Fuente::query()->where('codigo', $codigo), 'fuente_id', 'La fuente no existe.', 'La fuente tiene observaciones y no puede eliminarse.');
    }

    // ── Observaciones ────────────────────────────────────────────────────
    public function crearObservacion(Request $r): JsonResponse
    {
        $d = E::validar(E::cuerpo($r), self::OBSERVACION);
        $d += ['valor' => null, 'nota' => null];
        E::reglaEstadoValor($d['estado'], $d['valor'], $d['nota']);
        $msg = 'Ya existe una observación para esa localidad, indicador y periodo.';

        return $this->tx(function () use ($d, $msg) {
            $l = Localidad::query()->where('clave_oficial', $d['localidad'])->first() ?? throw $this->referencia('localidad', 'La localidad no existe en el catálogo.');
            $i = Indicador::query()->where('clave', $d['indicador'])->first() ?? throw $this->referencia('indicador', 'El indicador no existe en el catálogo.');
            if (isset($d['unidad']) && $d['unidad'] !== $i->unidad) {
                throw $this->referencia('unidad', 'La unidad no coincide con la del indicador.');
            }
            $f = Fuente::query()->where('codigo', $d['fuente'])->first() ?? throw $this->referencia('fuente', 'La fuente no existe.');
            if (Observacion::query()->where(['localidad_id' => $l->id, 'indicador_id' => $i->id, 'periodo' => $d['periodo']])->exists()) {
                throw new ErrorApi(409, 'CONFLICT', $msg);
            }
            $o = Observacion::query()->create([
                'localidad_id' => $l->id, 'indicador_id' => $i->id, 'fuente_id' => $f->id,
                'periodo' => $d['periodo'], 'valor' => $d['valor'], 'estado' => $d['estado'], 'nota' => $d['nota'],
            ]);

            return response()->json($this->observacion($o->setRelations(['indicador' => $i, 'fuente' => $f]), $l), 201);
        }, $msg);
    }

    public function modificarObservacion(Request $r, string $cvegeo, string $indicador, string $periodo): JsonResponse
    {
        [$l, $per] = $this->rutaObservacion($cvegeo, $indicador, $periodo);
        $d = $this->cambio($r, ['valor' => ['entero', false, true], 'estado' => ['estado', false, false], 'fuente' => ['texto:100', false, false], 'nota' => ['nota', false, true]]);
        if (array_key_exists('estado', $d) && ! array_key_exists('valor', $d)) {
            throw E::invalido([E::error('estado', 'Al modificar `estado` debe enviarse también `valor` (null si no es DISPONIBLE).')]);
        }

        return $this->tx(function () use ($cvegeo, $indicador, $per, $d) {
            $o = $this->obs($cvegeo, $indicador, $per, true);
            if (array_key_exists('fuente', $d)) {
                $f = Fuente::query()->where('codigo', $d['fuente'])->first() ?? throw $this->referencia('fuente', 'La fuente no existe.');
                $o->fuente_id = $f->id;
                $o->setRelation('fuente', $f);
            }
            $estado = $d['estado'] ?? $o->estado;
            $valor = array_key_exists('valor', $d) ? $d['valor'] : $o->valor;
            $nota = array_key_exists('nota', $d) ? $d['nota'] : $o->nota;
            $nota = $nota !== null && trim($nota) !== '' ? $nota : null;
            E::reglaEstadoValor($estado, $valor, $nota);
            $o->fill(['estado' => $estado, 'valor' => $valor, 'nota' => $nota])->save();

            return response()->json($this->observacion($o, $o->localidad));
        });
    }

    public function eliminarObservacion(string $cvegeo, string $indicador, string $periodo): Response
    {
        [, $per] = $this->rutaObservacion($cvegeo, $indicador, $periodo);

        return $this->tx(function () use ($cvegeo, $indicador, $per) {
            $this->obs($cvegeo, $indicador, $per, true)->delete();

            return response()->noContent();
        });
    }

    // ── Apoyo ────────────────────────────────────────────────────────────
    /** PATCH: todos los campos opcionales; al menos uno. */
    private function cambio(Request $r, array $esquema): array
    {
        $d = E::validar(E::cuerpo($r), array_map(fn ($s) => [$s[0], false, $s[2]], $esquema));
        if ($d === []) {
            throw E::invalido([E::error('body', 'Se requiere al menos un campo a modificar.')]);
        }

        return $d;
    }

    private function ruta(string $campo, string $valor, string $tipo): void
    {
        try {
            E::validar([$campo => $valor], [$campo => [$tipo, true, false]]);
        } catch (ErrorApi $e) {
            throw E::invalido(array_map(fn ($x) => ['loc' => ['path', $campo]] + $x, $e->detalles));
        }
    }

    private function rutaObservacion(string $cvegeo, string $indicador, string $periodo): array
    {
        $this->ruta('cvegeo', $cvegeo, 'cvegeo');
        $this->ruta('indicador', $indicador, 'texto:50');
        if (! preg_match('/^[0-9]{4}$/D', $periodo) || (int) $periodo < 1900 || (int) $periodo > 2100) {
            throw E::invalido([['loc' => ['path', 'periodo'], 'msg' => 'Debe ser un entero entre 1900 y 2100.', 'type' => 'value_error']]);
        }

        return [$cvegeo, (int) $periodo];
    }

    private function referencia(string $campo, string $msg): ErrorApi
    {
        return E::invalido([E::error($campo, $msg)]);
    }

    private function bloquear($consulta, string $noExiste)
    {
        return $consulta->lockForUpdate()->first() ?? throw new ErrorApi(404, 'NOT_FOUND', $noExiste);
    }

    private function borrar($consulta, string $columna, string $noExiste, string $referenciado): Response
    {
        return $this->tx(function () use ($consulta, $columna, $noExiste, $referenciado) {
            $m = $this->bloquear($consulta, $noExiste);
            if (Observacion::query()->where($columna, $m->id)->exists()) {
                throw new ErrorApi(409, 'CONFLICT', $referenciado);
            }
            $m->delete();

            return response()->noContent();
        }, $referenciado);
    }

    private function obs(string $cvegeo, string $indicador, int $periodo, bool $bloquear): Observacion
    {
        $q = Observacion::query()->with(['indicador', 'fuente', 'localidad'])
            ->whereHas('localidad', fn ($q) => $q->where('clave_oficial', $cvegeo))
            ->whereHas('indicador', fn ($q) => $q->where('clave', $indicador))
            ->where('periodo', $periodo);

        return ($bloquear ? $q->lockForUpdate() : $q)->first() ?? throw new ErrorApi(404, 'NOT_FOUND', 'La observación no existe.');
    }

    private function observacion(Observacion $o, Localidad $l): array
    {
        return P::observacion($o) + ['localidad' => (string) $l->clave_oficial];
    }

    /**
     * Transacción con traducción de errores de PostgreSQL sin exponer SQL ni parámetros:
     * 23505/23503 (UNIQUE/FK, también por carreras) → 409; otras violaciones 23xxx y datos 22xxx → 422;
     * el resto (conexión, bloqueo) → 503.
     */
    private function tx(Closure $accion, string $conflicto = 'Conflicto con datos existentes.')
    {
        try {
            return DB::transaction($accion);
        } catch (QueryException $e) {
            $estado = (string) ($e->errorInfo[0] ?? $e->getCode());
            Log::warning('admin_bd', ['sqlstate' => $estado]);
            throw match (true) {
                in_array($estado, ['23505', '23503'], true) => new ErrorApi(409, 'CONFLICT', $conflicto),
                str_starts_with($estado, '23') => E::invalido([E::error('body', 'Los datos violan una restricción de la base.')]),
                str_starts_with($estado, '22') => E::invalido([E::error('body', 'Un valor no es representable en la base.')]),
                default => new ErrorApi(503, 'DEPENDENCY_UNAVAILABLE', 'La base de datos no está disponible.'),
            };
        }
    }
}
