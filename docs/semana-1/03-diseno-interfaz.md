# Flujo y bocetos — borrador de Andres

Estado: esquemas iniciales preparados; revisión y ajustes de Andres pendientes. No es frontend implementado, un prototipo funcional ni una captura del ATLAS original. Las etiquetas `[dato]` son marcadores, no resultados.

## Flujo principal

```mermaid
flowchart LR
  A[Acceso por sesión] --> B[Catálogo y mapa]
  B --> C[Detalle de localidad A]
  C --> D[Seleccionar localidad B]
  D --> E[Comparación A/B]
  C --> F[Ficha individual]
  E --> G[Ficha comparativa]
  A --> H[Administración: solo rol administrador]
```

## Bocetos iniciales

### Catálogo y mapa

![Catálogo y mapa](bocetos/01-catalogo.svg)

Buscar por nombre; seleccionar en lista o mapa; mantener acceso al detalle. El mapa representa puntos de localidades.

### Detalle

![Detalle de localidad](bocetos/02-detalle.svg)

Nombre y clave de localidad; tres indicadores; unidad, periodo, fuente y estado. Acciones para comparar y obtener ficha.

### Comparación

![Comparación A/B](bocetos/03-comparacion.svg)

Dos localidades distintas; filas equivalentes; periodos visibles y advertencias de faltantes. No asignar semáforos de riesgo ni un ganador.

### Administración

![Administración](bocetos/04-administracion.svg)

Catálogos, fuentes y carga de CSV. Mostrar validaciones y errores; el diseño del botón no sustituye la autorización en servidor.

## Revisión de Andres

- [ ] Confirmar el recorrido con Omar y Jesus usando un caso hipotético, sin atribuirlo a una entrevista real.
- [ ] Señalar cómo mostrar fuentes, periodos y faltantes en computadora y a 360 px.
- [ ] Definir el contenido de la ficha con Jesus y Omar.
- [ ] Registrar observaciones de diseño y PR. La prueba con dos usuarios reales corresponde a una etapa posterior, todavía pendiente.
