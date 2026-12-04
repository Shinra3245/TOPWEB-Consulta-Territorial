<?php

namespace App\Http\Controllers\Api;

use App\Fichas\GeneradorFichas;
use App\Http\Api\Presentador as P;
use App\Http\Controllers\Controller;
use App\Models\Indicador;
use Illuminate\Http\Request;
use Illuminate\Http\Response;
use Illuminate\Support\Facades\Date;

/**
 * Fichas PDF (contrato /api/v1/fichas). Reutiliza la lectura (mismas validaciones, 401/403/404/422/400)
 * y responde application/pdf con Content-Disposition: attachment. Los errores son JSON.
 */
final class FichasController extends Controller
{
    public function __construct(private readonly ConsultaController $consulta, private readonly GeneradorFichas $fichas) {}

    public function localidad(Request $request, string $cvegeo): Response
    {
        $detalle = $this->consulta->datosDetalle($request, $cvegeo);
        $catalogo = Indicador::query()->orderBy('clave')->get()->map(P::indicador(...))->all();

        return $this->pdf($this->fichas->localidad($detalle, $catalogo, Date::now()), "ficha-{$cvegeo}-{$detalle['periodo']}.pdf");
    }

    public function comparacion(Request $request): Response
    {
        $c = $this->consulta->datosComparacion($request);
        $nombre = "ficha-comparacion-{$c['localidad_a']['clave_oficial']}-{$c['localidad_b']['clave_oficial']}-{$c['periodo']}.pdf";

        return $this->pdf($this->fichas->comparacion($c, Date::now()), $nombre);
    }

    private function pdf(string $contenido, string $nombre): Response
    {
        // $nombre se arma solo con CVEGEO validado (9 dígitos) y periodo entero: no admite comillas ni saltos.
        return response($contenido, 200, [
            'Content-Type' => 'application/pdf',
            'Content-Disposition' => "attachment; filename=\"{$nombre}\"",
            'Cache-Control' => 'no-store',
            'X-Content-Type-Options' => 'nosniff',
        ]);
    }
}
