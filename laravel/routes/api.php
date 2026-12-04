<?php

use App\Http\Controllers\Api\ConsultaController;
use App\Http\Controllers\Api\FichasController;
use Illuminate\Support\Facades\Route;

// Lectura (contrato /api/v1). Grupo `api`: sin sesión ni CSRF; Bearer Firebase y rol de servidor.
Route::middleware(['firebase', 'rol:consulta,administrador'])->group(function () {
    Route::get('/localidades', [ConsultaController::class, 'localidades']);
    Route::get('/localidades/{cvegeo}', [ConsultaController::class, 'detalle']);
    Route::get('/fuentes', [ConsultaController::class, 'fuentes']);
    Route::get('/indicadores', [ConsultaController::class, 'indicadores']);
    Route::get('/comparaciones', [ConsultaController::class, 'comparacion']);
    Route::get('/fichas/localidades/{cvegeo}/pdf', [FichasController::class, 'localidad']);
    Route::get('/fichas/comparacion/pdf', [FichasController::class, 'comparacion']);
});
