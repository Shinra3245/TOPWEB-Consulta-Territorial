<!doctype html>
<html lang="{{ str_replace('_', '-', app()->getLocale()) }}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="theme-color" content="#092a49">
  <meta name="description" content="@yield('meta_description', 'Consulta Territorial: consulta y comparación demográfica y habitacional documentada de 20 localidades de Celaya (ITER 2020).')">
  <title>@yield('titulo', config('app.name', 'Consulta Territorial'))</title>
  <link rel="icon" type="image/svg+xml" href="{{ asset('favicon.svg') }}">
  <link rel="stylesheet" href="{{ asset('css/atlas-blade.css') }}">
  @yield('head_extra')
</head>
<body>
  <a class="skip-link" href="#main-content">Saltar al contenido principal</a>

  @include('partials.header', [
    'headerContext' => trim($__env->yieldContent('header_context', 'landing')),
  ])

  @yield('contenido')

  @if(trim($__env->yieldContent('mostrar_pie', '1')) !== '0')
    @include('partials.footer')
  @endif

  <script src="{{ asset('js/atlas-blade.js') }}" defer></script>
  @yield('scripts')
</body>
</html>
