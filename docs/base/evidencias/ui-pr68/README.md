# Evidencia PR #68 — mapa, foco, tablas y cabecera de /consulta

**Entorno de las capturas 01–12: SIMULADO.** Blade, CSS y JS reales de Laravel
(`php artisan serve`) detrás de `laravel/tests/ui-simulado/servidor-simulado.mjs`, que
sustituye el SDK de Firebase Auth y `/api/v1/*` por dobles con datos públicos de
`docs/semana-1`. La CSP real se conserva. No hay cuentas, correos, tokens ni datos de producción.
Las escrituras admin devuelven 403 en el arnés. **No prueba el rol administrador real.**

`00-antes-produccion-*.png`: producción antes del cambio (sesión real de rol consulta,
1334×947): contenedor Leaflet de 3481 px, columna Unidad/Universo de ~118 px.

## Reproducir
```sh
cd laravel && cp .env.example .env && php artisan key:generate
# añadir FIREBASE_API_KEY/AUTH_DOMAIN/PROJECT_ID/APP_ID con valores ficticios y APP_URL=http://127.0.0.1:8011
php artisan serve --port=8010 &
node tests/ui-simulado/servidor-simulado.mjs
# abrir http://127.0.0.1:8011/consulta?rol=consulta  (rol=administrador | rol=ninguno)
```

## Resultados (viewport 1334×947 salvo indicación)
| Paso | Esperado | Observado |
|---|---|---|
| Carga con sesión | 20 ítems, 20 marcadores, mapa con alto de ventana, sin "Iniciar sesión" en cabecera | 20/20, mapa 762 px, enlace oculto |
| Clic en lista (Juan Martín) | Centra y zoom ≥13, etiqueta visible | desplazamiento al centro [0,0], zoom 13, etiqueta fija |
| Clic real de ratón en marcador | Selecciona, centra, etiqueta persiste al salir el puntero | La Luz, [-1,0], etiqueta visible |
| Resize 1100×800 | Mapa se reajusta y mantiene centro | 615 px de alto, [-1,0] |
| Comparar sin B | Error de validación | "Selecciona dos localidades válidas…" |
| Elegir B | Error se limpia | sin error |
| Comparar A/B | Tabla de 3 filas sin desborde de página | 3 filas, 552/554 px |
| Detalle largo | Columna 2 ≥14rem; desplazamiento horizontal sólo dentro de la tabla | 224 px; página sin desborde |
| Nombre con `<img onerror>` | Se pinta como texto | 0 `<img>` en lista/tooltip/opciones |
| Cerrar sesión | Datos limpios, vuelve "Iniciar sesión" | 0 ítems, 0 marcadores, enlace visible |
| Admin (simulado) pestañas | Tablas sin desborde | localidades/indicadores/fuentes 1171/1173 px |
| Admin con rol consulta | 403 sin datos | "Acceso denegado (403)…", 0 tablas |
