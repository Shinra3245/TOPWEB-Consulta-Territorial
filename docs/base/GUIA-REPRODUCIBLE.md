# Guía reproducible: instalación, desarrollo, consulta, administración CSV, datos y fichas

Estado: 3 de diciembre de 2026 (T14), sobre `main` `f134f2c`. Es una guía técnica del repositorio. **No** es el manual de usuario final ni acredita despliegue.

## Qué se puede reproducir y qué no

| Se puede reproducir desde un clon limpio | No está probado y esta guía no lo cubre |
|---|---|
| Instalar backend y frontend, correr pruebas y compilar | Inicio de sesión con el proyecto Firebase real `consulta-territorial-topweb` (no hay variables `VITE_FIREBASE_*` en el repositorio) |
| Validar el dataset T02 sin base de datos | Usuarios humanos usando la interfaz; recorrido de usabilidad con dos personas |
| Probar con PostgreSQL desechable y **tokens simulados**: consulta, comparación, fichas PDF, administración, importación CSV | Despliegue, HTTPS, dominio, monitoreo; respaldo/restauración **operativos** de un entorno real |
| Ensayo de carga y respaldo/restauración sobre contenedores desechables ([ENSAYO-T13](ENSAYO-T13.md)) | Aceptación docente; entrevista o respaldo profesional (no hubo; existe solo el expediente documental de [docs/justificacion](../justificacion/README.md)); aceptación del equipo de las reglas CSV |

No hay credenciales, URL pública ni cuentas en este repositorio, y esta guía no las inventa. Las cuentas reales las crea una persona autorizada ([ENTORNOS](ENTORNOS.md)).

## 1. Requisitos

Node ≥ 22.12, npm, Python ≥ 3.11 (probado con 3.11, 3.12 y 3.14), Git. Para las comprobaciones con PostgreSQL: Docker (imagen `postgres:17-alpine`). Para el ensayo de navegador: Google Chrome.

## 2. Instalación y comprobación sin base de datos

Desde la raíz del clon:

```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -r backend/requirements-dev.txt
PYTHONDONTWRITEBYTECODE=1 python -m pytest -q -p no:cacheprovider tests/backend
python -I scripts/verificar_contrato.py          # contrato OpenAPI vs backend
python -I scripts/verificar_enlaces_docs.py      # enlaces locales de los .md
(cd backend && python -m app.services.carga_dataset --solo-validar)   # CSV T02, sin BD
cd frontend && npm ci && npm test && npm run build
```

Sin `TEST_DATABASE_URL` las pruebas del backend usan SQLite en memoria (simulación) y omiten las que exigen PostgreSQL. Resultados obtenidos en copia limpia: sección «Evidencia de esta guía».

## 3. Base de datos local y datos (PostgreSQL desechable)

Se asume el entorno virtual activado (`source .venv/bin/activate`, sección 2).

Nunca apuntar estos comandos a una base con datos que importen. El cargador rechaza hosts no locales.

```bash
CLAVE="$(python3 -c 'import secrets;print(secrets.token_urlsafe(16))')"
docker run -d --rm --name topweb-pg -e POSTGRES_PASSWORD="$CLAVE" -p 127.0.0.1:55432:5432 postgres:17-alpine
export DATABASE_URL="postgresql://postgres:${CLAVE}@127.0.0.1:55432/postgres"
(cd backend && alembic upgrade head)
(cd backend && python -m app.services.carga_dataset)   # 20 localidades, 3 indicadores, 2 fuentes, 60 observaciones
# al terminar: docker stop topweb-pg
```

El cargador valida todo antes de escribir, es idempotente y no imprime la URL. Los datos vienen de `docs/semana-1/` (CSV documentales T02); el CSV de ocho columnas **solo admite** `estado=DISPONIBLE` (no tiene `nota`). La aceptación del dataset por el equipo sigue abierta.

Para correr las pruebas del backend contra esa base: `TEST_DATABASE_URL="$DATABASE_URL" python -m pytest tests` (**ejecuta `DROP SCHEMA public CASCADE` en esa base** y la recrea con la migración: usar solo una base desechable y vacía).

> Alternativa con contenedores (PostgreSQL, API y frontend; sin instalar Node ni Python): [DOCKER.md](DOCKER.md). Sigue siendo un entorno local, no un despliegue.

## 4. Arranque para desarrollo

```bash
python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8018    # requiere DATABASE_URL y FIREBASE_PROJECT_ID
cd frontend && npm run dev                                                                 # http://127.0.0.1:5188, proxy /api → 8018
```

- Orden de las dependencias (`get_current_user`: primero el Bearer, luego el verificador): **sin cabecera `Authorization` → 401 `AUTH_REQUIRED`**, aunque falte `FIREBASE_PROJECT_ID`; **con un Bearer y sin `FIREBASE_PROJECT_ID` → 503 `AUTH_UNAVAILABLE`**. Ambos son comportamiento esperado, no un fallo (prueba: `tests/backend/test_orden_auth_t14.py`).
- Pruebas que esperan `/ready` = 503: no exportar `FIREBASE_PROJECT_ID` junto con `DATABASE_URL` en el shell que lanza pytest (con ambas y una base migrada `/ready` da 200).
- Sin `VITE_FIREBASE_*` la interfaz avisa que el acceso no está configurado: **no se puede iniciar sesión real desde este repositorio**.
- `GET /api/v1/health` es público y siempre debe dar 200; `/api/v1/ready` da 200 solo con BD migrada y `FIREBASE_PROJECT_ID` definido.

## 5. Probar consulta, administración, CSV y fichas SIN Firebase real

Los usuarios y roles viven en la tabla `usuarios` de PostgreSQL (UID, nombre, correo, rol `consulta`/`administrador`); no hay API para crearlos. Con tokens simulados (RSA generada localmente, sin contactar a Google) hay tres rutas reproducibles:

1. **Pruebas automáticas** (`tests/backend`, ver sección 2 y 3): permisos 401/403, consulta, comparación, PDF, administración, CSV, concurrencia en PostgreSQL.
2. **Módulos reales del frontend contra la API** (`tests/integracion/*.mjs`): `fichas_t08.mjs`, `admin_t11.mjs`, `admin_catalogos_t11b.mjs`. Se ejecutan desde las pruebas pytest de integración (`test_integracion_frontend.py`, con `TEST_DATABASE_URL`) o a mano; cada archivo documenta sus argumentos en la cabecera.
3. **Navegador headless con SDK Firebase simulado**: `tests/navegador/ejecutar.sh` (ver su cabecera; requiere `TOPWEB_AUDIT_DB` de una base desechable migrada, Chrome y `PY`). Informe: [AUDITORIA-T12](AUDITORIA-T12.md).

Los tokens simulados verifican **nuestro** código de verificación de claims y roles; no demuestran compatibilidad con un token real de Firebase.

## 6. Uso por rol (comportamiento implementado)

**Consulta** (`consulta` o `administrador`): catálogo con búsqueda por nombre/clave (`GET /localidades?q=`), mapa de las localidades con coordenadas, detalle por localidad y periodo (`2020`): tres indicadores con valor, unidad, universo, fuente y estado (el cero es valor; los faltantes se muestran explícitos), comparación A/B (A≠B, sin ganador) y descarga de fichas PDF individual o comparativa (la ficha repite la consulta y advertencias; la fecha de emisión es la del servidor, aparte del año de datos).

**Administrador** (`#/admin`): alta, cambio y baja de observaciones, localidades, indicadores y fuentes; la baja de un catálogo referenciado responde 409; las validaciones responden 422 por campo. La interfaz no declara ni deduce el rol: el servidor responde 401/403 y eso se muestra.

**Importación CSV** (`POST /api/v1/admin/importaciones/observaciones`, multipart; `#/admin`): ocho columnas exactas

```text
clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente
110070001,Celaya,POBTOT,2020,persona,378143,DISPONIBLE,INEGI_CENSO_2020
```

Se valida todo el archivo antes de guardar; un error (por fila y campo) o un duplicado deja la base sin escritura parcial. No crea localidades ni fuentes desconocidas. Reglas **provisionales, pendientes de acuerdo del equipo y no aceptadas**: máx. 2 MiB, 20 000 filas, BOM tolerado, 100 errores informados, solo `DISPONIBLE`. Contrato completo: [API-v1](../contratos/API-v1.md), [OpenAPI](../contratos/openapi-v1.yaml).

## 6b. Colección Postman

[docs/postman/README.md](../postman/README.md): colección de solo lectura y colección destructiva aparte (`base_url` vacía y compuerta), generadas desde el OpenAPI, variables vacías. Validadas con Newman 6.2.3 aislado y tokens simulados; no en la GUI de Postman.

## 7. Respaldo, restauración y carga (ensayo, no operación)

`tests/carga/respaldo.sh` y `tests/carga/ejecutar.sh` usan contenedores desechables y escriben en una subcarpeta nueva; procedimiento, resultados y límites en [ENSAYO-T13](ENSAYO-T13.md). **No** hay respaldo ni restauración de un entorno desplegado: no existe tal entorno.

## 8. Antes de abrir un PR

`pytest tests`, `npm test`, `npm run build`, `verificar_contrato.py` y `verificar_enlaces_docs.py` deben pasar; documentar qué se ejecutó, con qué resultado y qué quedó sin probar ([CONTRIBUTING](../../CONTRIBUTING.md)). No subir `.env`, claves, builds ni dependencias.
