@extends('layouts.base')

@section('titulo', 'Administración · '.config('app.name', 'Consulta Territorial'))
@section('meta_description', 'Interfaz de administración de catálogos, observaciones e importación CSV de Consulta Territorial (requiere rol administrador verificado en servidor).')
@section('header_context', 'workspace')
@section('mostrar_pie', '0')

@section('contenido')
<main
  id="main-content"
  class="admin-page"
  tabindex="-1"
  data-api-base="{{ $apiBaseUrl }}"
  data-perfil-url="{{ $perfilUrl }}"
  data-acceso-url="{{ $accesoUrl }}"
  @if($firebaseConfigurado)
    data-firebase-config="{{ json_encode($firebaseWebConfig, JSON_UNESCAPED_SLASHES) }}"
  @endif
>
  <div class="container admin-shell">
    <div class="consulta-head">
      <div>
        <span class="eyebrow workspace-eyebrow">ADMINISTRACIÓN · ROL VERIFICADO EN SERVIDOR</span>
        <h1 class="workspace-title">Gestión de catálogos, observaciones e importación CSV</h1>
      </div>

      <div class="consulta-session-bar" data-admin-session hidden>
        <div class="consulta-session-meta">
          <strong data-admin-nombre>—</strong>
          <span class="status-pill" data-admin-rol>—</span>
        </div>
        <button type="button" class="button button-outline button-sm" data-admin-signout>Cerrar sesión</button>
      </div>
    </div>

    <noscript>
      @include('partials.notice', [
        'tone' => 'warning',
        'message' => '<strong>JavaScript requerido:</strong> la verificación de rol y las operaciones administrativas requieren JavaScript habilitado.'
      ])
    </noscript>

    @if(! $firebaseConfigurado)
      @include('partials.notice', [
        'tone' => 'warning',
        'message' => '<strong>Acceso no configurado en este entorno:</strong> faltan las variables públicas del proveedor de identidad. No se simula una sesión administrativa.'
      ])
    @endif

    @include('partials.notice', [
      'tone' => 'info',
      'message' => '<strong>Alcance operativo:</strong> esta interfaz se conecta con los endpoints administrativos <code>/api/v1/admin/*</code> e importación CSV atómica <code>/api/v1/admin/importaciones/observaciones</code>, sujetos a verificación de rol <code>administrador</code> en servidor.'
    ])

    <div class="notice notice-warning" data-admin-auth-required role="status" hidden>
      <div>
        <strong>Requiere acceso (401):</strong> inicia sesión con una cuenta de administrador autorizada en el servidor.
        <a class="workspace-inline-link" href="{{ $accesoUrl }}">Ir a iniciar sesión →</a>
      </div>
    </div>

    <div class="notice notice-warning" data-admin-forbidden role="alert" hidden>
      <div class="consulta-notice-row">
        <span><strong>Acceso denegado (403):</strong> esta sección requiere rol <code>administrador</code> verificado en el servidor.</span>
        <button type="button" class="button button-outline button-sm" data-admin-signout-forbidden>Cerrar sesión</button>
      </div>
    </div>

    <div class="auth-feedback" data-admin-status role="status" aria-live="polite" hidden></div>
    <div class="auth-error" data-admin-error role="alert" aria-live="assertive" hidden></div>
    <div class="admin-details-box" data-admin-error-details hidden></div>

    {{-- CONFIRMACIÓN EXPLÍCITA DE BAJA --}}
    <div class="notice notice-warning" data-admin-confirm role="alertdialog" aria-modal="true" aria-labelledby="admin-confirm-title" aria-describedby="admin-confirm-text" hidden>
      <div class="admin-confirm-body">
        <div>
          <strong id="admin-confirm-title">Confirmar eliminación</strong>
          <p id="admin-confirm-text" data-admin-confirm-text class="admin-confirm-text">—</p>
        </div>
        <div class="admin-confirm-actions">
          <button type="button" class="button button-primary button-sm" data-admin-confirm-yes>Confirmar baja</button>
          <button type="button" class="button button-outline button-sm" data-admin-confirm-no>Cancelar</button>
        </div>
      </div>
    </div>

    {{-- PESTAÑAS MODULARES --}}
    <div class="admin-tabs" role="tablist" aria-label="Secciones de administración">
      <button type="button" role="tab" id="tab-observaciones" aria-selected="true" aria-controls="panel-observaciones" class="admin-tab is-active" data-admin-tab="observaciones">Observaciones</button>
      <button type="button" role="tab" id="tab-csv" aria-selected="false" tabindex="-1" aria-controls="panel-csv" class="admin-tab" data-admin-tab="csv">Importación CSV</button>
      <button type="button" role="tab" id="tab-localidades" aria-selected="false" tabindex="-1" aria-controls="panel-localidades" class="admin-tab" data-admin-tab="localidades">Localidades</button>
      <button type="button" role="tab" id="tab-indicadores" aria-selected="false" tabindex="-1" aria-controls="panel-indicadores" class="admin-tab" data-admin-tab="indicadores">Indicadores</button>
      <button type="button" role="tab" id="tab-fuentes" aria-selected="false" tabindex="-1" aria-controls="panel-fuentes" class="admin-tab" data-admin-tab="fuentes">Fuentes</button>
    </div>

    {{-- PANEL 1: OBSERVACIONES --}}
    <section id="panel-observaciones" role="tabpanel" aria-labelledby="tab-observaciones" class="admin-panel" data-admin-panel="observaciones">
      <h2 class="workspace-subhead">Alta, actualización y baja de observaciones</h2>
      <form method="post" class="admin-form-grid" data-form-observacion novalidate>
        <div class="panel-pair">
          <div class="panel-field">
            <label for="obs-localidad">Localidad (CVEGEO)</label>
            <select id="obs-localidad" data-admin-control disabled aria-disabled="true">
              <option value="">Sin catálogo cargado</option>
            </select>
          </div>
          <div class="panel-field">
            <label for="obs-indicador">Indicador</label>
            <select id="obs-indicador" data-admin-control disabled aria-disabled="true">
              <option value="">Sin catálogo cargado</option>
            </select>
          </div>
        </div>

        <div class="admin-triple">
          <div class="panel-field">
            <label for="obs-periodo">Periodo (año)</label>
            <input id="obs-periodo" type="number" value="2020" min="1900" max="2100" step="1" data-admin-control disabled aria-disabled="true">
          </div>
          <div class="panel-field">
            <label for="obs-estado">Estado</label>
            <select id="obs-estado" data-admin-control disabled aria-disabled="true">
              <option value="DISPONIBLE">DISPONIBLE</option>
              <option value="SIN_DATO">SIN_DATO</option>
              <option value="RESERVADO">RESERVADO</option>
              <option value="NO_APLICA">NO_APLICA</option>
            </select>
          </div>
          <div class="panel-field">
            <label for="obs-valor">Valor entero (vacío si no es DISPONIBLE)</label>
            <input id="obs-valor" type="text" inputmode="numeric" pattern="[0-9]*" maxlength="19" autocomplete="off" placeholder="Ej. 0 o 378143" data-admin-control disabled aria-disabled="true">
          </div>
        </div>

        <div class="panel-pair">
          <div class="panel-field">
            <label for="obs-fuente">Fuente</label>
            <select id="obs-fuente" data-admin-control disabled aria-disabled="true">
              <option value="">Sin catálogo cargado</option>
            </select>
          </div>
          <div class="panel-field">
            <label for="obs-nota">Nota / fundamento (opcional)</label>
            <input id="obs-nota" type="text" maxlength="10000" placeholder="Fundamento documental si aplica" data-admin-control disabled aria-disabled="true">
          </div>
        </div>

        <div class="consulta-compare-actions">
          <button type="submit" class="button button-primary button-sm" data-admin-control disabled aria-disabled="true">Crear observación (POST)</button>
          <button type="button" class="button button-outline button-sm" data-btn-obs-patch data-admin-control disabled aria-disabled="true">Actualizar existente (PATCH)</button>
          <button type="button" class="button button-outline button-sm" data-btn-obs-delete data-admin-control disabled aria-disabled="true">Eliminar observación (DELETE)</button>
        </div>
      </form>
    </section>

    {{-- PANEL 2: IMPORTACIÓN CSV --}}
    <section id="panel-csv" role="tabpanel" aria-labelledby="tab-csv" class="admin-panel" data-admin-panel="csv" hidden>
      <h2 class="workspace-subhead">Importación atómica de observaciones (CSV de 8 columnas)</h2>
      <p class="admin-help-text">
        Encabezado requerido en orden exacto (UTF-8, separado por coma):
        <code>clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente</code>
      </p>
      <form method="post" class="admin-form-grid" data-form-csv novalidate>
        <div class="panel-field">
          <label for="csv-archivo">Archivo CSV</label>
          <input id="csv-archivo" type="file" accept=".csv,text/csv" data-admin-control disabled aria-disabled="true">
        </div>
        <div class="consulta-compare-actions">
          <button type="submit" class="button button-primary button-sm" data-admin-control disabled aria-disabled="true">Importar lote CSV (POST)</button>
        </div>
      </form>
    </section>

    {{-- PANEL 3: LOCALIDADES --}}
    <section id="panel-localidades" role="tabpanel" aria-labelledby="tab-localidades" class="admin-panel" data-admin-panel="localidades" hidden>
      <h2 class="workspace-subhead">Catálogo de localidades</h2>
      <form method="post" class="admin-form-grid" data-form-localidad novalidate>
        <div class="admin-triple">
          <div class="panel-field">
            <label for="loc-cvegeo">Clave oficial (CVEGEO, 9 dígitos)</label>
            <input id="loc-cvegeo" type="text" maxlength="9" placeholder="110070001" data-admin-control disabled aria-disabled="true">
          </div>
          <div class="panel-field">
            <label for="loc-nombre">Nombre</label>
            <input id="loc-nombre" type="text" maxlength="200" placeholder="Nombre de la localidad" data-admin-control disabled aria-disabled="true">
          </div>
          <div class="panel-field">
            <label for="loc-municipio">Municipio</label>
            <input id="loc-municipio" type="text" maxlength="100" placeholder="Celaya" data-admin-control disabled aria-disabled="true">
          </div>
        </div>
        <div class="panel-pair">
          <div class="panel-field">
            <label for="loc-lat">Latitud (opcional, en par con longitud)</label>
            <input id="loc-lat" type="text" placeholder="20.523500" data-admin-control disabled aria-disabled="true">
          </div>
          <div class="panel-field">
            <label for="loc-lon">Longitud (opcional, en par con latitud)</label>
            <input id="loc-lon" type="text" placeholder="-100.815700" data-admin-control disabled aria-disabled="true">
          </div>
        </div>
        <p class="admin-hint">En «Actualizar» solo se envían los campos con contenido; las coordenadas vacías se conservan.</p>
        <label class="admin-check"><input id="loc-borrar-coords" type="checkbox" data-admin-control disabled aria-disabled="true"> Borrar coordenadas existentes al actualizar (pide confirmación)</label>
        <div class="consulta-compare-actions">
          <button type="submit" class="button button-primary button-sm" data-admin-control disabled aria-disabled="true">Crear localidad (POST)</button>
          <button type="button" class="button button-outline button-sm" data-btn-loc-patch data-admin-control disabled aria-disabled="true">Actualizar (PATCH)</button>
        </div>
      </form>

      <div class="table-wrap">
        <table class="indicator-table">
          <thead>
            <tr>
              <th scope="col">CVEGEO</th>
              <th scope="col">Nombre</th>
              <th scope="col">Municipio</th>
              <th scope="col">Coordenadas</th>
              <th scope="col">Acciones</th>
            </tr>
          </thead>
          <tbody data-admin-localidades-tbody>
            <tr><td colspan="5">Sin datos cargados.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    {{-- PANEL 4: INDICADORES --}}
    <section id="panel-indicadores" role="tabpanel" aria-labelledby="tab-indicadores" class="admin-panel" data-admin-panel="indicadores" hidden>
      <h2 class="workspace-subhead">Catálogo de indicadores</h2>
      <form method="post" class="admin-form-grid" data-form-indicador novalidate>
        <div class="panel-pair">
          <div class="panel-field">
            <label for="ind-clave">Clave (A-Z, 0-9, «_», «.», «-»)</label>
            <input id="ind-clave" type="text" maxlength="50" pattern="[A-Za-z0-9_.\-]+" placeholder="Ej. POBTOT" data-admin-control disabled aria-disabled="true">
          </div>
          <div class="panel-field">
            <label for="ind-unidad">Unidad</label>
            <input id="ind-unidad" type="text" maxlength="100" placeholder="Ej. personas" data-admin-control disabled aria-disabled="true">
          </div>
        </div>
        <div class="panel-pair">
          <div class="panel-field">
            <label for="ind-descripcion">Descripción</label>
            <input id="ind-descripcion" type="text" maxlength="10000" placeholder="Descripción oficial del indicador" data-admin-control disabled aria-disabled="true">
          </div>
          <div class="panel-field">
            <label for="ind-universo">Universo</label>
            <input id="ind-universo" type="text" maxlength="10000" placeholder="Ej. Población total" data-admin-control disabled aria-disabled="true">
          </div>
        </div>
        <div class="consulta-compare-actions">
          <button type="submit" class="button button-primary button-sm" data-admin-control disabled aria-disabled="true">Crear indicador (POST)</button>
          <button type="button" class="button button-outline button-sm" data-btn-ind-patch data-admin-control disabled aria-disabled="true">Actualizar (PATCH)</button>
        </div>
      </form>

      <div class="table-wrap">
        <table class="indicator-table">
          <thead>
            <tr>
              <th scope="col">Clave</th>
              <th scope="col">Descripción</th>
              <th scope="col">Unidad</th>
              <th scope="col">Universo</th>
              <th scope="col">Acciones</th>
            </tr>
          </thead>
          <tbody data-admin-indicadores-tbody>
            <tr><td colspan="5">Sin datos cargados.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    {{-- PANEL 5: FUENTES --}}
    <section id="panel-fuentes" role="tabpanel" aria-labelledby="tab-fuentes" class="admin-panel" data-admin-panel="fuentes" hidden>
      <h2 class="workspace-subhead">Catálogo de fuentes</h2>
      <form method="post" class="admin-form-grid" data-form-fuente novalidate>
        <div class="admin-triple">
          <div class="panel-field">
            <label for="fue-codigo">Código (A-Z, 0-9, «_», «.», «-»)</label>
            <input id="fue-codigo" type="text" maxlength="50" pattern="[A-Za-z0-9_.\-]+" placeholder="Ej. INEGI-ITER-2020" data-admin-control disabled aria-disabled="true">
          </div>
          <div class="panel-field">
            <label for="fue-institucion">Institución</label>
            <input id="fue-institucion" type="text" maxlength="200" placeholder="Ej. INEGI" data-admin-control disabled aria-disabled="true">
          </div>
          <div class="panel-field">
            <label for="fue-fecha">Fecha de consulta</label>
            <input id="fue-fecha" type="date" data-admin-control disabled aria-disabled="true">
          </div>
        </div>
        <div class="admin-triple">
          <div class="panel-field">
            <label for="fue-titulo">Título</label>
            <input id="fue-titulo" type="text" maxlength="255" placeholder="Título de la fuente" data-admin-control disabled aria-disabled="true">
          </div>
          <div class="panel-field">
            <label for="fue-edicion">Edición (opcional)</label>
            <input id="fue-edicion" type="text" maxlength="100" placeholder="Ej. 2020" data-admin-control disabled aria-disabled="true">
          </div>
          <div class="panel-field">
            <label for="fue-enlace">Enlace (opcional)</label>
            <input id="fue-enlace" type="url" maxlength="2000" placeholder="https://..." data-admin-control disabled aria-disabled="true">
          </div>
        </div>
        <div class="consulta-compare-actions">
          <button type="submit" class="button button-primary button-sm" data-admin-control disabled aria-disabled="true">Crear fuente (POST)</button>
          <button type="button" class="button button-outline button-sm" data-btn-fue-patch data-admin-control disabled aria-disabled="true">Actualizar (PATCH)</button>
        </div>
      </form>

      <div class="table-wrap">
        <table class="indicator-table">
          <thead>
            <tr>
              <th scope="col">Código</th>
              <th scope="col">Institución</th>
              <th scope="col">Título</th>
              <th scope="col">Edición</th>
              <th scope="col">Fecha consulta</th>
              <th scope="col">Acciones</th>
            </tr>
          </thead>
          <tbody data-admin-fuentes-tbody>
            <tr><td colspan="6">Sin datos cargados.</td></tr>
          </tbody>
        </table>
      </div>
    </section>

    <div class="panel-actions">
      <a class="button button-white" href="{{ route('consulta') }}">← Ir a consulta</a>
      <a class="button button-white" href="{{ route('inicio') }}">Inicio</a>
    </div>
  </div>
</main>
@endsection

@section('scripts')
  <script type="module" src="{{ asset('js/administracion.js') }}"></script>
@endsection
