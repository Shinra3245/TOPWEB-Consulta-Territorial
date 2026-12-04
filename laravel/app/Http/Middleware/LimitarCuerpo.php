<?php

namespace App\Http\Middleware;

use App\Http\Api\EntradaAdmin;
use App\Http\Api\ErrorApi;
use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * Segunda barrera del límite de cuerpo (la primera es `LimitRequestBody` de Apache, que corta
 * antes de PHP también con chunked). Va AL INICIO de la pila global: TrimStrings y
 * ConvertEmptyStringsToNull decodifican el JSON antes de la autenticación, así que el límite
 * debe aplicarse antes que ellos. Lee como máximo MAX_BYTES + 1 bytes de php://input; nunca
 * el cuerpo completo si lo excede. El 413 precede a la autenticación (no revela nada del usuario).
 */
final class LimitarCuerpo
{
    public const RUTA_IMPORTACION = 'api/v1/admin/importaciones/observaciones';

    /** 2 MiB (archivo) + 16 KiB de cabeceras de parte y delimitadores. Igual en Apache y php.ini. */
    public const MAX_IMPORTACION = 2097152 + 16384;

    public function handle(Request $request, Closure $next): Response
    {
        // Por ruta: la importación CSV admite 2 MiB de archivo + 16 KiB de envoltura multipart; el resto, 1 MiB.
        $max = $request->is(self::RUTA_IMPORTACION) ? self::MAX_IMPORTACION : EntradaAdmin::MAX_BYTES;
        if ($request->headers->has('Transfer-Encoding')) {
            return response()->json(ErrorApi::cuerpo('LENGTH_REQUIRED', 'Se requiere Content-Length; no se acepta Transfer-Encoding.'), 411);
        }
        $largo = $request->headers->get('Content-Length');
        if (($largo !== null && (! ctype_digit($largo) || (int) $largo > $max)) || self::excede($max)) {
            return response()->json(ErrorApi::cuerpo('PAYLOAD_TOO_LARGE', 'El cuerpo de la solicitud excede el tamaño permitido.'), 413);
        }

        return $next($request);
    }

    /** Lectura acotada del cuerpo crudo (cubre chunked y Content-Length ausente). */
    private static function excede(int $max): bool
    {
        $f = @fopen('php://input', 'rb');
        if ($f === false) {
            return false;
        }
        $leidos = 0;
        while (! feof($f) && $leidos <= $max) {
            $trozo = fread($f, min(65536, $max + 1 - $leidos));
            if ($trozo === false || $trozo === '') {
                break;
            }
            $leidos += strlen($trozo);
        }
        fclose($f);

        return $leidos > $max;
    }
}
