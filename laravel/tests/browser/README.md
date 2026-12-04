# Regresiones de Consulta Territorial en navegador

Estas pruebas levantan Laravel y `tests/ui-simulado/servidor-simulado.mjs` en puertos locales, con Firebase/API falsos y respuesta retrasada para reproducir carreras. No usan cuentas, tokens, servicios ni escrituras reales.

```sh
npm ci
npx playwright install chromium-headless-shell
npm test
```

La suite cubre periodos vacío, decimal y fuera de rango; invalidación de solicitudes atrasadas de detalle, comparación y PDF; recuperación al confirmar un periodo válido; y selección de marcadores con Enter/Space y nombre hostil escapado como texto.
