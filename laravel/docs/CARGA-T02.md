# Carga del dataset T02 en Laravel

Comando explícito `php artisan datos:cargar-t02`: valida y carga los CSV **ya versionados** en `docs/semana-1/` (`catalogo-20-localidades.csv`, `coordenadas-20-localidades.csv`; ITER 2020, 20 localidades de Celaya). Adaptación de `backend/app/services/carga_dataset.py` a modelos Eloquent. No descarga datos, no modifica los CSV, no se ejecuta en el arranque ni en las migraciones.

## Uso

```sh
cd laravel
php artisan datos:cargar-t02 --solo-validar        # sin base de datos
php artisan migrate                                 # el esquema debe estar migrado
php artisan datos:cargar-t02                        # solo PostgreSQL local
```

Opciones: `--catalogo=` / `--coordenadas=` (o `TOPWEB_DATASET_DIR`), `--sobrescribir` (reemplaza filas que difieran; requiere autorización), `--permitir-host-remoto` (requiere autorización). Salidas: `0` correcto, `2` dataset inválido / base no permitida / esquema sin migrar, `3` conflicto.

## Garantías

- **Validación completa antes de escribir**, reuniendo todos los errores: encabezados exactos; CVEGEO texto de nueve dígitos del municipio `11007` (los ceros se conservan; la clave nunca se trata como número); nombre único por clave y coincidente entre CSV; indicador ∈ {`POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`} con su unidad; periodo 1900–2100; fuente `INEGI_CENSO_2020` (observaciones) e `INEGI_ITER_2020_GUANAJUATO` (coordenadas); solo `DISPONIBLE` (el CSV no trae la `nota` que exigen los otros estados); valor entero ≥ 0 sin signo, decimales ni ceros a la izquierda (**cero es dato**); sin duplicados; coordenadas numéricas con ≤ 7 decimales dentro de una caja holgada de Guanajuato (detecta ejes o signos invertidos). Coordenadas ausentes quedan nulas, no se inventan.
- **Metadatos documentados**: institución, título, enlace, edición y fecha de consulta (2026-11-23) de las fuentes, y descripción/universo literales del diccionario oficial, idénticos al cargador previo (una prueba lo compara con `backend/`). Procedencia: `docs/semana-1/04-fuentes-calidad.md` §7–§8.
- **Una sola transacción**: cualquier conflicto o error de la base revierte todo.
- **Idempotente**: repetirla no inserta ni cambia nada.
- **No pisa datos existentes**: si una fila difiere de la fuente, aborta con código 3 y revierte; `--sobrescribir` la reemplaza explícitamente.
- **Protección contra bases remotas (fail-closed, `App\Datos\DestinoLocal`)**, decidida antes de abrir conexión: analiza la configuración **efectiva** de Laravel — `DB_URL`/`url` resuelta con `ConfigurationUrlParser` (los parámetros de query, incluso codificados, prevalecen), `host` como lista y cada variante `read`/`write`/`direct`. Cada host debe ser exactamente `localhost`, `127.0.0.1`, `::1` o una ruta de socket absoluta; se rechazan listas multihost de libpq (`a,b`). Los valores que Laravel interpola en el DSN de PDO (`database`, `port`, `sslmode`, `charset`, `connect_via_*`, `ssl*`, `keepalives*`, `application_name`) pasan listas blancas para impedir inyectar `;host=…`. Sin host, libpq usaría `PGHOST`: se evalúa igual; `PGHOSTADDR`, `PGSERVICE`, `PGSERVICEFILE` y `PGSYSCONFDIR` provocan rechazo. URL no interpretable → rechazo. Lo demás exige `--permitir-host-remoto`. Los mensajes no incluyen valores ni credenciales.
- **Esquema migrado**: exige la tabla `migrations` sin migraciones pendientes.

## Evidencia (3 de diciembre de 2026)

`docker compose --profile pruebas run --rm --build pruebas` (PostgreSQL 17 desechable; CSV montados en solo lectura): **OK, 136 pruebas, 506 aserciones**. Local sin PostgreSQL: 109 OK, 27 omitidas.

- Carga completa **2 fuentes / 3 indicadores / 20 localidades / 60 observaciones**; segunda ejecución: todo "sin cambio".
- Valores conservados (Celaya 378143; coordenadas `20.5215239`, `-100.8135731` sin redondeo; fecha de consulta).
- Conflicto: no pisa la edición, revierte también inserciones previas de la misma ejecución; `--sobrescribir` actualiza solo la fila distinta.
- Fallo de base (CHECK violado en la última fila): rollback total, 0 filas.
- Valor `0` cargado como `0` (no nulo); localidad sin coordenadas queda nula.
- Bypass reproducido (`host=localhost` + `url=…@localhost/db?host=remoto`) y variantes (host codificado, inyección por `sslmode`, `read` remoto): código 2, **cero consultas ejecutadas** y sin escritura. 28 configuraciones negativas y 8 positivas en pruebas unitarias.
- Comando: rechaza el host del contenedor como remoto sin escribir; con autorización carga 60 y es idempotente; conflicto → 3; dataset inválido → 2; migración pendiente → 2.
- Validación: 14 mutaciones del catálogo y 7 de coordenadas rechazadas.

## Limitaciones

- La verificación de destino es estática: no resuelve DNS (un nombre local alterado en `/etc/hosts` queda fuera) ni inspecciona `~/.pgpass` o un `pg_service.conf` en la ruta por omisión cuando no hay `PGSERVICE`; `localhost` se confía al sistema. Configuraciones legítimas poco comunes (p. ej. `pgsql:///db` sin host) se rechazan por no poder demostrarse locales.

- No se cargó en ninguna base real ni gestionada (Supabase, Render) ni se usaron credenciales.
- Los datos del CSV no se reverifican contra el ZIP de INEGI aquí; esa trazabilidad está en `docs/semana-1/04-fuentes-calidad.md`. Nuevas descargas o actualizaciones del dataset quedan fuera de este comando.
- Estados distintos de `DISPONIBLE` no se pueden cargar hasta que el CSV incluya su fundamento (`nota`).
- La imagen de ejecución no incluye `docs/semana-1/`: dentro de un contenedor hay que montar los CSV y usar `TOPWEB_DATASET_DIR` o `--catalogo`/`--coordenadas`.
- Las reglas CSV provisionales de importación administrativa no se modifican.
