# Arquitectura y modelo conceptual — borrador de Omar

Estado: base preparada; revisión del responsable y del equipo pendiente. No son migraciones ni código ejecutable.

## Arquitectura prevista

```mermaid
flowchart LR
  U[Usuario / administrador] --> N[Navegador: Blade y mapa]
  N <--> L[Laravel: rutas web y API REST]
  L <--> P[(PostgreSQL)]
  C[CSV de estructura fija] --> L
  L --> F[Ficha PDF con fuentes]
```

No se crean servicios o bases diferentes por perfil. Sesión, validación y autorización se resolverán en el servidor en etapas posteriores.

## Entidades y relaciones

```mermaid
erDiagram
  LOCALIDAD ||--o{ VALOR : tiene
  INDICADOR ||--o{ VALOR : describe
  FUENTE ||--o{ VALOR : respalda
  USUARIO {
    bigint id PK
    string nombre
    string correo UK
    string password_hash
    string rol
  }
  LOCALIDAD {
    bigint id PK
    string clave_oficial UK
    string nombre
    string municipio
    decimal latitud
    decimal longitud
  }
  INDICADOR {
    bigint id PK
    string clave UK
    string descripcion
    string unidad
  }
  FUENTE {
    bigint id PK
    string institucion
    string titulo
    string enlace
    date fecha_consulta
  }
  VALOR {
    bigint id PK
    bigint localidad_id FK
    bigint indicador_id FK
    bigint fuente_id FK
    string periodo
    decimal valor_nullable
    string estado
  }
```

## Diccionario y restricciones preliminares

| Entidad/campo | Tipo conceptual y regla |
| --- | --- |
| Usuario.rol | `consulta` o `administrador`; sin permisos administrativos para consulta. |
| Localidad.clave_oficial | Texto único con formato oficial por confirmar; conservar ceros iniciales. |
| Localidad.latitud / longitud | Numéricos para el mapa; representación de entrada de INEGI y conversión por revisar. No equivalen a un predio. |
| Indicador.clave | Clave de diccionario; inicialmente POBTOT, VIVPAR_HAB y VPH_C_ELEC. |
| Indicador.unidad | Persona o vivienda según definición; confirmar descripción exacta en el diccionario. |
| Fuente | Institución, título, enlace y fecha de consulta obligatorios en el registro publicado. |
| Valor.periodo | Referencia temporal explícita; inicialmente 2020. |
| Valor.valor | Nulo para estados sin valor; cero permitido para un dato disponible. Cantidades iniciales enteras no negativas. |
| Valor.estado | Borrador: `DISPONIBLE`, `SIN_DATO`, `RESERVADO`, `NO_APLICA`; mapear a las convenciones oficiales antes de importar. |
| Unicidad del valor | Un valor publicado por localidad + indicador + periodo, conforme a la propuesta. Cambios de fuente no deben producir duplicados inadvertidos. |

## Operaciones previstas, sin implementación

| Operación | Entrada / salida conceptual |
| --- | --- |
| Listar localidades | Filtro por nombre; devuelve claves y nombres del catálogo. |
| Consultar detalle | Localidad; devuelve valores, estados, unidades, periodo y fuentes. |
| Comparar A/B | Dos localidades distintas; mismas filas de indicadores y advertencias de periodo. |
| Generar ficha | Consulta individual o comparación; documento con los mismos datos y referencias. |
| Administrar/importar | Solo administrador; validar archivo y relaciones antes de persistir. |

## Revisión de Omar

- [ ] Confirmar relaciones, claves, nulabilidad y restricciones con Jesus.
- [ ] Contrastar cada RF con las entidades necesarias.
- [ ] Acordar cómo se mostrarán faltantes y periodos distintos con Andres.
- [ ] Registrar las decisiones y abrir PR con evidencia de revisión.
