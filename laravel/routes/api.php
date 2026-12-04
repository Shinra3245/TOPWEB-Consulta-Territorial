<?php

use App\Http\Controllers\Api\AdminController;
use App\Http\Controllers\Api\ConsultaController;
use App\Http\Controllers\Api\FichasController;
use App\Http\Controllers\PerfilController;
use App\Http\Controllers\RegistroController;
use Illuminate\Support\Facades\Route;

// Alta explícita e idempotente (rol fijo `consulta`): token válido con email_verified === true; no exige fila previa.
Route::middleware('firebase:registro')->post('/registro', [RegistroController::class, 'registrar'])->name('api.v1.registro');

// Lectura y perfil (contrato /api/v1). Grupo `api`: sin sesión ni CSRF; Bearer Firebase y rol de servidor.
Route::middleware(['firebase', 'rol:consulta,administrador'])->group(function () {
    Route::get('/perfil', [PerfilController::class, 'mostrar'])->name('api.v1.perfil');
    Route::get('/localidades', [ConsultaController::class, 'localidades']);
    Route::get('/localidades/{cvegeo}', [ConsultaController::class, 'detalle']);
    Route::get('/fuentes', [ConsultaController::class, 'fuentes']);
    Route::get('/indicadores', [ConsultaController::class, 'indicadores']);
    Route::get('/comparaciones', [ConsultaController::class, 'comparacion']);
    Route::get('/fichas/localidades/{cvegeo}/pdf', [FichasController::class, 'localidad']);
    Route::get('/fichas/comparacion/pdf', [FichasController::class, 'comparacion']);
});

// Administración (contrato /api/v1/admin): solo rol `administrador`, verificado antes de leer el cuerpo.
Route::middleware(['firebase', 'rol:administrador'])->prefix('admin')->group(function () {
    Route::post('/localidades', [AdminController::class, 'crearLocalidad']);
    Route::patch('/localidades/{cvegeo}', [AdminController::class, 'modificarLocalidad']);
    Route::delete('/localidades/{cvegeo}', [AdminController::class, 'eliminarLocalidad']);
    Route::post('/indicadores', [AdminController::class, 'crearIndicador']);
    Route::patch('/indicadores/{clave}', [AdminController::class, 'modificarIndicador']);
    Route::delete('/indicadores/{clave}', [AdminController::class, 'eliminarIndicador']);
    Route::post('/fuentes', [AdminController::class, 'crearFuente']);
    Route::patch('/fuentes/{codigo}', [AdminController::class, 'modificarFuente']);
    Route::delete('/fuentes/{codigo}', [AdminController::class, 'eliminarFuente']);
    Route::post('/observaciones', [AdminController::class, 'crearObservacion']);
    Route::patch('/observaciones/{cvegeo}/{indicador}/{periodo}', [AdminController::class, 'modificarObservacion']);
    Route::delete('/observaciones/{cvegeo}/{indicador}/{periodo}', [AdminController::class, 'eliminarObservacion']);
    Route::post('/importaciones/observaciones', [AdminController::class, 'importarObservaciones']);
});
