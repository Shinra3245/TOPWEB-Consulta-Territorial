@extends('layouts.base')

@section('titulo', 'Consulta territorial · '.config('app.name', 'Consulta Territorial'))
@section('meta_description', 'Catálogo, mapa de puntos, detalle de indicadores ITER 2020 y comparación A/B de 20 localidades de Celaya (11007).')
@section('header_context', 'workspace')
@section('mostrar_pie', '0')

@section('head_extra')
  <link rel="stylesheet" href="{{ asset('lib/leaflet/leaflet.css') }}">
@endsection

@section('contenido')
@php
  $inicioUrl = route('inicio');
@endphp
<main
  id="main-content"
  class="workspace"
  tabindex="-1"
  data-api-base="{{ $apiBaseUrl }}"
  data-perfil-url="{{ $perfilUrl }}"
  data-acceso-url="{{ $accesoUrl }}"
  @if($firebaseConfigurado)
    data-firebase-config="{{ json_encode($firebaseWebConfig, JSON_UNESCAPED_SLASHES) }}"
  @endif
>
  {{-- COLUMNA IZQUIERDA · MAPA INTERACTIVO LEAFLET (solo coordenadas válidas del servidor) --}}
  <section class="workspace-map" aria-label="Mapa de puntos de localidades de Celaya">
    <div class="workspace-map-stage">
      <div id="mapa-consulta" class="workspace-map-leaflet" role="region" aria-label="Mapa territorial de referencia"></div>

      <span class="workspace-map-badge" data-map-badge>
        <span class="eyebrow-dot" aria-hidden="true"></span>
        <span data-map-badge-text>CELAYA · 11007 · SIN SESIÓN ACTIVA</span>
      </span>

      <div class="workspace-map-empty" data-map-overlay>
        <div class="preview-map-pin" aria-hidden="true">
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/>
            <circle cx="12" cy="10" r="3"/>
          </svg>
        </div>
        <h2>Mapa de puntos de Celaya</h2>
        <p class="workspace-map-desc" data-map-overlay-text>
          Inicia sesión para consultar las localidades con coordenadas válidas del catálogo. Nunca se inventan marcadores ni polígonos oficiales.
        </p>
      </div>

      <div class="workspace-map-tile-warn" data-tile-error role="status" aria-live="polite" hidden>
        Cartografía base temporalmente no disponible; el catálogo y los puntos con coordenadas siguen operativos.
      </div>
    </div>

    <div class="workspace-map-footer">
      <span data-map-count>Sin datos cargados</span>
      <span>Cartografía de referencia · © OpenStreetMap contributors</span>
    </div>
  </section>

  {{-- COLUMNA DERECHA · CATÁLOGO, DETALLE Y COMPARACIÓN A/B --}}
  <section class="workspace-panel" aria-labelledby="workspace-panel-title">
    <div class="consulta-head">
      <div>
        <span class="eyebrow workspace-eyebrow">CELAYA · MUNICIPIO 11007 · ITER 2020</span>
        <h1 id="workspace-panel-title" class="workspace-title">
          Consulta de localidad y comparación A/B
        </h1>
      </div>

      <div class="consulta-session-bar" data-consulta-session hidden>
        <div class="consulta-session-meta">
          <strong data-session-nombre>—</strong>
          <span class="status-pill" data-session-rol>—</span>
        </div>
        <button type="button" class="button button-outline button-sm" data-consulta-signout>Cerrar sesión</button>
      </div>
    </div>

    <noscript>
      @include('partials.notice', [
        'tone' => 'warning',
        'message' => '<strong>JavaScript requerido:</strong> la consulta autenticada y el mapa interactivo requieren JavaScript habilitado.'
      ])
    </noscript>

    @if(! $firebaseConfigurado)
      @include('partials.notice', [
        'tone' => 'warning',
        'message' => '<strong>Acceso no configurado en este entorno:</strong> faltan las variables públicas del proveedor de identidad. No se muestran datos ficticios ni se simula una sesión.'
      ])
    @endif

    <div class="notice notice-warning" data-auth-required role="status" hidden>
      <div>
        <strong>Requiere acceso:</strong> inicia sesión con tu cuenta autorizada para consultar el catálogo, el detalle y la comparación A/B.
        <a class="workspace-inline-link" href="{{ $accesoUrl }}">Ir a iniciar sesión →</a>
      </div>
    </div>

    <div class="notice notice-warning" data-auth-forbidden role="alert" hidden>
      <div class="consulta-notice-row">
        <span><strong>Sin autorización (403):</strong> tu cuenta fue verificada pero no tiene permiso en Consulta Territorial.</span>
        <button type="button" class="button button-outline button-sm" data-consulta-signout-forbidden>Cerrar sesión</button>
      </div>
    </div>

    <div class="auth-feedback" data-consulta-status role="status" aria-live="polite" hidden></div>
    <div class="auth-error" data-consulta-error role="alert" aria-live="assertive" hidden></div>
    <div class="consulta-retry-wrap" data-consulta-retry-wrap hidden>
      <button type="button" class="button button-outline button-sm" data-consulta-retry>Reintentar consulta</button>
    </div>

    {{-- CONTROLES DE BÚSQUEDA Y PERIODO --}}
    <div class="workspace-form-grid" data-consulta-controls>
      <div class="consulta-search-row">
        <div class="panel-field">
          <label for="filtro-localidad">Buscar localidad de Celaya (nombre o clave CVEGEO de 9 dígitos)</label>
          <input
            id="filtro-localidad"
            type="search"
            placeholder="Ej. Celaya o 110070001"
            maxlength="100"
            disabled
            aria-disabled="true"
          >
        </div>

        <div class="panel-field consulta-periodo-field">
          <label for="filtro-periodo">Periodo</label>
          <input
            id="filtro-periodo"
            type="number"
            value="2020"
            min="1900"
            max="2100"
            step="1"
            disabled
            aria-disabled="true"
          >
        </div>
      </div>

      {{-- LISTA DEL CATÁLOGO --}}
      <div class="consulta-catalog-box" aria-label="Catálogo de localidades">
        <div class="consulta-catalog-head">
          <strong data-catalog-summary>Catálogo de localidades</strong>
          <small>Nombre · clave CVEGEO</small>
        </div>
        <div class="consulta-catalog-list" data-localidades-list role="list">
          <p class="consulta-empty-note" data-catalog-empty>Sin datos cargados. Inicia sesión para consultar el catálogo.</p>
        </div>
      </div>
    </div>

    {{-- DETALLE DE LOCALIDAD --}}
    <section class="consulta-section" data-detalle-section aria-labelledby="detalle-heading">
      <div class="consulta-section-head">
        <h2 id="detalle-heading" class="workspace-subhead">Detalle de localidad</h2>
        <div class="consulta-head-actions">
          <span class="status-pill" data-detalle-periodo>Periodo: 2020</span>
          <button type="button" class="button button-outline button-sm" data-btn-pdf-localidad disabled aria-disabled="true">
            Descargar ficha PDF
          </button>
        </div>
      </div>

      <div class="consulta-meta-box" data-detalle-meta hidden>
        <div>
          <strong data-detalle-nombre>—</strong>
          <small data-detalle-cvegeo>—</small>
        </div>
        <small data-detalle-coords>—</small>
      </div>

      <div class="table-wrap">
        <table class="indicator-table">
          <thead>
            <tr>
              <th scope="col">Indicador</th>
              <th scope="col">Unidad / Universo</th>
              <th scope="col">Periodo</th>
              <th scope="col">Valor y estado</th>
              <th scope="col">Fuente</th>
            </tr>
          </thead>
          <tbody data-detalle-tbody>
            <tr>
              <td><strong>POBTOT</strong></td>
              <td>Personas · Población total</td>
              <td>2020</td>
              <td><span class="status-pill">Sin datos cargados</span></td>
              <td>—</td>
            </tr>
            <tr>
              <td><strong>VIVPAR_HAB</strong></td>
              <td>Viviendas · Viviendas particulares habitadas</td>
              <td>2020</td>
              <td><span class="status-pill">Sin datos cargados</span></td>
              <td>—</td>
            </tr>
            <tr>
              <td><strong>VPH_C_ELEC</strong></td>
              <td>Viviendas · Viviendas particulares habitadas que disponen de energía eléctrica</td>
              <td>2020</td>
              <td><span class="status-pill">Sin datos cargados</span></td>
              <td>—</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="consulta-sources" data-detalle-fuentes hidden></div>
    </section>

    {{-- COMPARACIÓN A/B --}}
    <section class="consulta-section" data-comparacion-section aria-labelledby="comparacion-heading">
      <div class="consulta-section-head">
        <h2 id="comparacion-heading" class="workspace-subhead">Comparación A/B (mismo periodo, sin ganador)</h2>
      </div>

      <div class="panel-pair">
        <div class="panel-field">
          <label for="selector-a">Localidad A</label>
          <select id="selector-a" disabled aria-disabled="true">
            <option value="">Sin catálogo cargado</option>
          </select>
        </div>
        <div class="panel-field">
          <label for="selector-b">Localidad B (A ≠ B)</label>
          <select id="selector-b" disabled aria-disabled="true">
            <option value="">Sin catálogo cargado</option>
          </select>
        </div>
      </div>

      <div class="consulta-compare-actions">
        <button type="button" class="button button-primary button-sm" data-btn-comparar disabled aria-disabled="true">
          Comparar A y B
        </button>
        <button type="button" class="button button-outline button-sm" data-btn-pdf-comparacion disabled aria-disabled="true">
          Descargar ficha comparativa PDF
        </button>
      </div>

      <div class="table-wrap" data-comparacion-wrap hidden>
        <table class="indicator-table">
          <thead>
            <tr>
              <th scope="col">Indicador y universo</th>
              <th scope="col" data-comp-head-a>Localidad A</th>
              <th scope="col" data-comp-head-b>Localidad B</th>
            </tr>
          </thead>
          <tbody data-comparacion-tbody></tbody>
        </table>
      </div>
      <div class="consulta-sources" data-comparacion-fuentes hidden></div>
    </section>

    <div class="panel-actions">
      <a class="button button-white" href="{{ $inicioUrl }}">
        ← Volver al inicio
      </a>
    </div>
  </section>
</main>
@endsection

@section('scripts')
  <script src="{{ asset('lib/leaflet/leaflet.js') }}" defer></script>
  <script type="module" src="{{ asset('js/consulta.js') }}"></script>
@endsection
