@extends('layouts.app')

@section('title', 'Consulta Territorial · Celaya (ITER 2020)')
@section('meta_description', 'Prototipo visual de Consulta Territorial basado en ATLAS: consulta y comparación de indicadores censales ITER 2020 en 20 localidades de Celaya (11007).')

@section('content')
@php
  $consultaUrl = $routes['consulta'] ?? '/consulta';
@endphp
<main id="main-content" class="landing" tabindex="-1">
  {{-- HERO · Derivado de Landing.jsx (.hero.topo-background + .hero-preview) --}}
  <section class="hero topo-background" aria-labelledby="hero-title">
    <div class="container hero-grid">
      <div class="hero-copy">
        <span class="eyebrow">
          <span class="eyebrow-dot" aria-hidden="true"></span>
          CONSULTA TERRITORIAL · CELAYA, GUANAJUATO (11007)
        </span>
        <h1 id="hero-title">
          Consulta y compara
          <br>
          indicadores censales
          <br>
          <em>con trazabilidad visible.</em>
        </h1>
        <p>
          Consulta y compara tres conteos del ITER 2020
          (<code>POBTOT</code>, <code>VIVPAR_HAB</code> y <code>VPH_C_ELEC</code>)
          en 20 localidades de Celaya, conservando fuente, periodo, unidad, universo y faltantes explícitos.
        </p>
        <div class="hero-actions">
          <a class="button button-primary" href="{{ $consultaUrl }}">
            Ver estructura de consulta
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M7 17 17 7"/>
              <path d="M7 7h10v10"/>
            </svg>
          </a>
          <a class="button button-white" href="#como-funciona">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/>
              <path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>
            </svg>
            Revisar recorrido previsto
          </a>
        </div>
      </div>

      {{-- MAQUETA VISUAL DEL ESPACIO DE CONSULTA (sin datos inventados) --}}
      <div class="hero-preview" aria-label="Vista esquemática de la estructura de consulta">
        <div class="preview-window">
          <div class="preview-top">
            @include('partials.brand', ['brandLight' => true, 'brandHref' => $consultaUrl])
            <span class="preview-top-badge">Prototipo visual · Sin datos</span>
          </div>
          <div class="preview-body">
            <aside>
              <small>ESQUEMA DE CONSULTA</small>
              <strong>Catálogo de Celaya</strong>
              <div class="preview-input" aria-hidden="true">
                <span>Clave CVEGEO (9 dígitos)</span>
                <span>⌄</span>
              </div>
              <small>INDICADORES ITER 2020</small>
              <div class="preview-type is-accent">
                <span>POBTOT</span>
                <span>—</span>
              </div>
              <div class="preview-type">
                <span>VIVPAR_HAB</span>
                <span>—</span>
              </div>
              <div class="preview-type">
                <span>VPH_C_ELEC</span>
                <span>—</span>
              </div>
              <div class="preview-tip">
                <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                  <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/>
                  <circle cx="12" cy="10" r="3"/>
                </svg>
                <span>Unidad de consulta: localidad censal (11007).</span>
              </div>
            </aside>
            <div class="preview-map">
              <div class="preview-map-pin" aria-hidden="true">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/>
                  <circle cx="12" cy="10" r="3"/>
                </svg>
              </div>
              <span class="preview-map-label">Mapa de puntos (pendiente)</span>
              <p class="preview-map-note">
                Reservado para coordenadas válidas del catálogo. Nunca se inventan marcadores ni polígonos oficiales.
              </p>
              <span class="preview-map-caption">SIN CAPA CARGADA EN ESTE PROTOTIPO</span>
            </div>
          </div>
          <div class="preview-bottom">
            <span>Prototipo visual independiente · Controles de consulta inactivos</span>
            <a href="{{ $consultaUrl }}">
              Abrir vista
              <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M5 12h14"/>
                <path d="m12 5 7 7-7 7"/>
              </svg>
            </a>
          </div>
        </div>
      </div>
    </div>
  </section>

  {{-- FRANJA DE PRINCIPIOS Y AVISO DE ALCANCE --}}
  <div class="container">
    <div class="benefits-row">
      <article class="benefit">
        <span class="icon-disc" aria-hidden="true">
          <svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
            <polyline points="14 2 14 8 20 8"/>
            <circle cx="11.5" cy="14.5" r="2.5"/>
            <path d="M13.3 16.3 15 18"/>
          </svg>
        </span>
        <div>
          <h3>Procedencia y periodo visibles</h3>
          <p>Cada observación conserva fuente, edición y año censal (2020) separados de la fecha de consulta o emisión.</p>
        </div>
      </article>

      <article class="benefit">
        <span class="icon-disc" aria-hidden="true">
          <svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>
            <path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>
            <path d="M7 21h10"/>
            <path d="M12 3v18"/>
            <path d="M3 7h2c2 0 5-1 7-2 2 1 5 2 7 2h2"/>
          </svg>
        </span>
        <div>
          <h3>Mismos criterios para A y B</h3>
          <p>Compara dos localidades distintas en el mismo periodo y con universos explícitos, sin ganador automático.</p>
        </div>
      </article>

      <article class="benefit">
        <span class="icon-disc" aria-hidden="true">
          <svg width="23" height="23" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
            <ellipse cx="12" cy="5" rx="9" ry="3"/>
            <path d="M3 5V19A9 3 0 0 0 21 19V5"/>
            <path d="M3 12A9 3 0 0 0 21 12"/>
          </svg>
        </span>
        <div>
          <h3>Cero válido y faltantes explícitos</h3>
          <p><code>DISPONIBLE</code> admite 0; <code>SIN_DATO</code>, <code>RESERVADO</code> y <code>NO_APLICA</code> exigen valor nulo documentado.</p>
        </div>
      </article>
    </div>

    @include('partials.notice', [
      'tone' => 'warning',
      'message' => '<strong>Alcance preliminar y estado del prototipo:</strong> Consulta Territorial describe contexto demográfico y habitacional; no sustituye estudios técnicos, permisos ni dictámenes de aptitud para construir. Esta pantalla es un prototipo visual sin datos cargados ni acceso activo.'
    ])
  </div>

  {{-- CAPACIDADES PRINCIPALES --}}
  <section class="section container" id="capacidades" aria-labelledby="capacidades-title">
    <div class="section-heading">
      <span class="eyebrow">FUNCIONALIDADES DE LA PRIMERA VERSIÓN</span>
      <h2 id="capacidades-title">Qué permitirá <em>consultar</em></h2>
      <p>Capacidades previstas para la primera versión académica, con fuentes, periodos y limitaciones visibles en cada pantalla.</p>
    </div>

    <div class="feature-grid">
      <a class="feature-card" href="{{ $consultaUrl }}">
        <div class="feature-card-head">
          <span class="icon-disc" aria-hidden="true">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/>
              <circle cx="12" cy="10" r="3"/>
            </svg>
          </span>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M7 17 17 7"/>
            <path d="M7 7h10v10"/>
          </svg>
        </div>
        <h3>Catálogo y mapa de puntos</h3>
        <p>Búsqueda por nombre o clave CVEGEO de 9 dígitos sobre 20 localidades de Celaya. Las localidades sin coordenadas siguen en lista sin inventar puntos.</p>
        <div class="feature-illustration" aria-hidden="true">
          <svg viewBox="0 0 320 130" fill="none">
            <circle cx="240" cy="65" r="78" stroke="#66d2e0" stroke-opacity="0.25" stroke-width="1.5"/>
            <circle cx="240" cy="65" r="48" stroke="#66d2e0" stroke-opacity="0.35" stroke-width="1.5"/>
            <circle cx="240" cy="65" r="18" fill="#1fd2ea" fill-opacity="0.28" stroke="#8ee7f3" stroke-width="2"/>
            <rect x="20" y="22" width="136" height="14" rx="4" fill="#ffffff" fill-opacity="0.22"/>
            <rect x="20" y="48" width="108" height="10" rx="4" fill="#ffffff" fill-opacity="0.16"/>
            <rect x="20" y="68" width="124" height="10" rx="4" fill="#ffffff" fill-opacity="0.16"/>
          </svg>
          <small>CELAYA · 11007 · CATÁLOGO</small>
        </div>
      </a>

      <a class="feature-card" href="{{ $consultaUrl }}">
        <div class="feature-card-head">
          <span class="icon-disc" aria-hidden="true">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="m16 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>
              <path d="m2 16 3-8 3 8c-.87.65-1.92 1-3 1s-2.13-.35-3-1Z"/>
              <path d="M7 21h10"/>
              <path d="M12 3v18"/>
            </svg>
          </span>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M7 17 17 7"/>
            <path d="M7 7h10v10"/>
          </svg>
        </div>
        <h3>Comparación A/B consistente</h3>
        <p>Contraste lado a lado de dos localidades distintas en el periodo solicitado, sin mezclar universos censales ni declarar una ganadora.</p>
        <div class="feature-illustration" aria-hidden="true">
          <svg viewBox="0 0 320 130" fill="none">
            <rect x="22" y="20" width="124" height="72" rx="8" fill="#ffffff" fill-opacity="0.14" stroke="#8de4ef" stroke-opacity="0.5"/>
            <rect x="174" y="20" width="124" height="72" rx="8" fill="#ffffff" fill-opacity="0.14" stroke="#f6c478" stroke-opacity="0.55"/>
            <line x1="154" y1="56" x2="166" y2="56" stroke="#ffffff" stroke-width="2"/>
            <rect x="36" y="36" width="60" height="10" rx="4" fill="#8de4ef" fill-opacity="0.7"/>
            <rect x="188" y="36" width="60" height="10" rx="4" fill="#f6c478" fill-opacity="0.7"/>
          </svg>
          <small>MISMOS CRITERIOS · A Y B</small>
        </div>
      </a>

      <a class="feature-card" href="{{ $consultaUrl }}">
        <div class="feature-card-head">
          <span class="icon-disc" aria-hidden="true">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
              <polyline points="14 2 14 8 20 8"/>
              <line x1="16" y1="13" x2="8" y2="13"/>
              <line x1="16" y1="17" x2="8" y2="17"/>
            </svg>
          </span>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M7 17 17 7"/>
            <path d="M7 7h10v10"/>
          </svg>
        </div>
        <h3>Fichas PDF y administración</h3>
        <p>Descarga de fichas individuales y comparativas con fuentes y faltantes, junto con mantenimiento de catálogos y carga validada de lotes CSV para administradores.</p>
        <div class="feature-illustration" aria-hidden="true">
          <svg viewBox="0 0 320 130" fill="none">
            <rect x="78" y="16" width="164" height="90" rx="8" fill="#ffffff" fill-opacity="0.16" stroke="#9be4ef" stroke-opacity="0.5"/>
            <rect x="96" y="34" width="90" height="10" rx="4" fill="#ffffff" fill-opacity="0.4"/>
            <rect x="96" y="54" width="128" height="8" rx="4" fill="#ffffff" fill-opacity="0.22"/>
            <rect x="96" y="70" width="112" height="8" rx="4" fill="#ffffff" fill-opacity="0.22"/>
          </svg>
          <small>FICHAS · CATÁLOGOS · CSV</small>
        </div>
      </a>
    </div>
  </section>

  {{-- CÓMO FUNCIONA --}}
  <section class="steps-section topo-background" id="como-funciona" aria-labelledby="como-funciona-title">
    <div class="container section">
      <div class="section-heading">
        <span class="eyebrow">DE LA LOCALIDAD A LA FICHA DOCUMENTADA</span>
        <h2 id="como-funciona-title">Así <em>funciona</em></h2>
        <p>Un recorrido claro con acceso controlado por perfil y trazabilidad visible en cada paso.</p>
      </div>

      <div class="steps-grid">
        <article class="step-card">
          <span class="step-number">01</span>
          <h3>Acceso con perfil verificado</h3>
          <p>El acceso valida la cuenta y asigna permisos de consulta o administración desde el servidor, sin selección manual de perfil.</p>
          <span class="step-arrow" aria-hidden="true">→</span>
        </article>

        <article class="step-card">
          <span class="step-number">02</span>
          <h3>Selección en catálogo o mapa</h3>
          <p>Busca por nombre o clave CVEGEO de 9 dígitos entre las 20 localidades de Celaya autorizadas.</p>
          <span class="step-arrow" aria-hidden="true">→</span>
        </article>

        <article class="step-card">
          <span class="step-number">03</span>
          <h3>Detalle trazable de indicadores</h3>
          <p>Revisa <code>POBTOT</code>, <code>VIVPAR_HAB</code> y <code>VPH_C_ELEC</code> con unidad, universo, fuente, periodo y estado.</p>
          <span class="step-arrow" aria-hidden="true">→</span>
        </article>

        <article class="step-card">
          <span class="step-number">04</span>
          <h3>Comparación A/B y ficha PDF</h3>
          <p>Contrasta dos localidades distintas bajo el mismo periodo y descarga la ficha documentada con sus fuentes.</p>
        </article>
      </div>

      @include('partials.notice', [
        'tone' => 'info',
        'message' => 'La comparación presenta diferencias observables de conteos absolutos. No se calculan porcentajes entre universos distintos ni se declara una localidad ganadora.'
      ])
    </div>
  </section>

  {{-- ALCANCE Y ETAPAS --}}
  <section class="section container" id="alcance" aria-labelledby="alcance-title">
    <div class="section-heading">
      <span class="eyebrow">ALCANCE Y PERFILES DEL SISTEMA</span>
      <h2 id="alcance-title">Primera versión y <em>ampliaciones</em></h2>
      <p>Separación explícita entre la primera versión académica y las capacidades adicionales derivadas de ATLAS sujetas a validación posterior.</p>
    </div>

    <div class="audience-grid">
      <article class="audience-card">
        <div class="audience-banner">
          <span class="audience-tag">Rol consulta · v1</span>
        </div>
        <div class="audience-copy">
          <h3>Consulta y detalle</h3>
          <p>Catálogo de 20 localidades de Celaya, mapa de puntos disponibles, detalle de los tres indicadores ITER 2020 y metadatos de fuente.</p>
        </div>
      </article>

      <article class="audience-card">
        <div class="audience-banner">
          <span class="audience-tag">Rol consulta · v1</span>
        </div>
        <div class="audience-copy">
          <h3>Comparación y fichas PDF</h3>
          <p>Comparación A/B con localidades distintas en el mismo periodo y descarga de fichas individuales o comparativas.</p>
        </div>
      </article>

      <article class="audience-card">
        <div class="audience-banner">
          <span class="audience-tag">Rol administrador · v1</span>
        </div>
        <div class="audience-copy">
          <h3>Catálogos e importación CSV</h3>
          <p>Mantenimiento de localidades, indicadores, fuentes y observaciones, más importación CSV validada en bloque.</p>
        </div>
      </article>

      <article class="audience-card">
        <div class="audience-banner">
          <span class="audience-tag">Etapa posterior</span>
        </div>
        <div class="audience-copy">
          <h3>Ampliaciones ATLAS en evaluación</h3>
          <p>Pantallas y funciones adicionales derivadas de ATLAS (no implementadas): sujetas a validación de fuentes, permisos, seguridad y viabilidad, sin prometer predicciones ni dictámenes.</p>
        </div>
      </article>
    </div>
  </section>

  {{-- PREGUNTAS FRECUENTES --}}
  <section class="section container faq-section" id="preguntas" aria-labelledby="preguntas-title">
    <div class="section-heading">
      <span class="eyebrow">DUDAS COMUNES</span>
      <h2 id="preguntas-title">Preguntas <em>frecuentes</em></h2>
    </div>

    <div class="faq-grid">
      <details>
        <summary>¿Qué cobertura geográfica y temporal tiene la primera versión?</summary>
        <p>La primera versión cubre 20 localidades del municipio de Celaya, Guanajuato (clave municipal <code>11007</code>), con tres variables del ITER 2020 (<code>POBTOT</code>, <code>VIVPAR_HAB</code> y <code>VPH_C_ELEC</code>). Los datos de 2020 se muestran con su año de referencia, nunca como mediciones actuales.</p>
      </details>

      <details>
        <summary>¿Por qué no se calculan porcentajes entre los tres indicadores?</summary>
        <p>Porque sus universos censales no son equivalentes. El sistema presenta conteos absolutos junto con su definición, unidad y universo documentado, sin dividir <code>VPH_C_ELEC</code> entre <code>VIVPAR_HAB</code> ni imponer <code>VPH_C_ELEC &lt;= VIVPAR_HAB</code>.</p>
      </details>

      <details>
        <summary>¿Qué diferencia hay entre 0 y un dato faltante?</summary>
        <p>Cero es un conteo válido cuando el estado es <code>DISPONIBLE</code>. Cuando falta información o está protegida se muestra valor nulo acompañado de su estado explícito: <code>SIN_DATO</code>, <code>RESERVADO</code> o <code>NO_APLICA</code>.</p>
      </details>

      <details>
        <summary>¿Qué está activo en este prototipo visual?</summary>
        <p>Este prototipo muestra únicamente la estructura visual y la navegación entre pantallas. El acceso por cuenta, el catálogo real, el mapa interactivo, la comparación A/B, las fichas PDF, la administración y cualquier ampliación posterior permanecen inactivos hasta su integración y validación.</p>
      </details>
    </div>
  </section>

  {{-- CIERRE --}}
  <section class="container closing-cta topo-background" aria-labelledby="closing-title">
    <div>
      <span class="eyebrow">PROTOTIPO VISUAL DE INTERFAZ</span>
      <h2 id="closing-title">
        Revisa la estructura
        <br>
        <em>antes de conectar datos.</em>
      </h2>
      <p>Inspecciona la maqueta del espacio de consulta (mapa y panel lateral) con controles explícitamente inactivos hasta conectar el servicio.</p>
    </div>
    <div class="closing-cta-actions">
      <a class="button button-primary" href="{{ $consultaUrl }}">
        Ver estructura de consulta
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M7 17 17 7"/>
          <path d="M7 7h10v10"/>
        </svg>
      </a>
    </div>
  </section>
</main>
@endsection
