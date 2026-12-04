<?php

use App\Http\Controllers\Api\ConsultaController;
use Illuminate\Support\Facades\Route;

// Lectura (contrato /api/v1). Grupo `api`: sin sesión ni CSRF; Bearer Firebase y rol de servidor.
Route::middleware(['firebase', 'rol:consulta,administrador'])->group(function () {
    Route::get('/localidades', [ConsultaController::class, 'localidades']);
    Route::get('/localidades/{cvegeo}', [ConsultaController::class, 'detalle']);
    Route::get('/fuentes', [ConsultaController::class, 'fuentes']);
    Route::get('/indicadores', [ConsultaController::class, 'indicadores']);
    Route::get('/comparaciones', [ConsultaController::class, 'comparacion']);
});
