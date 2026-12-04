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

El catálogo de observaciones se copia sin editar desde el CSV T02 de ocho columnas. Las coordenadas se vuelven a derivar del ZIP mediante `scripts/datos/validar_iter.py` y deben coincidir byte por byte con el CSV versionado. `scripts/datos/verificar_diccionario_iter.py` contrasta descripciones, universos, edición y metadatos. El manifiesto conserva URL oficial, fecha real de descarga, periodo, edición, archivo, MIME, SHA-256, miembros ZIP, hashes/schemas de las salidas y revisión de código.

## Protección y límites

- URL y hash permitidos están fijados en el código; no se admite una URL arbitraria.
- Solo HTTPS en `inegi.org.mx` o `www.inegi.org.mx`, con MIME ZIP esperado, máximo 16 MiB descargados y SHA-256 T02 exacto. Un cambio oficial exige revisión humana y actualización explícita del inventario/código.
- El ZIP se inspecciona en memoria, se valida CRC y estructura, con tope de 32 miembros y 64 MiB expandidos. No se extrae al sistema de archivos, no se siguen rutas del ZIP y se rechazan entradas cifradas o con rutas/compresión sospechosas.
- La salida se construye en una carpeta temporal hermana y se publica al final mediante renombre. No se realizan escrituras en la base ni se alteran los CSV versionados.
- Los límites de descarga y ZIP son protecciones locales de A2; no cambian los límites provisionales del importador CSV administrativo.

Las pruebas usan ZIPs pequeños generados en memoria con contenido ficticio; no incorporan microdatos oficiales. La descarga real se comprueba por separado. El resultado de A2 no es aprobación de T02 ni autorización para cargar el lote.
