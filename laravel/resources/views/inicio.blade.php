@extends('layouts.base')

@section('titulo', config('app.name'))

@section('contenido')
    <h1>{{ config('app.name') }}</h1>
    <p>Base técnica Laravel/Blade en construcción. Aún no incluye catálogo, autenticación ni roles.</p>
    <ul>
        <li><a href="{{ route('salud') }}">Estado del servicio</a></li>
        <li><a href="{{ route('salud.bd') }}">Estado de la base de datos</a></li>
    </ul>
@endsection
