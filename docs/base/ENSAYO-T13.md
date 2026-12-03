# Ensayo de carga y respaldo/restauración (T12/T13, 3 de diciembre de 2026)

**Qué es y qué no es.** Un ensayo reproducible en una sola máquina de desarrollo, con PostgreSQL desechable, tokens Firebase **simulados** y
el dataset T02 real (20 localidades, 3 indicadores, 60 observaciones, 2 fuentes). **No acredita producción, ni Firebase real, ni usuarios
humanos**: no hay red, TLS, proxy, balanceador, múltiples procesos ni carga de un navegador real. Los números son de este equipo y de
esta carga; no se pueden extrapolar a otro entorno.

## Identificación de las mediciones

Las cifras de carga se midieron el 2026-12-03 (07:09 UTC) sobre la base `ae54cbb` con la **primera versión** de los scripts (sin confirmar en git en ese
momento) y **no se repitieron** después de endurecer los scripts en T13b; el respaldo/restauración sí se repitió con los scripts endurecidos
(commit `46645ce`). Detalle y condiciones: `docs/base/evidencias/t13/LEEME.md`.

## Entorno (real, de `docs/base/evidencias/t13/carga/entorno.json`)

AMD Ryzen 5 5625U (12 hilos), 15 GB, Linux 7.3.6 (Fedora 44), Python 3.14.10, FastAPI 0.142.1, uvicorn 0.54.0, SQLAlchemy 2.1.9, psycopg 3.3.9,
PostgreSQL 17.12 en contenedor (loopback). API: **un** proceso uvicorn (sin `--workers`), pool SQLAlchemy `pool_size=10, max_overflow=20`.
El cliente de carga, la API y PostgreSQL comparten la máquina (se disputan CPU). Commit probado: `ae54cbb`.

## Carga: 20 usuarios concurrentes

`tests/carga/ejecutar.sh` (ver su cabecera): contenedor PostgreSQL nuevo con clave aleatoria, migración, dataset T02, 20 usuarios `consulta`
con tokens simulados distintos, 5 s de calentamiento y luego fases separadas de 30 s con 20 usuarios (hilos con conexión persistente y
**ciclo cerrado sin pausa**: cada usuario lanza la siguiente solicitud al recibir la respuesta, el peor caso de saturación). Cada respuesta se valida
(200 y JSON, o 200 y firma `%PDF-`); un error cuenta como fallo y no entra en las latencias. Percentiles por rango más cercano (nearest-rank).

| Fase (solo esa operación) | Solicitudes | Errores | Solic./s | p50 ms | **p95 ms** | p99 ms | máx ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Catálogo `GET /localidades` | 5 179 | 0 | 172,4 | 114,5 | **146,0** | 169,3 | 217,0 |
| Detalle `GET /localidades/{cvegeo}?periodo=2020` | 4 393 | 0 | 146,1 | 135,2 | **172,8** | 195,2 | 245,7 |
| Comparación `GET /comparaciones` | 3 606 | 0 | 119,9 | 165,4 | **210,7** | 231,0 | 294,1 |
| PDF de detalle | 1 299 | 0 | 43,0 | 472,0 | **592,0** | 653,1 | 755,0 |
| PDF de comparación | 1 219 | 0 | 40,0 | 502,9 | **655,9** | 712,1 | 781,1 |

Fase mixta (60 s, 20 usuarios; 20 % catálogo, 45 % detalle, 25 % comparación, 6 % PDF detalle, 4 % PDF comparación), p95 por operación:
**sin pausa** (saturada) catálogo 210,3 ms, detalle 229,1, comparación 261,1, PDF detalle 261,5, PDF comparación 278,5, 0 errores;
**con pausa de 1 a 3 s** entre solicitudes (lectura humana simulada, 62,6 s) catálogo 16,1, detalle 21,3, comparación 20,3, PDF detalle 36,0,
PDF comparación 36,2 ms, 0 errores (p99 de 159 a 211 ms en catálogo, detalle y comparación: unas pocas solicitudes lentas; causa **no investigada**).
Con muy pocas muestras (17 y 32 PDF) el p95 es casi el máximo.

Lectura honesta: con 20 usuarios que no se detienen, un solo proceso se satura (la capacidad medida es de unos 170 solic./s de catálogo y
unos 40 PDF/s) y las latencias son sobre todo cola; con ritmo humano la respuesta es de decenas de ms. Los PDF cuestan unas 4 veces más que
una consulta JSON. No se probó más de 20 usuarios, otro número de procesos ni carga prolongada (minutos, no horas: no se vigiló memoria ni
fugas), ni solicitudes de escritura/administración bajo carga.

## Respaldo y restauración

`tests/carga/respaldo.sh`: (1) PostgreSQL 17 **origen** desechable, migrado, con el dataset T02 y 2 usuarios; (2) `pg_dump -Fc` (21 609 bytes,
0,15 s); (3) PostgreSQL 17 **destino** distinto e independiente (otro contenedor, puerto y clave) sin migrar, `pg_restore --exit-on-error`
(0,16 s, el esquema viene del respaldo); (4) `tests/carga/verificar_restauracion.py` compara origen y destino.

Resultado (evidencias en `docs/base/evidencias/t13/respaldo/`, hashes recortados a 12 caracteres): **IGUALES**.
- Las 6 tablas (incluida `alembic_version`) tienen las mismas filas y el mismo contenido (hash del texto de todas las filas ordenado).
- Mismas columnas, índices, secuencias (valores) y versión de migración. Las restricciones CHECK se comparan por nombre y validación: `pg_dump` las
  reescribe con otra forma textual equivalente (hallazgo: una comparación literal del texto falla sin que haya diferencia real), y se comprobó que
  **actúan** en la base restaurada (rol inválido, estado inválido, DISPONIBLE sin valor, valor negativo, coordenada fuera de rango, CVEGEO repetida: todas rechazadas).
- 0 observaciones huérfanas y 0 restricciones sin validar.
- La API sobre la base restaurada responde lo mismo que sobre el origen (catálogo, 20 detalles, 19 comparaciones, indicadores, fuentes; el PDF se genera).
- Un alta tras restaurar obtiene un `id` sin colisión (la prueba se revierte).
- **Control negativo**: una copia restaurada a la que se borró una observación es detectada como DIFERENTE.
- El origen no cambió durante el ensayo.

No se probó: restauración en otra versión de PostgreSQL, respaldo continuo/PITR, respaldo de un sistema con carga activa, volúmenes realistas
(60 observaciones), cifrado, retención, destino remoto, tiempo máximo tolerable de recuperación ni el procedimiento operativo humano. El archivo
`.dump` queda en el equipo local y no se versiona. **Nada de esto sustituye un plan de respaldo de producción.**

## Controles de seguridad de los scripts (T13b)

- Ninguna ruta ni valor se interpola dentro de código: los resúmenes se escriben con `escribir_resumen.py` y `ejecutar.sh` pasa todo por `argv`; los heredocs llevan comillas.
  Probado con rutas con espacios, comillas, `$(...)`, comillas invertidas, `;`, saltos de línea y caracteres no ASCII.
- Las URL con clave viajan por entorno (`TOPWEB_VERIF_ORIGEN`/`TOPWEB_VERIF_DESTINO`, `TOPWEB_CARGA_DB`), no por `argv`, y no se imprimen; la clave del contenedor
  pasa por el entorno de `docker` (no aparece en `ps`). Un argumento con `://` se rechaza.
- Antes de enviar tokens o credenciales se exige que la API (`http://` + loopback) y las bases sean **locales**; el servidor de carga además **rechaza una base que ya tenga
  usuarios o localidades**: solo se usan bases recién creadas, y los contenedores son nuevos con puerto y clave propios.
- `tokens.json` se crea con permiso 0600, vida de 1 h y se borra siempre al salir (éxito, error, Ctrl-C, `TERM`, `HUP`), junto con los contenedores.
- **No se destruyen archivos del usuario**: el argumento de salida es un directorio *base*; los scripts crean dentro una subcarpeta nueva y única
  (`ensayo-XXXXXX`, 0700, `mktemp -d`) y escriben ahí todo (tokens, `api.log`, resultados, `respaldo.dump`). Lo que ya exista en la base
  (incluso con los mismos nombres: `tokens.json`, `api.log`, `resultados.json`, `respaldo.dump`) no se abre, sobrescribe ni borra; el trap solo
  borra el `tokens.json` de la subcarpeta nueva. Un destino que sea enlace simbólico (válido o roto) o un archivo se rechaza sin tocar nada.
  `tokens.json` se crea con `O_EXCL|O_NOFOLLOW` y `respaldo.json` con modo exclusivo. Probado con carpetas sembradas de archivos centinela
  (comparación por hash antes y después) en éxito, error temprano e interrupción con SIGINT. Límite: si un componente *intermedio* de la ruta pedida es un enlace simbólico del propio usuario, se sigue (es su ruta).
- Pruebas en `tests/backend/test_carga_t13.py`; las que usan Docker real (ruta hostil con `respaldo.sh`, interrupción de `ejecutar.sh`) se activan con `TOPWEB_PRUEBAS_DOCKER=1`.

## Reproducir

```
PY=/ruta/venv/bin/python tests/carga/ejecutar.sh  /tmp/base-carga      30   # escribe en /tmp/base-carga/ensayo-XXXXXX
PY=/ruta/venv/bin/python tests/carga/respaldo.sh  /tmp/base-respaldo        # escribe en /tmp/base-respaldo/ensayo-XXXXXX
```
Requieren Docker (imagen `postgres:17-alpine`, ya local) y el venv del backend; no usan red externa ni cuentas, no imprimen ni guardan claves
y borran los contenedores al terminar. Los tokens simulados se borran de la salida.

## Decisiones CSV provisionales

Sin cambios (2 MiB, 20 000 filas, BOM tolerado, 100 errores, solo `DISPONIBLE`): siguen pendientes de acuerdo del equipo y no aceptadas.
No se midió la importación CSV bajo carga.
