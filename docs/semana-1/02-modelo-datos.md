# Arquitectura, modelo y diccionario de datos

Responsable: Omar Gadiel Bolaños García. Fecha: 30 de octubre de 2026.

**Estado: diseño técnico preparado para revisión de semana 1.** Tipos, restricciones y contratos propuestos para la implementación futura. No hay migraciones, SQL ejecutable ni endpoints funcionando.

## 1. Arquitectura propuesta

Una aplicación Laravel, con vistas Blade, API REST para las consultas/operaciones previstas y una base PostgreSQL. Los controladores web y API compartirán reglas de negocio y modelos; no habrá un servicio o base por perfil.

```mermaid
flowchart LR
  N["Navegador: Blade y mapa"] --> R["Rutas web y API REST"]
  P["Postman: pruebas futuras con sesión"] --> R
  R --> A["Sesión, permisos y CSRF en escrituras"]
  A --> C["Controladores y validación de entradas"]
  C --> S["Servicios: consulta, comparación, importación y ficha"]
  S --> M["Modelos y restricciones"]
  M <--> B[("PostgreSQL")]
  S --> F["Ficha PDF"]
```

**Responsabilidades:** rutas/middleware controlan acceso; controladores validan y coordinan; servicios aplican comparación, importación y ficha; modelos/BD mantienen relaciones y unicidad. El PDF se genera dentro de la misma aplicación, sin crear un microservicio.

**Acceso elegido para esta versión:** sesión de la misma aplicación mediante cookie segura, `HttpOnly` y `SameSite`, sobre HTTPS. Las escrituras autenticadas por cookie requieren CSRF también cuando se envían por la API. No se añade autenticación por JWT/OAuth ni clientes externos como requisito. Postman deberá establecer sesión y CSRF para probar escrituras en una fase posterior.

Las respuestas JSON declaran su formato; el endpoint de ficha devuelve `application/pdf` cuando tiene éxito. La cuenta/regeneración de sesión y el cierre de sesión se implementarán después. Hashes y secretos nunca salen en los contratos.

## 2. Modelo entidad-relación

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
    text universo
  }
  FUENTE {
    bigint id PK
    string codigo UK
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
    bigint valor
    string estado
  }
```

Una localidad, indicador o fuente puede tener cero o muchas observaciones; cada `VALOR` tiene exactamente una referencia a cada catálogo. `USUARIO` atiende acceso y roles; no se atribuye autoría de cada dato en este modelo inicial. PK: identificador primario; UK: valor único; FK: referencia a otra entidad.

## 3. Diccionario de campos

Los tamaños son una propuesta de diseño. “Nulo” significa ausencia de valor, no cero. Los identificadores internos son enteros positivos generados al registrar cada entidad. Se documentan todos los campos del diagrama; las decisiones de infraestructura se concretarán al crear las migraciones.

### USUARIO

| Campo | Tipo propuesto | ¿Nulo? | Regla |
| --- | --- | --- | --- |
| id | bigint | No | PK. |
| nombre | varchar(120) | No | Texto no vacío. |
| correo | varchar(254) | No | Formato de correo y unicidad tras normalización acordada; UK. |
| password_hash | varchar(255) | No | Hash generado con el mecanismo de contraseñas del framework; no es cifrado reversible y no se devuelve en API/vistas. |
| rol | varchar(20) | No | Solo `consulta` o `administrador`. |

### LOCALIDAD

| Campo | Tipo propuesto | ¿Nulo? | Regla |
| --- | --- | --- | --- |
| id | bigint | No | PK. |
| clave_oficial | char(9) | No | UK; nueve dígitos como texto. Prefijo `11007` y pertenencia al catálogo autorizado de Celaya por verificar con fuentes; no incluir totales agregados como localidades. |
| nombre | varchar(150) | No | Nombre de la fuente; texto no vacío. |
| municipio | varchar(100) | No | `Celaya` en esta versión; coherente con la clave. |
| latitud | decimal(10,7) | Sí | Grados decimales, rango -90 a 90. |
| longitud | decimal(10,7) | Sí | Grados decimales, rango -180 a 180. |

Latitud/longitud deben estar ambas presentes o ambas nulas. Su formato de origen y conversión se confirmarán con Jesus; los rangos globales no prueban ubicación en Celaya. Una localidad sin coordenadas se muestra en lista/detalle con advertencia y no se pinta en el mapa. No se asignan puntos ficticios ni se afirma que INEGI no tenga coordenadas por no haberlas cargado todavía.

### INDICADOR

| Campo | Tipo propuesto | ¿Nulo? | Regla |
| --- | --- | --- | --- |
| id | bigint | No | PK. |
| clave | varchar(30) | No | UK; inicialmente `POBTOT`, `VIVPAR_HAB` o `VPH_C_ELEC`. |
| descripcion | text | No | Definición documentada en el diccionario de la fuente; no presentar una interpretación propia como definición oficial. |
| unidad | varchar(20) | No | `persona` para POBTOT; `vivienda` para las otras dos variables. |
| universo | text | No | Población/unidades incluidas y excluidas según la fuente; validación cruzada con Jesus pendiente. |

No se añaden indicadores derivados. `VIVPAR_HAB` y `VPH_C_ELEC` no deben suponerse universos idénticos; el primero excluye viviendas sin información de ocupantes y el segundo puede incluirlas según su definición censal. No imponer una desigualdad entre sus conteos ni derivar cobertura/ocupación mediante división directa.

### FUENTE

| Campo | Tipo propuesto | ¿Nulo? | Regla |
| --- | --- | --- | --- |
| id | bigint | No | PK. |
| codigo | varchar(50) | No | UK estable; identifica la fuente usada en la columna `fuente` del CSV. |
| institucion | varchar(150) | No | Organismo emisor, no vacío. |
| titulo | varchar(250) | No | Producto o conjunto de datos identificable. |
| enlace | text | No | URL de la fuente o metadatos pertinentes; no sustituirla por una referencia genérica sin identificar el producto. |
| fecha_consulta | date | No | Fecha real de consulta en formato ISO; no fecha inventada. |

La fuente citada debe seguir accesible mientras existan observaciones que la referencien. Restringir su eliminación no equivale a implementar un historial inmutable de cambios; este diseño no promete un sistema de auditoría adicional.

### VALOR

| Campo | Tipo propuesto | ¿Nulo? | Regla |
| --- | --- | --- | --- |
| id | bigint | No | PK. |
| localidad_id | bigint | No | FK a LOCALIDAD. |
| indicador_id | bigint | No | FK a INDICADOR. |
| fuente_id | bigint | No | FK a FUENTE; obligatoria incluso cuando el dato tiene un estado sin valor numérico. |
| periodo | char(4) | No | Año de cuatro dígitos; inicialmente 2020. Otros periodos requieren revisar el contrato antes de incorporarlos. |
| valor | bigint | Sí | Conteo entero no negativo cuando el estado es DISPONIBLE. |
| estado | varchar(20) | No | `DISPONIBLE`, `SIN_DATO`, `RESERVADO` o `NO_APLICA`; correspondencia con convenciones oficiales por confirmar. |

### Restricciones conjuntas y referencias

- Unicidad: localidad + indicador + periodo. No se agrega la fuente a la clave para permitir duplicados del mismo indicador/periodo.
- `DISPONIBLE`: valor no nulo y mayor o igual a cero; otros estados: valor nulo. No reemplazar faltantes por cero.
- No eliminar localidad, indicador o fuente si tiene observaciones asociadas; responder con conflicto y conservar referencias. Actualizar datos exige una operación administrativa explícita.
- La unidad es propiedad del indicador; la columna `unidad` del CSV se valida contra ella, sin crear unidades distintas por observación.
- Unicidad y relaciones se exigirán tanto en validación de aplicación como en BD. Una comprobación previa en memoria no evita por sí sola carreras entre importaciones.

## 4. Contrato CSV e importación futura

Se conserva el contrato de ocho columnas del equipo:

```text
clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente
```

| Entrada | Validación prevista |
| --- | --- |
| clave_localidad / nombre_localidad | Clave existente en catálogo autorizado y nombre coherente. Conservar ceros; no generar localidades a partir de la carga de observaciones. |
| indicador / unidad | Indicador permitido y unidad exacta del diccionario. |
| periodo | Año admitido por el contrato. |
| valor / estado | Entero no negativo o celda vacía según estado; una reserva requiere evidencia de la fuente. |
| fuente | Resolver el código contra FUENTE.codigo; rechazar desconocidos. |

Las coordenadas se gestionan en el catálogo de localidades, no añadiendo columnas al CSV de observaciones. Jesus debe confirmar la procedencia y el formato de ese catálogo; esta entrega no crea datos alternativos ni corrige su archivo.

Proceso futuro: comprobar archivo y referencias → detectar duplicados internos y existentes → devolver errores con fila/campo, o persistir todo el lote en una transacción. Cualquier fallo al guardar revierte el lote completo. Ante dos importaciones simultáneas, la unicidad en BD es la última garantía y el conflicto debe manejarse sin dejar filas parciales. No se ha ejecutado este proceso.

## 5. Contratos de API propuestos

Son contratos documentales, no rutas implementadas. Se propone `/api/v1`; los identificadores de ruta son los ID internos y la clave INEGI se mantiene como atributo de la localidad. Las operaciones de administración de esta tabla son exclusivas del rol administrador.

| Método / ruta | Permiso y entrada | Salida o error previsto |
| --- | --- | --- |
| POST /login | Público; correo/contraseña y CSRF del flujo de acceso. | Abre sesión y regenera su identificador; credenciales inválidas no crean sesión. API/JSON: 401; formulario: error controlado. |
| POST /logout | Sesión y CSRF. | Invalida sesión; vuelve al acceso. |
| GET /api/v1/localidades?q=... | Consulta/admin; filtro opcional. | 200, lista de localidades y coordenadas disponibles. |
| GET /api/v1/localidades/{id} | Consulta/admin; ID válido. | 200, detalle con observaciones y fuentes; 404 si no existe. |
| GET /api/v1/comparaciones?a={id}&b={id}&periodo=2020 | Consulta/admin; dos localidades distintas y año requerido. | 200, mismas filas de indicadores con estados/advertencias; 422 por parámetros inválidos o A=B; 404 por localidad inexistente. |
| GET /api/v1/fichas?localidad={id}&periodo=2020 | Consulta/admin; una localidad y año. | 200 PDF con los mismos criterios del detalle. |
| GET /api/v1/fichas?a={id}&b={id}&periodo=2020 | Consulta/admin; A/B y año, excluyentes con localidad individual. | 200 PDF con los mismos criterios de comparación. |
| POST /api/v1/admin/importaciones | Admin + CSRF; archivo multipart/form-data. | 201, resumen del lote guardado; 422 por filas inválidas; 409 por conflictos de unicidad concurrentes; no guardado parcial. |
| POST /api/v1/admin/{catalogo} | Admin + CSRF; datos del catálogo permitido. | 201 si es válido; 422/409 ante error o duplicado. |
| PUT /api/v1/admin/{catalogo}/{id} | Admin + CSRF; cambios explícitos. | 200; 404 si no existe; 422/409 por entrada/conflicto. |
| DELETE /api/v1/admin/{catalogo}/{id} | Admin + CSRF; registro existente. | 204; 409 si está referenciado. |

`catalogo` no es una tabla elegida libremente por el cliente: lista permitida `localidades`, `indicadores`, `fuentes`, `valores`, con validación propia por recurso. La implementación puede declarar rutas explícitas conservando estos contratos.

**Errores comunes:** 400 por JSON no válido; 401 sin sesión; 403 sin permiso; 404 por recurso inexistente; 409 por conflicto; 415 por contenido no admitido; 422 por entrada inválida; 500 controlado sin traza técnica. El fallo CSRF se distinguirá del permiso y se concretará con la configuración del framework durante implementación.

### Ejemplo de representación, solo ficticio

Este JSON usa una localidad inventada y un cero ilustrativo. No es un dato censal real ni debe cargarse como fuente oficial. Los ejemplos de pruebas futuras se mantendrán separados del dataset del equipo.

```json
{
  "localidad": {"id": 999, "nombre": "Localidad ficticia A"},
  "observacion": {
    "indicador": "POBTOT",
    "unidad": "persona",
    "periodo": "2020",
    "valor": 0,
    "estado": "DISPONIBLE",
    "fuente": {"codigo": "DEMO_NO_OFICIAL", "titulo": "Ejemplo ficticio"}
  }
}
```

La respuesta real de detalle incluirá el conjunto de observaciones y los metadatos de fuente: institución, título, enlace y fecha. Si falta una observación para un indicador/periodo, se presenta una fila `SIN_DATO` con referencia a la fuente prevista identificada como tal, sin atribuirle un dato observado. En comparación se solicita un periodo común; la defensa ante registros de periodos distintos debe advertirlos y no sustituir silenciosamente el año pedido.

## 6. Límites y revisiones pendientes

- Jesus: valores/estados del CSV, metadatos oficiales, definición de universos y coordenadas. No se modifica su aporte.
- Andres: mensajes, tabla a 360 px, ficha y localidades sin coordenadas.
- Equipo/profesor: respaldo del rubro, aún pendiente.
- Implementación posterior: migraciones, seguridad efectiva, importación, API, renderizado PDF y pruebas. El diseño no demuestra esas capacidades.
