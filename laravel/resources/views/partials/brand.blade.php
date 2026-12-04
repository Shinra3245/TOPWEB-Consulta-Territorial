@php
  $brandHref = $brandHref ?? route('inicio');
  $brandLight = $brandLight ?? false;
@endphp
<a class="brand {{ $brandLight ? 'brand-light' : '' }}" href="{{ $brandHref }}" aria-label="{{ config('app.name', 'Consulta Territorial') }} — Ir al inicio">
  <svg class="brand-mark" viewBox="0 0 40 40" fill="none" aria-hidden="true">
    <rect x="2" y="2" width="36" height="36" rx="9" fill="#eaf6fa" stroke="#b9deea" stroke-width="1.5"/>
    <path d="M20 8L31 29H9L20 8Z" stroke="#092a49" stroke-width="2.4" stroke-linejoin="round"/>
    <path d="M20 15L26 26.5H14L20 15Z" stroke="#079baa" stroke-width="2.2" stroke-linejoin="round"/>
    <circle cx="20" cy="23" r="2.2" fill="#092a49"/>
  </svg>
  <span class="brand-copy">
    <span class="brand-name">{{ config('app.name', 'Consulta Territorial') }}</span>
    <span class="brand-tagline">Celaya · ITER 2020</span>
  </span>
</a>
