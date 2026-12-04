@extends('layouts.base')

@section('titulo', 'Acceso · '.config('app.name', 'Consulta Territorial'))
@section('meta_description', 'Inicio de sesión para Consulta Territorial (Celaya, ITER 2020) con verificación de identidad y perfil en servidor.')
@section('header_context', 'auth')
@section('mostrar_pie', '0')

@section('contenido')
<main
  id="main-content"
  class="auth-page topo-background"
  tabindex="-1"
  data-perfil-url="{{ $perfilUrl }}"
  data-registro-url="{{ $registroUrl }}"
  data-registro-publico="{{ $registroPublico ? '1' : '0' }}"
  @if($firebaseConfigurado)
    data-firebase-config="{{ json_encode($firebaseWebConfig, JSON_UNESCAPED_SLASHES) }}"
  @endif
>
  <div class="auth-layout">
    <section class="auth-intro" aria-labelledby="auth-intro-title">
      <span class="auth-kicker">
        <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <path d="M20 10c0 6-8 12-8 12s-8-6-8-12a8 8 0 0 1 16 0Z"/>
          <circle cx="12" cy="10" r="3"/>
        </svg>
        Celaya · 11007
      </span>
      <h1 id="auth-intro-title">
        Accede a tu<br>consulta territorial
      </h1>
      <p class="auth-intro-lead">
        Consulta indicadores censales ITER 2020 de 20 localidades de Celaya con criterios claros, fuentes trazables y permisos verificados en el servidor.
      </p>

      <div class="auth-benefits">
        <div class="auth-benefit">
          <span class="auth-benefit-icon" aria-hidden="true">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10"/>
              <path d="m9 12 2 2 4-4"/>
            </svg>
          </span>
          <span>
            <strong>Perfil resuelto en servidor</strong>
            <small>Tu rol de consulta o administración proviene únicamente del registro autorizado en el servidor.</small>
          </span>
        </div>

        <div class="auth-benefit">
          <span class="auth-benefit-icon auth-benefit-icon-2" aria-hidden="true">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>
              <circle cx="9" cy="7" r="4"/>
              <line x1="19" y1="8" x2="19" y2="14"/>
              <line x1="22" y1="11" x2="16" y2="11"/>
            </svg>
          </span>
          <span>
            <strong>Alta controlada de cuentas</strong>
            <small>Las cuentas se provisionan de forma controlada; no hay autorregistro público ni selección manual de rol.</small>
          </span>
        </div>

        <div class="auth-benefit">
          <span class="auth-benefit-icon auth-benefit-icon-3" aria-hidden="true">
            <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
              <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
              <polyline points="14 2 14 8 20 8"/>
              <line x1="16" y1="13" x2="8" y2="13"/>
              <line x1="16" y1="17" x2="8" y2="17"/>
            </svg>
          </span>
          <span>
            <strong>Evidencia y límites visibles</strong>
            <small>Cero es un valor válido y los datos no disponibles se muestran explícitos con su fuente y periodo.</small>
          </span>
        </div>
      </div>
    </section>

    <section class="auth-card" aria-labelledby="auth-card-title">
      <div class="auth-card-brand">
        @include('partials.brand', ['brandLight' => false, 'brandHref' => route('inicio')])
      </div>

      <span class="auth-accent" aria-hidden="true"></span>
      <h2 id="auth-card-title" data-auth-heading>Iniciar sesión</h2>
      <p class="auth-card-lead" data-auth-lead>
        Ingresa con tu cuenta autorizada para validar tu identidad y consultar tu perfil.
      </p>

      <noscript>
        @include('partials.notice', [
          'tone' => 'warning',
          'message' => '<strong>JavaScript requerido para el acceso:</strong> por seguridad, los campos permanecen deshabilitados cuando JavaScript no está activo para evitar envíos inseguros de credenciales.'
        ])
      </noscript>

      @if(! $firebaseConfigurado)
        @include('partials.notice', [
          'tone' => 'warning',
          'message' => '<strong>Acceso no configurado en este entorno:</strong> faltan las variables públicas del proveedor de identidad. No se simula una sesión ni un inicio de sesión local.'
        ])
      @endif

      <div class="auth-feedback" data-auth-status role="status" aria-live="polite" hidden></div>
      <div class="auth-error" data-auth-error role="alert" aria-live="assertive" hidden></div>

      {{-- PANEL DE SESIÓN VERIFICADA EN SERVIDOR --}}
      <div class="auth-signed-in" data-auth-session hidden>
        <div class="auth-profile-box">
          <div class="auth-profile-row">
            <span>Nombre</span>
            <strong data-profile-nombre>—</strong>
          </div>
          <div class="auth-profile-row">
            <span>Correo</span>
            <strong data-profile-correo>—</strong>
          </div>
          <div class="auth-profile-row">
            <span>Rol verificado en servidor</span>
            <span class="status-pill" data-profile-rol>—</span>
          </div>
        </div>
        <a class="button button-primary" href="{{ route('consulta') }}">Ir a estructura de consulta</a>
        <button type="button" class="button button-outline" data-auth-signout>Cerrar sesión</button>
      </div>

      {{-- PANEL DE VERIFICACIÓN DE CORREO: el servidor rechaza todo token sin email_verified === true --}}
      <div class="auth-signed-in" data-auth-verify hidden>
        @include('partials.notice', [
          'tone' => 'warning',
          'message' => '<strong>Verifica tu correo electrónico:</strong> enviamos un enlace de verificación a la dirección indicada abajo. Hasta confirmarla no podrás consultar el sistema; esto aplica también a cuentas ya existentes.'
        ])
        <div class="auth-profile-box">
          <div class="auth-profile-row">
            <span>Correo pendiente</span>
            <strong data-verify-email>—</strong>
          </div>
        </div>
        <button type="button" class="button button-primary" data-verify-check>Ya verifiqué mi correo</button>
        <button type="button" class="button button-outline" data-verify-resend>Reenviar correo de verificación</button>
        <button type="button" class="button button-outline" data-verify-signout>Cerrar sesión</button>
      </div>

      {{-- PANEL DE CUENTA AUTENTICADA PERO NO AUTORIZADA (403) --}}
      <div class="auth-signed-in" data-auth-forbidden hidden>
        @include('partials.notice', [
          'tone' => 'warning',
          'message' => '<strong>Cuenta sin autorización en el sistema:</strong> tu identidad fue verificada, pero no cuenta con registro activo en Consulta Territorial.'
        ])
        <button type="button" class="button button-outline" data-auth-signout-forbidden>Cerrar sesión</button>
      </div>

      {{-- FORMULARIO FAIL-CLOSED: sin atributos name, method="post" explícito y controles deshabilitados
           en SSR hasta que el SDK cliente de identidad se inicialice correctamente. --}}
      <form class="auth-form" method="post" action="{{ route('acceso') }}" data-auth-form novalidate>
        <div class="auth-field">
          <label for="acceso-email">Correo electrónico</label>
          <div class="auth-input-wrap">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <rect width="20" height="16" x="2" y="4" rx="2"/>
              <path d="m22 7-8.97 5.7a1.94 1.94 0 0 1-2.06 0L2 7"/>
            </svg>
            <input
              id="acceso-email"
              type="email"
              autocomplete="username"
              placeholder="correo@ejemplo.org"
              required
              disabled
              aria-disabled="true"
            >
          </div>
        </div>

        <div class="auth-field" data-password-group>
          <label for="acceso-password">Contraseña</label>
          <div class="auth-input-wrap">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <rect width="18" height="11" x="3" y="11" rx="2" ry="2"/>
              <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
            </svg>
            <input
              id="acceso-password"
              type="password"
              autocomplete="current-password"
              placeholder="Ingresa tu contraseña"
              required
              disabled
              aria-disabled="true"
            >
            <button
              type="button"
              class="auth-reveal"
              data-toggle-password
              aria-label="Mostrar contraseña"
              aria-pressed="false"
              disabled
              aria-disabled="true"
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                <path d="M2 12s3-7 10-7 10 7 10 7-3 7-10 7-10-7-10-7Z"/>
                <circle cx="12" cy="12" r="3"/>
              </svg>
            </button>
          </div>
        </div>

        <div class="auth-field" data-confirm-group hidden>
          <label for="acceso-password-confirm">Confirma la contraseña</label>
          <div class="auth-input-wrap">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <rect width="18" height="11" x="3" y="11" rx="2" ry="2"/>
              <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
            </svg>
            <input
              id="acceso-password-confirm"
              type="password"
              autocomplete="new-password"
              placeholder="Repite la contraseña"
              disabled
              aria-disabled="true"
            >
          </div>
        </div>

        <div class="auth-options" data-login-options>
          <label class="auth-check">
            <input
              id="acceso-persist-session"
              type="checkbox"
              checked
              disabled
              aria-disabled="true"
            >
            <span>Mantener sesión solo en esta pestaña</span>
          </label>
          <button
            type="button"
            class="auth-text-link"
            data-toggle-reset
            disabled
            aria-disabled="true"
          >
            ¿Olvidaste tu contraseña?
          </button>
        </div>

        <button
          type="submit"
          class="button auth-submit"
          data-auth-submit
          disabled
          aria-disabled="true"
        >
          Iniciar sesión
        </button>

        <button type="button" class="auth-back" data-cancel-reset hidden>
          ← Volver a iniciar sesión
        </button>

        @if($registroPublico)
          <button type="button" class="auth-text-link" data-toggle-register disabled aria-disabled="true">
            ¿No tienes cuenta? Crear cuenta de consulta
          </button>
        @endif
      </form>

      <div class="auth-disclaimer">
        <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <circle cx="12" cy="12" r="10"/>
          <line x1="12" y1="16" x2="12" y2="12"/>
          <line x1="12" y1="8" x2="12.01" y2="8"/>
        </svg>
        @if($registroPublico)
          <span>Las cuentas nuevas se crean con rol de consulta y requieren verificar el correo. El rol lo asigna el servidor; no se elige desde el navegador.</span>
        @else
          <span>Las cuentas se asignan de forma controlada. No existe registro público ni selección de rol desde el navegador.</span>
        @endif
      </div>
    </section>
  </div>
</main>
@endsection

@section('scripts')
  <script type="module" src="{{ asset('js/acceso.js') }}"></script>
@endsection
