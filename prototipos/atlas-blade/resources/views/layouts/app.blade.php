<!doctype html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="theme-color" content="#092a49">
  <meta name="description" content="@yield('meta_description', 'Consulta Territorial: consulta y comparación demográfica y habitacional documentada de 20 localidades de Celaya (ITER 2020).')">
  <title>@yield('title', 'Consulta Territorial · Celaya (ITER 2020)')</title>
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 40 40'%3E%3Crect width='40' height='40' rx='9' fill='%23092a49'/%3E%3Cpath d='M20 8L31 29H9L20 8Z' fill='none' stroke='%23ffffff' stroke-width='2.6' stroke-linejoin='round'/%3E%3Cpath d='M20 15L26 26.5H14L20 15Z' fill='none' stroke='%231fd2ea' stroke-width='2.2' stroke-linejoin='round'/%3E%3C/svg%3E">
  <link rel="stylesheet" href="{{ $assetBase ?? '' }}/css/atlas-blade.css">
</head>
<body>
  <a class="skip-link" href="#main-content">Saltar al contenido principal</a>

  @include('partials.header')

  @yield('content')

  @if(($showFooter ?? true) === true)
    @include('partials.footer')
  @endif

  <script src="{{ $assetBase ?? '' }}/js/atlas-blade.js" defer></script>
</body>
</html>
