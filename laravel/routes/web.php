<?php

use App\Http\Controllers\AccesoController;
use App\Http\Controllers\AdminVistaController;
use App\Http\Controllers\ConsultaVistaController;
use App\Http\Controllers\SaludController;
use Illuminate\Support\Facades\Route;

Route::view('/', 'inicio')->name('inicio');
Route::get('/consulta', [ConsultaVistaController::class, 'mostrar'])->name('consulta');
Route::get('/administracion', [AdminVistaController::class, 'mostrar'])->name('administracion');
Route::get('/acceso', [AccesoController::class, 'mostrar'])->name('acceso');

Route::get('/salud', [SaludController::class, 'vida'])->name('salud');
Route::get('/salud/bd', [SaludController::class, 'baseDatos'])->name('salud.bd');
