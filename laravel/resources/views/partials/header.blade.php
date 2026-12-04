@php
  $headerContext = $headerContext ?? 'landing';
  $inicioUrl = route('inicio');
  $consultaUrl = route('consulta');
  $accesoUrl = route('acceso');
@endphp
<header class="site-header system-header {{ $headerContext === 'landing' ? 'public-header' : ($headerContext === 'auth' ? 'auth-header' : 'workspace-header') }}">
  <div class="header-inner">
    @include('partials.brand', ['brandLight' => true, 'brandHref' => $inicioUrl])

    <span class="header-location" aria-label="Cobertura geográfica">
      <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/>
        <circle cx="12" cy="10" r="3"/>
      </svg>
      Celaya · 11007 (20 localidades)
    </span>

    <button
      type="button"
      class="icon-button menu-toggle"
      data-menu-toggle
      aria-label="Abrir menú"
      aria-controls="primary-navigation"
      aria-expanded="false"
    >
      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true">
        <line x1="4" y1="7" x2="20" y2="7"/>
        <line x1="4" y1="12" x2="20" y2="12"/>
        <line x1="4" y1="17" x2="20" y2="17"/>
      </svg>
    </button>

    <nav id="primary-navigation" aria-label="Navegación principal" class="navigation {{ $headerContext === 'landing' ? 'public-navigation' : '' }}">
      @if($headerContext === 'landing')
        <div class="public-primary-links">
          <a href="{{ $inicioUrl }}" @if(request()->routeIs('inicio')) aria-current="page" @endif>Inicio</a>
          <a href="{{ $inicioUrl }}#capacidades">Capacidades</a>
          <a href="{{ $inicioUrl }}#como-funciona">Cómo funciona</a>
          <a href="{{ $inicioUrl }}#alcance">Alcance</a>
          <a href="{{ $inicioUrl }}#preguntas">Preguntas</a>
        </div>

        <div class="public-pages" data-more-menu>
          <button
            type="button"
            class="public-pages-trigger"
            data-more-trigger
            aria-label="Abrir vistas disponibles"
            aria-controls="public-pages-panel"
            aria-expanded="false"
          >
            <span>Vistas</span>
            <svg class="public-pages-chevron" width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="m6 9 6 6 6-6"/>
            </svg>
          </button>
          <div class="public-pages-panel" id="public-pages-panel" aria-label="Vistas disponibles">
            <span class="public-pages-heading">VISTAS Y ESTADO</span>
            <a href="{{ $consultaUrl }}" @if(request()->routeIs('consulta')) aria-current="page" @endif>
              <span class="public-pages-icon" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <polygon points="3 6 9 3 15 6 21 3 21 18 15 21 9 18 3 21"/>
                  <line x1="9" y1="3" x2="9" y2="18"/>
                  <line x1="15" y1="6" x2="15" y2="21"/>
                </svg>
              </span>
              <span class="public-pages-copy">
                <strong>Estructura de consulta</strong>
                <small>Vista estructural de catálogo, mapa y tabla sin datos cargados</small>
              </span>
            </a>
            <a href="{{ $accesoUrl }}" @if(request()->routeIs('acceso')) aria-current="page" @endif>
              <span class="public-pages-icon" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10"/>
                </svg>
              </span>
              <span class="public-pages-copy">
                <strong>Acceso y perfil</strong>
                <small>Inicio de sesión y verificación de identidad en servidor</small>
              </span>
            </a>
            <a href="{{ route('administracion') }}" @if(request()->routeIs('administracion')) aria-current="page" @endif>
              <span class="public-pages-icon" aria-hidden="true">
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                  <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
                  <polyline points="14 2 14 8 20 8"/>
                </svg>
              </span>
              <span class="public-pages-copy">
                <strong>Administración e importación</strong>
                <small>Gestión de catálogos, observaciones y lotes CSV (rol administrador)</small>
              </span>
            </a>
          </div>
        </div>
      @else
        <div class="workspace-links">
          <a href="{{ $inicioUrl }}">Inicio</a>
          <a href="{{ $consultaUrl }}" @if(request()->routeIs('consulta')) aria-current="page" @endif>Estructura de consulta</a>
          <a href="{{ $inicioUrl }}#alcance">Alcance</a>
          <a href="{{ $inicioUrl }}#preguntas">Preguntas</a>
        </div>
      @endif

      <a class="button button-outline header-signin" href="{{ $accesoUrl }}" @if(request()->routeIs('acceso')) aria-current="page" @endif>
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M15 3h4a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-4"/>
          <polyline points="10 17 15 12 10 7"/>
          <line x1="15" y1="12" x2="3" y2="12"/>
        </svg>
        Iniciar sesión
      </a>

      @if($headerContext === 'landing')
        <a class="button header-cta" href="{{ $consultaUrl }}">
          Ver estructura
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <path d="M7 17 17 7"/>
            <path d="M7 7h10v10"/>
          </svg>
        </a>
      @endif
    </nav>
  </div>
</header>
