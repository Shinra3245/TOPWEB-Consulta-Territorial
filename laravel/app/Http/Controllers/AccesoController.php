<?php

namespace App\Http\Controllers;

use Illuminate\Contracts\View\View;

class AccesoController extends Controller
{
    public function mostrar(): View
    {
        $web = [
            'apiKey' => trim((string) config('services.firebase.web.apiKey', '')),
            'authDomain' => trim((string) config('services.firebase.web.authDomain', '')),
            'projectId' => trim((string) config('services.firebase.web.projectId', '')),
            'appId' => trim((string) config('services.firebase.web.appId', '')),
        ];

        $configurado = $web['apiKey'] !== ''
            && $web['authDomain'] !== ''
            && $web['projectId'] !== ''
            && $web['appId'] !== '';

        return view('acceso', [
            'firebaseConfigurado' => $configurado,
            'firebaseWebConfig' => $configurado ? $web : null,
            'perfilUrl' => route('api.v1.perfil'),
            'registroUrl' => route('api.v1.registro'),
            'registroPublico' => (bool) config('services.firebase.registro_publico'),
        ]);
    }
}
