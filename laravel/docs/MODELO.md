# Modelo relacional Laravel/PostgreSQL (tarea 2)

Estado: **migraciones y modelos implementados y probados en PostgreSQL 17 real desechable**. No incluye autenticación, carga del dataset, importación CSV ni pantallas. No hay datos sembrados.

## Tablas y reglas

| Tabla | Reglas impuestas en PostgreSQL |
| --- | --- |
| `usuarios` | `firebase_uid` único (1–128); `rol` ∈ {`consulta`, `administrador`}; nombre y correo no vacíos; correo único sin distinguir mayúsculas (`uq_usuarios_correo_lower`); `creado_en`/`actualizado_en` con zona horaria. **Sin contraseña ni hash.** |
| `localidades` | `clave_oficial` (CVEGEO) `varchar(9)` con `^[0-9]{9}$` y única: conserva ceros; coordenadas `numeric(10,7)`, ambas o ninguna, en rango. |
| `indicadores` | `clave` única; descripción, unidad y universo no vacíos. |
| `fuentes` | `codigo` único; institución y título no vacíos; `fecha_consulta` obligatoria; enlace y edición opcionales. |
| `observaciones` | FK a localidad, indicador y **fuente obligatoria**, todas `ON DELETE RESTRICT`; única por (localidad, indicador, periodo); periodo 1900–2100; `DISPONIBLE` exige valor entero ≥ 0 (cero es dato); `SIN_DATO`/`RESERVADO`/`NO_APLICA` exigen valor `NULL` y nota no vacía. |

Modelos Eloquent: `Usuario`, `Localidad`, `Indicador`, `Fuente`, `Observacion` (`app/Models`). `Usuario::rol` **no es asignable en masa**: el rol nunca debe tomarse de datos del cliente. Las coordenadas se leen como cadena decimal de 7 cifras para no perder precisión.

## Decisiones y compatibilidad con el backend previo

- Fuente de verdad contrastada: `backend/app/models/entidades.py` y `backend/migrations/versions/0001` + `0002` (FastAPI/Alembic). Se replican tablas, columnas, tipos, reglas y **nombres de restricciones** (`ck_<tabla>_<regla>`, `uq_…`, índices).
- Las migraciones usan SQL explícito de PostgreSQL porque el constructor de esquemas de Laravel no declara `CHECK` con nombre; por eso **solo funcionan en PostgreSQL**. SQLite no es sustituto y no se usa para estas pruebas.
- Diferencias deliberadas: claves primarias `bigint` identidad (convención Laravel) en vez de `integer`; nombres `fk_observaciones_*` explícitos. No afectan a datos del dominio.
- `actualizado_en` lo mantiene Eloquent al guardar; no hay disparador en la base (igual que el `onupdate` de SQLAlchemy, que tampoco era de servidor).
- La regla de `nota` sigue la actual (obligatoria salvo `DISPONIBLE`). Las reglas CSV provisionales **no se modifican** aquí.
- Las dos bases no deben apuntar a la misma base de datos: el esquema Laravel se gestiona con su tabla `migrations`, no con `alembic_version`.

## Cómo probar

```sh
cd laravel
vendor/bin/phpunit                                    # local; las pruebas Postgres se omiten
docker compose --profile pruebas run --rm --build pruebas   # todas, con PostgreSQL desechable
docker compose --profile pruebas down -v
```

La suite `Postgres` exige `TOPWEB_PRUEBAS_PG=1`, `DB_CONNECTION=pgsql` y una base cuyo nombre termine en `_pruebas`; si no, se omite o falla antes de migrar. `db-pruebas` vive en `tmpfs`, sin puerto publicado.

## Evidencia (3 de diciembre de 2026)

- `docker compose --profile pruebas run --rm --build pruebas`: **OK, 26 pruebas, 109 aserciones**, incluidas 8 de PostgreSQL 17: migrar → revertir 5 pasos (tablas eliminadas) → reaplicar con el mismo conjunto de restricciones; tipos críticos; violación verificada **por nombre de restricción** de cada regla anterior.
- Local sin PostgreSQL: 26 pruebas, 18 ejecutadas, 8 omitidas.
- Imagen de ejecución: `php artisan migrate --force` aplicó las 5 migraciones sobre el PostgreSQL de `compose.yaml`; `/salud/bd` respondió disponible.

## Limitaciones

- Sin autenticación Firebase: `Usuario` existe pero nada autentica ni autoriza aún.
- Sin carga del dataset ni importación CSV; sin seeders (los valores de las pruebas son ficticios y solo viven en la base efímera).
- No se ha probado contra un PostgreSQL gestionado (Render u otro).
