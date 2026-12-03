@extends('layouts.base')

@section('titulo', 'Estructura de consulta · '.config('app.name', 'Consulta Territorial'))
@section('meta_description', 'Vista estructural de consulta territorial para Celaya (11007), sin datos inventados ni controles falsamente funcionales.')
@section('header_context', 'workspace')
@section('mostrar_pie', '0')

@section('contenido')
@php
  $inicioUrl = route('inicio');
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
      <p class="workspace-map-desc">
        Espacio reservado para mostrar coordenadas válidas del catálogo de 20 localidades de Celaya.
        No se dibujan puntos inventados ni polígonos calculados como límites oficiales.
      </p>
      <span class="status-pill status-pill-warn">Mapa y catálogo pendientes de conexión</span>
    </div>

    <div class="workspace-map-footer">
      <span>Catálogo aún no conectado en esta versión inicial</span>
      <a href="{{ $inicioUrl }}#alcance" class="workspace-footer-link">Alcance y reglas de datos ↗</a>
    </div>
  </section>

  {{-- COLUMNA DERECHA · PANEL DE CONSULTA (controles deshabilitados de forma explícita) --}}
  <section class="workspace-panel" aria-labelledby="workspace-panel-title">
    <div>
      <span class="eyebrow workspace-eyebrow">VISTA ESTRUCTURAL · CONTROLES INACTIVOS</span>
      <h1 id="workspace-panel-title" class="workspace-title">
        Consulta de localidad y comparación A/B
      </h1>
      <p class="workspace-lead">
        Esta vista conserva la disposición en dos columnas de referencia.
        Todos los controles de consulta permanecen deshabilitados para no simular datos ni resultados.
      </p>
    </div>

    @include('partials.notice', [
      'tone' => 'warning',
      'message' => '<strong>Controles inactivos:</strong> la búsqueda, el detalle, la comparación A/B y la descarga de fichas requieren acceso verificado y conexión al catálogo de datos.'
    ])

    <form aria-label="Filtros estructurales de consulta (deshabilitados)">
      <div class="workspace-form-grid">
        <div class="panel-field">
          <label for="filtro-localidad">Buscar localidad de Celaya (nombre o clave CVEGEO de 9 dígitos)</label>
          <input
            id="filtro-localidad"
            type="search"
            placeholder="Inactivo — requiere catálogo conectado"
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
      <h2 class="workspace-subhead">Esquema de indicadores (ITER 2020)</h2>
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
        Consultar localidad (inactivo)
      </button>
      <button type="button" class="button button-outline" disabled aria-disabled="true">
        Comparar A/B (inactivo)
      </button>
      <button type="button" class="button button-outline" disabled aria-disabled="true">
        Descargar ficha PDF (inactivo)
      </button>
      <a class="button button-white" href="{{ $inicioUrl }}">
        ← Volver al inicio
      </a>
    </div>
  </section>
</main>
@endsection
