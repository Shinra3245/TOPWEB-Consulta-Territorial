# Consulta Territorial

Aplicación académica de Tópicos Web para consultar y comparar información demográfica y habitacional de **20 localidades de Celaya, Guanajuato**, utilizando tres indicadores del **ITER 2020 de INEGI**. Ofrece acceso por roles, catálogo/mapa, detalle trazable, comparación A/B, fichas PDF, administración e importación CSV.

**Aplicación pública:** https://consultaterritorial.shinra3245.workers.dev

**Origen canónico:** https://consulta-territorial-laravel-aislado.shinra3245.workers.dev

El enlace corto redirige al origen canónico. Render utiliza una instancia gratuita que puede dormir por inactividad; el primer acceso puede tardar más. No se garantiza disponibilidad permanente.

## Referencias académicas

- [Consigna explícita del profesor](docs/referencia/CONSIGNA-PROFESOR.md): ancla de la entrega.
- [Propuesta entregada](docs/referencia/propuesta-entregada.pdf): funcionalidades y aceptación comprometidas.
- [Contraste de cumplimiento](docs/referencia/CONTRASTE-CUMPLIMIENTO.md): revisión de evidencias con su fecha y límites.
- [Alcance actual de demostración](docs/referencia/CIERRE-DEMOSTRACION.md): prioridades acordadas y pruebas omitidas.
- [Índice de entrega](docs/INDICE-ENTREGA.md): documentación y evidencias.

Las decisiones del equipo no equivalen a una dispensa docente. Los documentos históricos se interpretan según la revisión y entorno que identifican.

## Funcionalidades y dominio

| Módulo | Función |
|---|---|
| Acceso | Inicio/cierre de sesión y recuperación de contraseña con Firebase. |
| Registro | Alta pública por correo/contraseña, correo verificado obligatorio y rol fijo `consulta`. |
| Catálogo/mapa | Buscar por nombre o clave, seleccionar localidad y enfocar su detalle. |
| Detalle | Valor o estado, unidad, universo, periodo y fuente. |
| Comparación A/B | Localidades distintas, periodo solicitado y fuentes visibles; sin ganador. |
| PDF | Ficha individual o comparativa generada por el servidor. |
| Administración | CRUD de localidades, indicadores, fuentes y observaciones. |
| CSV | Validación total y rechazo del lote completo si existe un error. |
| Salud | `/salud`: proceso; `/salud/bd`: conexión PostgreSQL mediante `SELECT 1`. |

Datos iniciales: municipio `11007`, periodo 2020; `POBTOT`, `VIVPAR_HAB`, `VPH_C_ELEC`. CVEGEO se conserva como texto de nueve dígitos. Cada indicador mantiene definición y universo; no calcular porcentajes entre universos diferentes. Cero es válido; `SIN_DATO`, `RESERVADO` y `NO_APLICA` exigen valor nulo y nota. No se emiten dictámenes, riesgo actual, aptitud de construcción ni elección automática de ubicación.

## Arquitectura

![Croquis de arquitectura](docs/arquitectura/ARQUITECTURA-CROQUIS.png)

[Croquis PNG](docs/arquitectura/ARQUITECTURA-CROQUIS.png) · [Arquitectura detallada PNG](docs/arquitectura/ARQUITECTURA-CONSULTA-TERRITORIAL.png)

| Herramienta | Responsabilidad |
|---|---|
| Navegador | HTML Blade, CSS, JavaScript modular, SDK Firebase y Leaflet. |
| Cloudflare Workers | Entrada HTTPS, proxy fijo a Render, HSTS y protección del origen. |
| Render | Docker con PHP/Apache, Laravel, API, vistas y recursos del frontend. |
| Firebase Authentication | Identidad por UID, contraseña, ID token y verificación de correo. |
| Supabase/PostgreSQL | Datos territoriales, fuentes, observaciones y roles. Supabase Auth no se usa como identidad. |
| GitHub | Historial, ramas/PR y fuente del despliegue de Render. |

El navegador obtiene un ID token de Firebase y lo envía como Bearer al Worker. Laravel verifica firma, proyecto, vigencia y correo verificado; consulta el rol en PostgreSQL y autoriza la operación. La respuesta vuelve como HTML, JSON o PDF. PostgreSQL devuelve filas SQL, no páginas ni documentos PDF.

El frontend Blade se sirve desde Render; Cloudflare no ejecuta PHP. Firebase autentica la identidad y Laravel autoriza mediante el rol SQL, sin confiar en roles enviados por el cliente.

## Tecnologías

Laravel 13 y Blade organizan rutas, controladores, Eloquent y vistas. Composer administra dependencias PHP; Pint comprueba formato. PostgreSQL impone UNIQUE/FK/CHECK. Leaflet muestra localidades sobre cartografía OpenStreetMap; Dompdf genera fichas. Python descarga y valida datos. Docker aporta ejecución reproducible y bases desechables. PHPUnit, navegador y Postman/Newman comprueban comportamiento. No trasladar evidencias del código anterior al producto actual sin repetirlas o justificarlas.

## Estructura

```text
laravel/       Aplicación vigente: rutas, controladores, modelos, Blade, assets y pruebas
infra/         Worker Cloudflare y guías de despliegue
docs/          Consigna, propuesta, manuales, diagramas y evidencia
scripts/       Descarga/validación de datos y generación de Postman
tests/         Integración, Newman y ensayos complementarios
prototipos/    Diseños e inventario de adaptación de ATLAS
ml/            Experimento aislado, fuera de decisiones públicas
frontend/      React/Vite anterior, conservado como referencia
backend/       FastAPI anterior, conservado como referencia
```

Comenzar en `laravel/` para ejecutar el producto actual. El Compose raíz corresponde al código anterior; usar `laravel/compose.yaml` para PHP.

## Instalación local

Requisitos: Git, PHP ≥8.3 con las extensiones requeridas por Composer y `pdo_pgsql`, Composer y PostgreSQL. La imagen Docker utiliza PHP 8.4. Revisar requisitos efectivos en `laravel/composer.json` y Dockerfile.

```sh
git clone https://github.com/Shinra3245/TOPWEB-Consulta-Territorial.git
cd TOPWEB-Consulta-Territorial/laravel
composer install
cp .env.example .env
php artisan key:generate
```

Completar `.env` solo en el entorno propio:

| Grupo | Variables |
|---|---|
| Aplicación | `APP_ENV`, `APP_DEBUG`, `APP_KEY`, `APP_URL` |
| Base | `DB_CONNECTION=pgsql`, `DB_HOST`, `DB_PORT`, `DB_DATABASE`, `DB_USERNAME`, `DB_PASSWORD` |
| TLS | `DB_SSLMODE`, `DB_SSLROOTCERT`; en nube usar CA y `verify-full`. |
| Firebase web | `FIREBASE_PROJECT_ID`, `FIREBASE_API_KEY`, `FIREBASE_AUTH_DOMAIN`, `FIREBASE_APP_ID` |
| Registro | `FIREBASE_REGISTRO_PUBLICO=true` si el alta pública está autorizada. |
| Origen hospedado | `ORIGIN_SHARED_SECRET`, compartido privadamente con el Worker. |

En desarrollo usar `APP_ENV=local`, URL local y base propia. Confirmar destino antes de migrar; nunca usar producción para pruebas.

```sh
php artisan migrate
php artisan datos:cargar-t02
php artisan serve --host=127.0.0.1 --port=8080
```

Abrir `http://127.0.0.1:8080`. El cargador usa el dataset del repositorio o `TOPWEB_DATASET_DIR`: [guía de carga](laravel/docs/CARGA-T02.md). No se distribuyen contraseñas ni cuentas listas para usar. Sin configuración Firebase, el acceso falla cerrado.

### Docker local

Preparar `laravel/.env` con clave de aplicación y contraseña PostgreSQL propias. Desde `laravel/`:

```sh
docker compose up -d --build
docker compose exec app php artisan migrate
```

Para cargar T02 en la imagen de ejecución, montar el lote revisado en solo lectura y configurar `TOPWEB_DATASET_DIR`: los CSV externos a `laravel/` no se incluyen en esa imagen. Ver [entrega A2](laravel/docs/ENTREGA-LOTE-A2.md). `docker compose down` conserva el volumen; `down -v` lo elimina.

## Usuarios y seguridad

Habilitar en Firebase correo/contraseña, creación de usuarios y dominio canónico; revisar plantilla de verificación. Desde `/acceso`, crear cuenta, abrir el enlace recibido y pulsar «Ya verifiqué mi correo». El cliente renueva el token y el servidor registra el UID verificado con rol `consulta`.

Un administrador se provisiona expresamente en PostgreSQL por UID Firebase confirmado. No hay selección pública de rol ni contraseñas propias en `usuarios`. Las cuentas existentes conservan su rol; recrear una cuenta Firebase cambia su UID y puede requerir conciliación administrativa, sin fusionar identidades automáticamente por correo.

API con Bearer explícito, sin cookies de autenticación. El formulario falla cerrado sin SDK, no usa campos sensibles con `name` y nunca coloca contraseñas en URL. No guardar `.env`, claves, tokens o dumps en Git o evidencia. [Autenticación y registro](laravel/docs/AUTENTICACION.md).

## Rutas y API

| Ruta/grupo | Uso |
|---|---|
| `/`, `/acceso` | Presentación, acceso, registro y verificación. |
| `/consulta`, `/administracion` | Interfaces; operaciones protegidas por el servidor. |
| `/api/v1/perfil` | Identidad y rol verificados. |
| `POST /api/v1/registro` | Alta idempotente de cuenta verificada con rol consulta. |
| `/api/v1/localidades`, `/indicadores`, `/fuentes` | Catálogo y detalle por CVEGEO. |
| `/api/v1/comparaciones` | Parámetros `localidad_a`, `localidad_b`, `periodo`. |
| `/api/v1/fichas/...` | PDF individual/comparativo. |
| `/api/v1/admin/*` | CRUD e importación de observaciones. |

Fuente vigente: `laravel/routes/`. [Lectura](laravel/docs/API-LECTURA.md) · [Administración](laravel/docs/API-ADMIN.md) · [PDF](laravel/docs/FICHAS-PDF.md) · [Postman](docs/postman/README.md). El OpenAPI histórico no sustituye las rutas/validaciones Laravel.

## Datos oficiales y CSV

[Inventario A1](docs/datos/INVENTARIO-FUENTES-A1.md) · [Descarga A2](docs/datos/A2-DESCARGA-ITER.md) · [Calidad T02](docs/semana-1/04-fuentes-calidad.md).

El lote incluye original, manifiesto/hashes, observaciones y coordenadas separadas. El descargador no escribe automáticamente en Supabase. La carga inicial es idempotente y prepara referencias; la importación administrativa solo agrega observaciones nuevas con referencias existentes.

```text
clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente
```

Enviar multipart con parte `archivo`. Un error invalida el lote; se guarda en una transacción y no se sobrescriben duplicados. Límites implementados todavía provisionales: 2 MiB, 20 000 filas, 100 errores devueltos, BOM tolerado y solo `DISPONIBLE` sin nota. Otros estados se registran mediante formulario/API con nota. [Reglas completas](laravel/docs/IMPORTACION-CSV.md).

## Pruebas y evidencias

Desde `laravel/`, con dependencias instaladas:

```sh
vendor/bin/phpunit
vendor/bin/pint --test
docker compose --profile pruebas run --rm --build pruebas
```

La suite PostgreSQL usa guardias y una base desechable. A3 exige además lote A2 y configuración exacta: [instrucciones](laravel/docs/ENTREGA-LOTE-A2.md). No apuntar pruebas a la base del equipo.

Desde la raíz:

```sh
node --test infra/tests/redirecciones.test.mjs
node --test laravel/tests/js/redirecciones.test.mjs
python3 -I scripts/verificar_enlaces_docs.py
```

[Newman contra Laravel](docs/postman/README.md) utiliza `tests/postman/ejecutar_laravel.sh`, PostgreSQL desechable y claves/tokens simulados; valida destino antes de migrar. La colección destructiva tiene compuerta explícita. Tokens simulados no acreditan Firebase real.

- [Recorrido consulta real](docs/base/RECORRIDO-HOSPEDADO-CONSULTA.md).
- [Administrador real, observaciones y CSV](docs/base/RECORRIDO-HOSPEDADO-ADMINISTRADOR.md).
- [Correcciones de mapa, foco y tablas](docs/base/evidencias/ui-pr68/README.md): evidencia inicial real y regresión posterior simulada identificadas.
- [Operación, respaldo y restauración](docs/base/OPERACION-RESPALDO-MONITOREO.md).

## Despliegue y operación

Render construye desde GitHub con raíz `laravel/`. Configurar producción sin debug, clave propia, `APP_URL` HTTPS del Worker, Firebase y PostgreSQL con CA/hostname verificados. Las migraciones/cargas son explícitas, no se ejecutan automáticamente al arrancar.

Worker: `infra/cloudflare/worker.mjs`, `RENDER_ORIGIN` y `ORIGIN_SHARED_SECRET`. Sustituye cabecera de origen del cliente y rechaza redirecciones upstream. Render directo permite `/salud` y protege otras rutas mediante el secreto. [Preparación](infra/PREPARACION-LARAVEL.md).

Hay salud, logs y revisión manual, además de respaldos privados de `public` restaurados en BD desechable. No son respaldo integral de Supabase ni monitoreo continuo; políticas de retención/RPO/RTO documentadas son propuestas, no garantías medidas. [Guía operativa](docs/base/OPERACION-RESPALDO-MONITOREO.md).

## Estado de entrega y límites

La versión funcional está publicada. Sigue pendiente la aceptación por dos personas. Registro y correo verificado están implementados/configurados, pero falta confirmar de extremo a extremo una cuenta nueva creada desde el formulario y su correo real; una cuenta creada manualmente no sustituye esa prueba.

Las correcciones UI integradas se probaron después del cambio con SDK/API simulados; falta confirmar ambos roles en la revisión publicada. La columna de fuente puede necesitar desplazamiento interno. Algunos documentos modulares aún describen etapas históricas: consultar evidencias recientes y fecha de cada documento.

El equipo prioriza demostración: no continuar ahora con nuevos ensayos de rendimiento, revisión móvil adicional o automatización de monitoreo/backups. Rendimiento de 20 usuarios y 360 px están en la propuesta y no se declaran dispensados por el profesor. Límites CSV y cierre administrativo M2/M3 siguen pendientes de acuerdo.

## Procedencia y ampliaciones

ATLAS aporta referencia visual y código reutilizado sin sus cuentas, secretos o servicios. Conservar atribuciones: [procedencia](docs/base/PROCEDENCIA.md). El [expediente sectorial](docs/justificacion/README.md) respalda pertinencia documental, sin afirmar entrevista o encuesta.

Recuperación completa de funciones ATLAS y `ml/` son ampliaciones. M2 mantiene `experimental_no_apto_para_decisiones`; no hay predicción pública ni decisión territorial automatizada. La versión académica funciona sin ese experimento.
