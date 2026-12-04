<?php

namespace App\Http\Controllers\Api;

use App\Http\Api\ErrorApi;
use App\Http\Api\Presentador as P;
use App\Http\Controllers\Controller;
use App\Models\Fuente;
use App\Models\Indicador;
use App\Models\Localidad;
use App\Models\Observacion;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Validator;
use Illuminate\Support\Str;

/**
 * Lectura de catálogo, fuentes, indicadores, detalle y comparación (contrato /api/v1).
 * Equivale a backend/app/api/v1/localidades.py y fuentes.py. Sin porcentajes, diferencias
 * ni ganador; los faltantes no se materializan (ausente en detalle, null en comparación).
 */
final class ConsultaController extends Controller
{
    private const CVEGEO = ['required', 'string', 'regex:/^[0-9]{9}$/'];

    private const PERIODO = ['required', 'integer', 'between:1900,2100'];

    public function localidades(Request $request): JsonResponse
    {
        $p = $this->validar($request->query(), ['q' => ['sometimes', 'string', 'min:1', 'max:100', 'not_regex:/\x00/']]);
        $plano = fn (string $s) => mb_strtolower(Str::ascii($s));
        $filas = Localidad::query()->get();
        if (isset($p['q'])) {
            $aguja = $plano(trim($p['q']));
            $filas = $filas->filter(fn ($l) => str_contains($plano($l->nombre), $aguja) || str_contains($l->clave_oficial, $aguja));
        }
        $orden = $filas->sortBy([fn ($a, $b) => [$plano($a->nombre), $a->clave_oficial] <=> [$plano($b->nombre), $b->clave_oficial]]);

        return response()->json(['localidades' => $orden->values()->map(P::localidad(...))->all()]);
    }

    public function fuentes(): JsonResponse
    {
        return response()->json(['fuentes' => Fuente::query()->orderBy('codigo')->get()->map(P::fuente(...))->all()]);
    }

    public function indicadores(): JsonResponse
    {
        return response()->json(['indicadores' => Indicador::query()->orderBy('clave')->get()->map(P::indicador(...))->all()]);
    }

    public function detalle(Request $request, string $cvegeo): JsonResponse
    {
        return response()->json($this->datosDetalle($request, $cvegeo));
    }

    public function comparacion(Request $request): JsonResponse
    {
        return response()->json($this->datosComparacion($request));
    }

    /** Datos del detalle (también los usa la ficha PDF): mismas validaciones y errores que la lectura. */
    public function datosDetalle(Request $request, string $cvegeo): array
    {
        $p = $this->validar(['cvegeo' => $cvegeo] + $request->query(), ['cvegeo' => self::CVEGEO, 'periodo' => self::PERIODO]);
        $periodo = (int) $p['periodo'];
        $loc = $this->localidad($cvegeo);
        $this->periodoExiste($periodo);
        $obs = $this->observaciones($loc, $periodo);

        return [
            'periodo' => $periodo,
            'localidad' => P::localidad($loc),
            'observaciones' => $obs->map(P::observacion(...))->values()->all(),
            'fuentes' => $this->fuentesCitadas($obs),
        ];
    }

    /** Datos de la comparación (también los usa la ficha PDF comparativa). */
    public function datosComparacion(Request $request): array
    {
        $p = $this->validar($request->query(), ['localidad_a' => self::CVEGEO, 'localidad_b' => self::CVEGEO, 'periodo' => self::PERIODO]);
        if ($p['localidad_a'] === $p['localidad_b']) {
            throw new ErrorApi(400, 'INVALID_COMPARISON', 'Las localidades A y B deben ser distintas.');
        }
        $periodo = (int) $p['periodo'];
        $a = $this->localidad($p['localidad_a']);
        $b = $this->localidad($p['localidad_b']);
        $this->periodoExiste($periodo);
        $obsA = $this->observaciones($a, $periodo)->keyBy('indicador_id');
        $obsB = $this->observaciones($b, $periodo)->keyBy('indicador_id');

        $indicadores = Indicador::query()->orderBy('clave')->get()->map(fn (Indicador $i) => [
            'indicador' => P::indicador($i),
            'a' => isset($obsA[$i->id]) ? P::observacion($obsA[$i->id]) : null,
            'b' => isset($obsB[$i->id]) ? P::observacion($obsB[$i->id]) : null,
        ])->all();

        return [
            'periodo' => $periodo,
            'localidad_a' => P::localidad($a),
            'localidad_b' => P::localidad($b),
            'indicadores' => $indicadores,
            'fuentes' => $this->fuentesCitadas($obsA->values()->concat($obsB->values())),
        ];
    }

    private function validar(array $datos, array $reglas): array
    {
        $v = Validator::make($datos, $reglas);
        if ($v->fails()) {
            $detalles = collect($v->errors()->messages())->map(fn ($m, $campo) => ['loc' => [$campo], 'msg' => $m[0]])->values()->all();
            throw new ErrorApi(422, 'VALIDATION_ERROR', 'La solicitud no cumple con el esquema establecido.', $detalles);
        }

        return $v->validated();
    }

    private function localidad(string $cvegeo): Localidad
    {
        return Localidad::query()->where('clave_oficial', $cvegeo)->first()
            ?? throw new ErrorApi(404, 'NOT_FOUND', 'La localidad no existe.');
    }

    private function periodoExiste(int $periodo): void
    {
        if (! Observacion::query()->where('periodo', $periodo)->exists()) {
            throw new ErrorApi(404, 'PERIODO_NOT_FOUND', 'No hay observaciones para el periodo solicitado.');
        }
    }

    private function observaciones(Localidad $l, int $periodo)
    {
        return Observacion::query()->with(['indicador', 'fuente'])
            ->where('localidad_id', $l->id)->where('periodo', $periodo)->get()
            ->sortBy(fn ($o) => $o->indicador->clave)->values();
    }

    private function fuentesCitadas($obs): array
    {
        return $obs->map(fn ($o) => $o->fuente)->unique('codigo')->sortBy('codigo')->values()->map(P::fuente(...))->all();
    }
}
