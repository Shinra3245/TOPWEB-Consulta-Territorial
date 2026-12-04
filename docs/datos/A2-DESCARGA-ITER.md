# A2 · Descarga y lote local ITER 2020

Estado: implementación para revisión; depende de la aprobación del inventario A1 por Omar. No escribe en Laravel, PostgreSQL o Supabase, ni publica o reemplaza datos.

## Uso

Desde la raíz del repositorio, con Python 3.11 o posterior y las dependencias de desarrollo instaladas:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt
.venv/bin/python scripts/datos/descargar_iter.py ~/Descargas/lote-iter-celaya-2020
```

La carpeta destino debe ser nueva; el directorio padre debe existir. El comando nunca sobrescribe un destino existente. Si la descarga, ZIP, hash, diccionario, observaciones o coordenadas no cumplen las comprobaciones, elimina el staging y no publica el lote.

## Contenido producido

```text
lote-iter-celaya-2020/
├── source/iter_11_cpv2020_csv.zip
├── catalogo-20-localidades.csv
├── coordenadas-20-localidades.csv
└── manifest.json
```

El catálogo de observaciones se **copia sin editar** desde el CSV T02 versionado y el validador lo contrasta con ITER; el comando no lo regenera. Las coordenadas sí se derivan del ZIP mediante `scripts/datos/validar_iter.py` y deben coincidir byte por byte con el CSV versionado. `scripts/datos/verificar_diccionario_iter.py` contrasta descripciones, universos, edición y metadatos.

`manifest.json` registra por separado `source_sha256` (hash del ZIP) y `zip_members` (nombres de los miembros esperados). Cada salida contiene su propio hash, esquema, filas y `origin`: `copied_from_versioned_t02` para observaciones o `derived_from_iter_zip` para coordenadas. `git_revision` registra el commit y `git_dirty` indica si el árbol tenía cambios (`true`, `false` o `null` si Git no pudo determinarlo).

## Protección y límites

- URL y hash permitidos están fijados en el código; no se admite una URL arbitraria.
- Solo HTTPS en `inegi.org.mx` o `www.inegi.org.mx`, puertos estándar, con MIME ZIP esperado, máximo 16 MiB descargados y SHA-256 T02 exacto. Cada salto de redirección se valida antes de conectarse: redirecciones a HTTP, a otros hosts o puertos se rechazan. `Content-Length` debe ser un entero válido, estar dentro del límite y coincidir con bytes recibidos.
- El ZIP se inspecciona en memoria y se valida CRC y estructura; rechaza nombres duplicados, rutas POSIX/Windows inseguras y miembros cifrados. Límites: 32 miembros, 64 MiB expandidos y razón de compresión máxima 100:1. No se extrae al sistema de archivos.
- En sistemas POSIX, staging y carpeta final se crean con permisos de directorio `0700` (solo la cuenta propietaria). La carpeta destino debe ser nueva y nunca se sobrescribe. En Linux, la salida se construye en una carpeta temporal hermana y se publica con `renameat2(RENAME_NOREPLACE)`, que comprueba y renombra sin la carrera de `exists()` seguido de `rename()`. En otros sistemas el comando falla cerrado porque no ofrece aquí esa garantía atómica.
- El manifiesto y la consola registran solo la URL oficial fija, nunca la URL final de redirección ni sus parámetros o fragmentos. Los errores de red no muestran la URL de la excepción.
- El manifiesto diferencia el CSV T02 copiado de las coordenadas derivadas. No se realizan escrituras en la base ni se alteran los CSV versionados.
- Los límites de descarga y ZIP son protecciones locales de A2; no cambian los límites provisionales del importador CSV administrativo.

Las pruebas cubren redirecciones HTTP/fuera de dominio, longitud de respuesta, MIME incorrecto, tamaño excedido, hash distinto, ZIP corrupto, rutas inseguras, duplicados, cifrado, límites y ausencia de publicación parcial. Usan ZIPs pequeños ficticios y no incorporan microdatos oficiales. La descarga real se comprueba por separado. El resultado de A2 no es aprobación de T02 ni autorización para cargar el lote.
