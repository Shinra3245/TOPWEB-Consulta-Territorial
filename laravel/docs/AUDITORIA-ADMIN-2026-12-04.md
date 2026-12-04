# Auditoría del rol administrador — 2026-12-04

Informe sanitizado: no contiene credenciales, tokens, tráfico de red crudo ni datos de identidad. Las capturas solo muestran el rol («administrador») y datos ficticios.
**Este informe no declara la aceptación por dos usuarios**; esa validación humana sigue pendiente.

## Alcance y versiones
| Etapa | Versión | Resultado |
|---|---|---|
| Auditoría inicial | main `1d305a5` (activos JS desplegados idénticos) | 2 hallazgos medios y 9 bajos o informativos |
| Corrección | PR #72 → main `f3b2981` | integrado |
| Consulta (periodo y teclado) | PR #71 → main `0c7d2a1` | integrado |
| Revalidación en vivo | **desplegado = `f3b2981`** (`administracion.js`, `admin-entrada.js` y `firebase-sesion.js` idénticos a main; `consulta.js` idéntico a `f3b2981`, **todavía sin #71**) | ver abajo |

Entorno: sitio hospedado aislado, con una sesión de administrador ya abierta en el navegador de Orca. Las escrituras se hicieron solo sobre fixtures exclusivos y no se editó ningún registro original.

## Hallazgos y estado
| ID | Sev. | Hallazgo (auditoría inicial) | Estado tras #72 | Evidencia de la revalidación en vivo |
|---|---|---|---|---|
| H1 | Media | El PATCH de localidad con coordenadas vacías las borraba sin aviso | **Resuelto** | Un PATCH con solo el nombre conservó «20.1234567, -100.5». El borrado exige casilla + confirmación: Cancelar no cambió nada y Confirmar dejó «Sin coordenadas». Se restauraron después |
| H2 | Media | Un valor > 2^53 se guardaba redondeado (en el cliente con `parseInt` y en el PDF con `number_format`) | **Resuelto** | Por la UI, `9223372036854775807` y `9007199254740993` (este último cambiado por PATCH a `9007199254740995`) quedaron exactos en la respuesta JSON y en el PDF (`9 223 372 036 854 775 807`, `9 007 199 254 740 995`). `…808` se rechaza en el cliente. El navegador usa `context.source` (`PARSE_CON_FUENTE=true`); el respaldo manual está probado en node y en Chrome simulado |
| H3 | Media/Baja | Una clave con `/` se creaba pero no se podía editar ni borrar | **Resuelto** | La UI muestra un mensaje y la API responde 422 a `AUDIT2/…` |
| H4 | Baja | JSON con clave duplicada: gana la última | **Documentado** (sin cambio) | `docs/API-ADMIN.md`, prueba `AdminIntegridadTest` |
| H5 | Baja | `enlace` sin validar (`javascript:`) | **Resuelto** | La UI muestra un mensaje y la API responde 422; `https://` se acepta |
| H6 | Baja | `maxlength` distinto del servidor | **Resuelto** | municipio `maxlength=100`, sin valor precargado |
| H7 | Baja | Mensajes previos que quedaban visibles | **Resuelto** | Verificado en el arnés local; en vivo, los mensajes se limpiaron entre casos |
| H8 | Baja | Confirmación: Esc, foco y `aria-modal`; pestañas sin flechas | **Resuelto** | Verificado en el arnés local con teclado real; el HTML desplegado incluye `aria-modal="true"` |
| H9 | Baja | Mensajes de error engañosos con coordenadas | **Resuelto** (validación en el cliente con mensajes específicos) | Pruebas node |
| H10 | Info | Un indicador de prueba aparece en los PDF comparativos de todas las localidades | **Residual (por diseño)** | Se coordinó con quien verifica consulta para que no tomara el fixture temporal como fallo del PDF |
| H11 | Info | `validation.required` sin traducir en el detalle de consulta | **Residual** | Sin cambios |

## Residuales y pasos humanos
- **PR #71 sin desplegar:** el `consulta.js` desplegado corresponde a `f3b2981`. La validación de periodo y teclado de #71 en el sitio hospedado depende del despliegue.
- **Vista de consulta con bigint:** una pestaña nueva no hereda la sesión y no se pidieron credenciales. Queda como **paso humano** verificar en `/consulta` que un valor > 2^53 se muestra exacto (cubierto por las pruebas unitarias de `formatValor` y `parseJsonExacto`).
- **Navegadores sin `context.source`** (Safari o Firefox antiguos): el respaldo está probado por simulación; falta comprobarlo en un dispositivo real.
- La primera carga de `/administracion` devolvió un **502 transitorio** en el perfil; al recargar se recuperó (`/salud` y `/salud/bd` respondían 200).
- Las fuentes que ya tenían enlaces no http(s) no se reescriben.
- La aceptación por dos usuarios sigue **pendiente**.

## Fixtures y limpieza (revalidación)
- IDs: localidad ficticia `991251508` («AUDIT2_ABAF34 LOCALIDAD FICTICIA»), indicador `AUDIT2_ABAF34`, fuente `AUDIT2_ABAF34_F`, observaciones de 2020 y 2001 solo en esa localidad.
- Se borraron en orden FK (observaciones → indicador → fuente → localidad), con respuestas 204, a las 07:45:54Z.
- Después de limpiar, los catálogos no contienen `AUDIT2` ni `991251508`; los periodos 2001 y 2002 dan `PERIODO_NOT_FOUND` en todo el sistema; la localidad responde 404.

| | localidades | indicadores | fuentes | obs. 2020 | huella* |
|---|---|---|---|---|---|
| Antes | 20 | 3 | 2 | 60 | -1571932230 |
| Después | 20 | 3 | 2 | 60 | -1571932230 |

\*Hash de cadena sobre localidades, indicadores, fuentes y las observaciones de 2020 (valor, estado y fuente). Es la misma huella que la de la auditoría inicial. **Residuo = 0.**

Incidente de la auditoría inicial (ya cerrado): un caso de JSON con clave duplicada creó durante unos segundos 1 observación de prueba en `110070001`, periodo 2005. Se borró enseguida (204) y la verificación posterior no encontró residuos.

## Pruebas automáticas (clon limpio del SHA publicado `ab01b8b`, el mismo contenido que se integró en `f3b2981`)
- node: 15/15.
- phpunit con SQLite: 276 pruebas, OK.
- PostgreSQL 17 desechable: 276 pruebas, OK (5 omitidas).
- Arnés de registro: todos los casos pasan.
- pint: sin errores en los archivos del PR.
- GitGuardian: pass.

## Evidencias
- `evidencias/auditoria-admin/ficha-bigint-max-fixture.png`: PDF de la localidad ficticia con `9 223 372 036 854 775 807`.
- `evidencias/auditoria-admin/pre-confirmacion-borrado.png`: auditoría inicial (mensaje previo visible junto a la confirmación, foco en el botón destructivo).
- `evidencias/auditoria-admin/post-localidades-patch-simulado.png`: formulario corregido (casilla de borrado explícito; arnés local).
