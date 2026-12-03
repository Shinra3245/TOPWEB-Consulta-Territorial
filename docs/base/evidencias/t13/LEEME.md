# Identificación de las mediciones de T13

| Evidencia | Cuándo | Sobre qué código | Condiciones |
|---|---|---|---|
| `carga/resultados.json`, `carga/entorno.json`, `carga/filas.csv` | 2026-12-03 07:09 UTC | **Base `ae54cbb`** (main tras el PR #20) **más** los scripts `tests/carga` de su **primera versión**, aún sin confirmar en git cuando se midió (el campo `commit` de `entorno.json` es esa base, no un commit con los scripts). Esos scripts equivalen a los del commit `16eab8f` salvo un cambio sin efecto en la composición de la URL en `lib.sh`. | Un proceso uvicorn, PostgreSQL 17.12 en contenedor, loopback, 20 usuarios en ciclo cerrado, 30 s por fase (60 s mixtas), Ryzen 5 5625U / 15 GB, tokens simulados. **No se repitieron** tras los cambios de seguridad de T13b (`46645ce`): esos cambios no tocan el camino medido (solo validan el destino y la base antes de empezar y borran los tokens), pero la medición no se rehízo con ellos. |
| `respaldo/*` | 2026-12-03 | **Commit `46645ce`** (árbol de trabajo sin cambios en backend, frontend y tests; ver `respaldo.json`: `commit_base`, `arbol_de_trabajo`) | PostgreSQL 17 desechable de origen y destino independientes, dataset T02 más 2 usuarios, tokens simulados; repetido con los scripts endurecidos (sustituye al de `16eab8f`). |

Los hashes de estas evidencias están recortados a 12 caracteres para no versionar cadenas de alta entropía; una repetición del ensayo produce otros.
Las ejecuciones futuras de `ejecutar.sh` y `respaldo.sh` registran `commit_base`, `arbol_de_trabajo` (si había cambios sin confirmar) y, en carga, una huella de los scripts.
