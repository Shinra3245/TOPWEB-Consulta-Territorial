@extends('layouts.app')

@section('title', 'Estructura de consulta · Consulta Territorial (Prototipo Blade)')
@section('meta_description', 'Maqueta estructural de la vista de consulta territorial en Blade y CSS basada en ATLAS, sin datos inventados ni controles falsamente funcionales.')

@section('content')
@php
  $inicioUrl = $routes['inicio'] ?? '/';
@endphp
<main id="main-content" class="workspace" tabindex="-1">
  {{-- COLUMNA IZQUIERDA · CONTENEDOR DE MAPA (equivalente a .workspace-map de ATLAS) --}}
  <section class="workspace-map" aria-label="Área reservada para mapa de puntos de Celaya">
    <div class="workspace-map-canvas topo-background">
      <span class="workspace-map-badge">
        <span class="eyebrow-dot" aria-hidden="true"></span>
        CELAYA · 11007 · SIN CAPA CARGADA
      </span>

      <div class="preview-map-pin" aria-hidden="true">
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
          <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/>
          <circle cx="12" cy="10" r="3"/>
        </svg>
      </div>
      <h2>Contenedor de mapa de puntos</h2>
      <p style="max-width: 420px; margin-bottom: 14px;">
        Espacio reservado para integrar Leaflet con coordenadas válidas del catálogo de 20 localidades de Celaya.
        No se renderizan puntos inventados ni polígonos calculados como límites oficiales.
      </p>
      <span class="status-pill status-pill-warn">Pendiente: catálogo en servidor y capa Leaflet</span>
    </div>

    <div class="workspace-map-footer">
      <span>Catálogo no conectado en este prototipo independiente</span>
      <a href="{{ $inicioUrl }}#alcance" style="font-weight: 800; color: #067b8a;">Alcance y reglas de datos ↗</a>
    </div>
  </section>

  {{-- COLUMNA DERECHA · PANEL DE CONSULTA (controles deshabilitados de forma explícita) --}}
  <section class="workspace-panel" aria-labelledby="workspace-panel-title">
    <div>
      <span class="eyebrow" style="margin-bottom: 8px;">MAQUETA ESTRUCTURAL · SIN CONEXIÓN A SERVIDOR</span>
      <h1 id="workspace-panel-title" style="font-size: clamp(24px, 2.2vw, 32px); margin-bottom: 8px;">
        Consulta de localidad y comparación A/B
      </h1>
      <p style="margin-bottom: 0; font-size: 14.5px;">
        Esta vista conserva la disposición en dos columnas de ATLAS para integrarse a rutas y controladores Laravel.
        Todos los controles de consulta están deshabilitados intencionalmente para no simular datos ni resultados.
      </p>
    </div>

    @include('partials.notice', [
      'tone' => 'warning',
      'message' => '<strong>Controles deshabilitados:</strong> la búsqueda, el detalle, la comparación A/B y la descarga PDF requieren sesión verificada en servidor y base de datos PostgreSQL.'
    ])

    <form aria-label="Filtros estructurales de consulta (deshabilitados)" onsubmit="return false;">
      <div style="display: grid; gap: 14px;">
        <div class="panel-field">
          <label for="filtro-localidad">Buscar localidad de Celaya (nombre o clave CVEGEO de 9 dígitos)</label>
          <input
            id="filtro-localidad"
            type="search"
            placeholder="Deshabilitado — requiere catálogo desde servidor"
            disabled
            aria-disabled="true"
          >
        </div>

        <div class="panel-pair">
          <div class="panel-field">
            <label for="selector-a">Localidad A</label>
            <select id="selector-a" disabled aria-disabled="true">
              <option>Sin catálogo cargado</option>
            </select>
          </div>
          <div class="panel-field">
            <label for="selector-b">Localidad B (comparación A ≠ B)</label>
            <select id="selector-b" disabled aria-disabled="true">
              <option>Sin catálogo cargado</option>
            </select>
          </div>
        </div>
      </div>
    </form>

    <div>
      <h2 style="font-size: 17px; margin-bottom: 10px;">Esquema de indicadores (ITER 2020)</h2>
      <div class="table-wrap">
        <table class="indicator-table">
          <thead>
            <tr>
              <th scope="col">Indicador</th>
              <th scope="col">Unidad / Universo</th>
              <th scope="col">Periodo</th>
              <th scope="col">Valor y estado</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>POBTOT</strong></td>
              <td>Personas · Población total</td>
              <td>2020</td>
              <td><span class="status-pill">Sin datos cargados</span></td>
            </tr>
            <tr>
              <td><strong>VIVPAR_HAB</strong></td>
              <td>Viviendas · Viviendas particulares habitadas</td>
              <td>2020</td>
              <td><span class="status-pill">Sin datos cargados</span></td>
            </tr>
            <tr>
              <td><strong>VPH_C_ELEC</strong></td>
              <td>Viviendas · Viviendas particulares habitadas que disponen de energía eléctrica</td>
              <td>2020</td>
              <td><span class="status-pill">Sin datos cargados</span></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="panel-actions">
      <button type="button" class="button button-primary" disabled aria-disabled="true">
        Consultar localidad (pendiente)
      </button>
      <button type="button" class="button button-outline" disabled aria-disabled="true">
        Comparar A/B (pendiente)
      </button>
      <button type="button" class="button button-outline" disabled aria-disabled="true">
        Descargar ficha PDF (pendiente)
      </button>
      <a class="button button-white" href="{{ $inicioUrl }}">
        ← Volver al inicio
      </a>
    </div>
  </section>
</main>
@endsection
