# Colección Postman · Consulta Territorial API v1

Archivos: [`consulta-territorial.postman_collection.json`](consulta-territorial.postman_collection.json) (colección v2.1, 38 peticiones), [`consulta-territorial-local.postman_environment.json`](consulta-territorial-local.postman_environment.json) (entorno plantilla) y [`ejemplos/`](ejemplos/importacion-ficticia-valida.csv) (CSV ficticios). Se **generan** desde el contrato real con `python -I scripts/generar_postman.py` (rutas, métodos y cobertura salen de [`openapi-v1.yaml`](../contratos/openapi-v1.yaml); cubre las 22 operaciones). No edite el JSON a mano: modifique el generador y regenere (`--comprobar` lo verifica; la prueba `tests/backend/test_postman_t15.py` también).

## Estado de la validación (léase antes de confiar en la colección)

| Comprobado | No comprobado |
|---|---|
| Estructura, cobertura del OpenAPI, ausencia de secretos y compuerta de escrituras (pruebas automáticas) | **Importación en la interfaz gráfica de Postman** |
| Las 38 peticiones ejecutadas con un **ejecutor mínimo propio** (`tests/postman/ejecutar_coleccion.py`, biblioteca estándar) contra la API local con tokens Firebase **simulados** y PostgreSQL 17 desechable: 19 de lectura/errores sin escrituras (las otras 19 omitidas) y las 38 con `--escrituras` | **Newman** (no estaba instalado y no se descargó): el comando de abajo no se ejecutó. Los `pm.test` de Postman no se ejecutaron: el ejecutor emula solo el estado HTTP esperado y `Content-Type`/JSON/`%PDF-` |
| La base desechable queda como estaba tras el flujo de escrituras (20 localidades, 3 indicadores, 2 fuentes, 60 observaciones) | **Firebase real**: todos los tokens son simulados; nada se probó con el proyecto `consulta-territorial-topweb` ni contra un entorno desplegado |

## Variables (entorno)

| Variable | Valor inicial | Uso |
|---|---|---|
| `base_url` | `http://127.0.0.1:8018/api/v1` | API local |
| `token_consulta`, `token_administrador` | **vacías** (tipo secreto) | Péguelos usted: ID tokens de **su** proyecto Firebase de desarrollo o tokens simulados de un ensayo local. No los guarde en Git ni exporte el entorno con valores |
| `permitir_escrituras` | `false` | Compuerta: con `false` las peticiones de las carpetas 03 y 04 se **omiten** |
| `cvegeo_a`, `cvegeo_b`, `periodo` | `110070001`, `110070143`, `2020` | Localidades y periodo del dataset T02 |

Cada petición usa `Authorization: Bearer {{token_…}}` (Bearer explícito; sin cookies). Las carpetas 00 y varias de 05 se ejecutan sin token a propósito.

## Carpetas

1. **00 Estado**: `health` y `ready` (públicos; `ready` da 200 o 503 según la configuración).
2. **01 Lectura** y **02 Fichas PDF**: solo `GET`, con token de consulta o administrador.
3. **03 Administración** y **04 Importación CSV**: escrituras con datos **ficticios** (`FUENTE_FICTICIA`, `IND_FICTICIO`, localidad `110079003`): crean, cambian, rechazan duplicados, importan un CSV válido y uno inválido, y terminan **borrando lo que crearon**. Protegidas por `permitir_escrituras`; úsense solo con una base **desechable** (nunca una base con datos que importen). Cada carpeta depende del orden de las peticiones: ejecútela completa, en orden.
4. **05 Errores esperados**: 401 (`AUTH_REQUIRED` sin cabecera, `AUTH_INVALID`), 403 (rol consulta en `/admin`), 404, 422, 400 (`INVALID_COMPARISON`) y 415. Ninguna escribe datos: el rol consulta recibe 403 antes de cualquier efecto y el cuerpo inválido se rechaza.

Orden de errores de autenticación: sin cabecera `Authorization` → 401 `AUTH_REQUIRED` aunque el servidor no tenga `FIREBASE_PROJECT_ID`; con un Bearer y sin `FIREBASE_PROJECT_ID` → 503 `AUTH_UNAVAILABLE`.

## Uso en Postman o Newman (no probado aquí)

1. Importe la colección y el entorno; seleccione el entorno y pegue sus tokens.
2. Para las escrituras, ponga `permitir_escrituras` en `true` **solo** con una base desechable. La compuerta usa `pm.execution.skipRequest()` (Postman reciente; en versiones antiguas no omite y las escrituras se ejecutarían: compruebe su versión o borre las carpetas 03/04).
3. Los adjuntos CSV se resuelven con rutas relativas (`ejemplos/…`): en Postman fije la carpeta de trabajo en `docs/postman`; con Newman: `newman run consulta-territorial.postman_collection.json -e consulta-territorial-local.postman_environment.json --working-dir docs/postman --env-var token_consulta=… ` (comando sin ejecutar).

## Reproducir la validación local

```bash
PY=.venv/bin/python tests/postman/ejecutar.sh [directorio_base]   # Docker + PostgreSQL 17 desechable; escribe en una subcarpeta nueva
TOPWEB_PRUEBAS_DOCKER=1 python -m pytest tests/backend/test_postman_t15.py   # incluye la ejecución real
```

El script crea una base nueva, aplica la migración, carga el dataset T02, arranca la API real con Firebase simulado, escribe los tokens (0600) en la subcarpeta nueva y los borra al terminar. Rechaza bases o URL no locales.

## Hallazgo de contrato

En `openapi-v1.yaml` el esquema `Fuente` declara `fecha_consulta` como nullable, pero `POST /admin/fuentes` la exige (fecha válida; con `null` responde 422). La colección usa una fecha ficticia. Documentado, no corregido: cambiar el contrato requiere revisión del equipo.
