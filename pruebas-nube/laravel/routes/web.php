<?php
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Route;
use Firebase\JWT\JWT;
use Firebase\JWT\Key;
Route::get('/', fn () => view('welcome'));
Route::post('/verificar', function (Request $request) {
    try {
        $raw = $request->bearerToken();
        if (!$raw) return response()->json(['estado' => 'sin_token'], 401);
        $parts = explode('.', $raw);
        $header = json_decode(base64_decode(strtr($parts[0] ?? '', '-_', '+/')), true);
        if (count($parts) !== 3 || ($header['alg'] ?? '') !== 'RS256' || empty($header['kid'])) throw new Exception();
        $certs = json_decode(file_get_contents('https://www.googleapis.com/robot/v1/metadata/x509/securetoken@system.gserviceaccount.com'), true);
        if (!isset($certs[$header['kid']])) throw new Exception();
        $claims = JWT::decode($raw, new Key($certs[$header['kid']], 'RS256'));
        if (($claims->aud ?? null) !== 'consulta-territorial-topweb' || ($claims->iss ?? null) !== 'https://securetoken.google.com/consulta-territorial-topweb' || empty($claims->sub) || !isset($claims->auth_time) || $claims->auth_time > time()) throw new Exception();
        $rol = DB::transaction(function () use ($claims) {
            DB::statement('CREATE TEMP TABLE ct_prueba_roles (uid text PRIMARY KEY, rol text NOT NULL) ON COMMIT DROP');
            DB::insert('INSERT INTO ct_prueba_roles (uid, rol) VALUES (?, ?)', [env('FIREBASE_TEST_UID'), 'consulta']);
            return DB::selectOne('SELECT rol FROM ct_prueba_roles WHERE uid = ?', [$claims->sub])->rol ?? null;
        });
        return response()->json(['estado' => 'token_valido', 'rol_prueba' => $rol, 'permite_escritura' => $rol === 'administrador']);
    } catch (Throwable $e) {
        return response()->json(['estado' => 'validacion_fallida'], 401);
    }
});
