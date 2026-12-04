# Validación hospedada del rol consulta

Fecha: 3 de diciembre de 2026 (hora local). Entorno: https://consulta-territorial-laravel-aislado.shinra3245.workers.dev/ . Versión del despliegue identificada previamente: `1aa5f1a`; no se verificó de nuevo el SHA en el panel durante este recorrido. No confundir con el `main` documental posterior.

Una persona ingresó directamente sus credenciales en la pestaña de Orca. El coordinador utilizó la sesión existente para las siguientes comprobaciones sin extraer ni registrar contraseña, UID o token.

| Comprobación | Resultado observado |
|---|---|
| Perfil e identidad | Pantalla de acceso autenticada; rol `consulta` visible y verificado por servidor. |
| Catálogo y mapa | 20 localidades y 20 puntos con coordenadas. |
| Detalle por clic en marcador | Celaya `110070001`, periodo 2020; POBTOT 378143, VIVPAR_HAB 102775 y VPH_C_ELEC 107992. Unidad, universo y fuente visibles. |
| Comparación | Celaya y Gasca `110070102`; tres indicadores, unidades/universos y fuentes. Gasca: 2254, 493 y 488 respectivamente. |
| PDF individual | Clic UI ejecutado; comprobación adicional con el cliente real `apiFetchPdf`: 200 y Blob de 27458 bytes, firma PDF validada por el cliente. |
| PDF comparativo | Clic UI ejecutado; comprobación adicional del endpoint con `localidad_a`, `localidad_b` y periodo: 200 y Blob de 28197 bytes, firma validada. |
| Denegación administrativa | Cliente real `apiRequestJson`, POST `/api/v1/admin/fuentes` con objeto vacío: 403 `FORBIDDEN`. Sin operación válida de escritura. No se compararon conteos de BD en esta prueba. |
| Ancho de 360 px | `documentElement.scrollWidth=360`, `innerWidth=360`; sin desbordamiento global. Tablas de 569 y 346 px en contenedores de 300 px: requieren desplazamiento interno. |
| Logout | Clic en cerrar sesión; catálogo/detalle/comparación se limpian y los valores anteriores dejan de mostrarse. |
| Perfil sin token | GET `/api/v1/perfil` devuelve 401 después del cierre de sesión. |

Durante una comprobación adicional se envió por error una URL de PDF comparativo con parámetros `a`/`b`; devolvió 422. Al usar los parámetros documentados `localidad_a`/`localidad_b`, respondió 200. No se atribuye ese rechazo a un defecto del producto.

## Límites y pendientes

- Un usuario humano inició sesión; no constituye la aceptación por dos usuarios exigida en la propuesta ni demuestra su comprensión de periodo y fuente.
- Se activaron los botones de descarga y se validaron respuestas PDF mediante el cliente real; no se confirmó archivo guardado en disco ni se revisó visualmente el contenido descargado en este recorrido.
- No se probó administrador real, edición, eliminación ni CSV autorizado.
- Los indicadores observados estaban disponibles; falta un escenario explícito de dato faltante sin modificar arbitrariamente T02.
- No se midió rendimiento de 20 usuarios, no se verificó persistencia mediante reinicio durante este recorrido ni se evaluó lector de pantalla.
- La medición de 360 px es estructural; no sustituye revisión visual completa ni prueba humana móvil.
