<?php

namespace App\Datos;

use App\Models\Fuente;
use App\Models\Indicador;
use App\Models\Localidad;
use App\Models\Observacion;
use DateTimeInterface;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Support\Facades\DB;

/**
 * Escribe un dataset T02 ya validado en UNA transacción (todo o nada).
 * Idempotente: repetirla no duplica ni cambia nada. Si una fila existente difiere de la
 * fuente, lanza CargaConflicto y revierte todo, salvo $sobrescribir = true (autorización explícita).
 */
final class CargadorDatasetT02
{
    /** @var array{insertados: array<string,int>, sin_cambio: array<string,int>, actualizados: array<string,int>} */
    private array $resultado;

    public function cargar(array $dataset, bool $sobrescribir = false): array
    {
        $this->resultado = ['insertados' => [], 'sin_cambio' => [], 'actualizados' => []];

        DB::transaction(function () use ($dataset, $sobrescribir) {
            $fuentes = [];
            foreach (DatasetT02::fuentes() as $codigo => $v) {
                $fuentes[$codigo] = $this->sincronizar('fuentes', Fuente::firstWhere('codigo', $codigo), $v,
                    fn () => Fuente::create(['codigo' => $codigo] + $v), $sobrescribir, "fuente {$codigo}");
            }
            $indicadores = [];
            foreach (DatasetT02::INDICADORES as $clave => $v) {
                $indicadores[$clave] = $this->sincronizar('indicadores', Indicador::firstWhere('clave', $clave), $v,
                    fn () => Indicador::create(['clave' => $clave] + $v), $sobrescribir, "indicador {$clave}");
            }
            $localidades = [];
            foreach ($dataset['localidades'] as $l) {
                $clave = $l['clave'];
                $v = ['nombre' => $l['nombre'], 'municipio' => DatasetT02::MUNICIPIO_NOMBRE, 'latitud' => $l['latitud'], 'longitud' => $l['longitud']];
                $localidades[$clave] = $this->sincronizar('localidades', Localidad::firstWhere('clave_oficial', $clave), $v,
                    fn () => Localidad::create(['clave_oficial' => $clave] + $v), $sobrescribir, "localidad {$clave}");
            }
            foreach ($dataset['observaciones'] as $o) {
                $ids = ['localidad_id' => $localidades[$o['clave']]->id, 'indicador_id' => $indicadores[$o['indicador']]->id, 'periodo' => $o['periodo']];
                $v = ['valor' => $o['valor'], 'estado' => 'DISPONIBLE', 'nota' => null, 'fuente_id' => $fuentes[$o['fuente']]->id];
                $this->sincronizar('observaciones', Observacion::where($ids)->first(), $v,
                    fn () => Observacion::create($ids + $v), $sobrescribir, "observación {$o['clave']}/{$o['indicador']}/{$o['periodo']}");
            }
        });

        return $this->resultado;
    }

    private function sincronizar(string $tabla, ?Model $existente, array $valores, callable $crear, bool $sobrescribir, string $etiqueta): Model
    {
        if ($existente === null) {
            $this->contar('insertados', $tabla);

            return $crear();
        }
        $difiere = array_keys(array_filter($valores, fn ($v, $c) => self::norma($existente->getAttribute($c)) !== self::norma($v), ARRAY_FILTER_USE_BOTH));
        if ($difiere === []) {
            $this->contar('sin_cambio', $tabla);
        } elseif ($sobrescribir) {
            $existente->fill(array_intersect_key($valores, array_flip($difiere)))->save();
            $this->contar('actualizados', $tabla);
        } else {
            throw new CargaConflicto("{$etiqueta} ya existe con datos distintos (".implode(', ', $difiere).'); use --sobrescribir para reemplazarlos');
        }

        return $existente;
    }

    private static function norma(mixed $v): ?string
    {
        return match (true) {
            $v === null => null,
            $v instanceof DateTimeInterface => $v->format('Y-m-d'),
            default => (string) $v,
        };
    }

    private function contar(string $accion, string $tabla): void
    {
        $this->resultado[$accion][$tabla] = ($this->resultado[$accion][$tabla] ?? 0) + 1;
    }
}
