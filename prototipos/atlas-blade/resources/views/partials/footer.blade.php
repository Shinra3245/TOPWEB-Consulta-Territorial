@php
  $inicioUrl = $routes['inicio'] ?? '/';
  $consultaUrl = $routes['consulta'] ?? '/consulta';
@endphp
<footer class="site-footer container">
  <div class="site-footer-brand">
    @include('partials.brand', ['brandLight' => false, 'brandHref' => $inicioUrl])
    <small>Proyecto académico TOPWEB · Municipio de Celaya (11007) · 20 localidades · ITER 2020</small>
  </div>
  <nav aria-label="Navegación de pie de página">
    <a href="{{ $inicioUrl }}#capacidades">Capacidades</a>
    <a href="{{ $inicioUrl }}#como-funciona">Cómo funciona</a>
    <a href="{{ $inicioUrl }}#alcance">Alcance y límites</a>
    <a href="{{ $consultaUrl }}">Estructura de consulta</a>
  </nav>
  <p class="attribution-note">
    <strong>Procedencia y atribución:</strong> Estructura visual, tokens y composición derivados selectivamente de
    <a href="https://github.com/Shinra3245/ATLAS" target="_blank" rel="noopener noreferrer">ATLAS</a>
    (revisión <code>9047da8dc27a5753235cb2e717cd45a8fc2182a2</code>), con reutilización académica autorizada.
    Este prototipo independiente en Blade/CSS no copia credenciales, fotografías, servicios, motor territorial ni datos de ATLAS,
    y no está conectado a Firebase, Supabase ni PostgreSQL.
  </p>
</footer>
