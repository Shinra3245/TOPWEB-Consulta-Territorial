# Entrega del lote A2 al cargador Laravel

## Propósito y alcance

Este procedimiento verifica que el lote local producido por A2 se puede revisar y entregar al comando Laravel `datos:cargar-t02`. No agrega otro formato, no cambia el CSV vigente y no escribe en una base administrada. La carga de producto sigue requiriendo revisión humana y autorización de la persona administradora.

El lote se genera con `scripts/datos/descargar_iter.py` en una carpeta nueva. Incluye el ZIP original, `manifest.json`, el catálogo T02 copiado sin cambios y las coordenadas derivadas del ITER. Para la comprobación, móntese la carpeta de lote como solo lectura.

## Prueba PostgreSQL aislada

Desde `laravel/`, con Docker disponible, montar el lote A2 en `/datos-a2` como solo lectura y ejecutar:

```sh
proyecto="consulta-laravel-a2-${USER:-local}-$$"
limpiar() { docker compose -p "$proyecto" --profile pruebas down --volumes --remove-orphans; }
trap limpiar EXIT

docker compose -p "$proyecto" --profile pruebas run --rm --build \
  -v "$LOTE_A2:/datos-a2:ro" \
  -e TOPWEB_A2_LOTE_DIR=/datos-a2 \
  pruebas vendor/bin/phpunit --filter=LoteA2Test --fail-on-skipped
```

`LOTE_A2` debe apuntar a la carpeta generada localmente por A2. El servicio `db-pruebas` usa PostgreSQL temporal en `tmpfs`, sin puerto publicado; no se deben agregar credenciales ni apuntar esta prueba a Supabase, Render o una base del equipo. `TOPWEB_DATASET_DIR` queda montado desde los CSV versionados para comparar el lote con T02.

La guardia de seguridad de `LoteA2Test` exige literalmente `DB_HOST=db-pruebas` y `DB_DATABASE=consulta_pruebas`. Ejecutarla con otro host o nombre provoca un fallo deliberado para evitar escrituras accidentales; usar el servicio de pruebas de Compose, sin cambiar la política del cargador para acomodar otro destino.

El cargador inicial `datos:cargar-t02` crea o verifica fuentes, indicadores y localidades junto con las observaciones y coordenadas del conjunto T02. La ruta administrativa `POST /api/v1/admin/importaciones/observaciones` es distinta: solo agrega observaciones y exige que esas referencias ya existan. No admite el CSV separado de coordenadas.

La prueba comprueba el SHA-256 del ZIP, los hashes y el origen declarado de cada salida del manifiesto, la igualdad byte a byte con los archivos T02 versionados, los conteos y coordenadas; después carga el lote dos veces y verifica idempotencia. También prueba en el cargador inicial el rechazo de una fila duplicada y un CSV de coordenadas en lugar del catálogo. En la ruta administrativa comprueba el rechazo del archivo de coordenadas, una fila repetida en el mismo CSV y una observación que ya existe, verificando que la base no cambie en cada caso.

## Evidencia de ejecución

Verificado el 3 de diciembre de 2026 contra el commit A2 `24aea373565eb9f04c8f8e00743f2745bc2acc5c`. El manifiesto registra esa revisión, `git_dirty: false`, SHA-256 del ZIP `d8e060db9a11d7cdf78a761bfd7732c8b7643d592b0a885919baef7a7de2179c`, 60 observaciones y 20 localidades; las dos salidas coinciden byte a byte con sus hashes y archivos de referencia.

Comprobación específica ejecutada desde `laravel/` con el lote temporal montado de solo lectura; la variable `LOTE_A2` apuntó a una descarga real en `/tmp`:

```sh
docker compose --profile pruebas run --rm \
  -v "$LOTE_A2:/datos-a2:ro" \
  -e TOPWEB_A2_LOTE_DIR=/datos-a2 \
  pruebas vendor/bin/phpunit
```

Resultado específico: **5 pruebas y 54 aserciones correctas** (`--filter=LoteA2Test --fail-on-skipped`). Resultado de la suite completa: **222 pruebas y 10,362 aserciones correctas** contra PostgreSQL 17 desechable. La prueba nueva cargó **2 fuentes, 3 indicadores, 20 localidades y 60 observaciones**; la segunda ejecución no hizo cambios. El lote se mantuvo solo lectura. El servicio efímero se retiró al terminar. Esta evidencia demuestra compatibilidad técnica, no aprobación del lote ni incorporación a una base real.
