# Fuentes y calidad de datos — borrador de Jesus

Estado: inventario inicial y contrato de ejemplo preparados; selección de localidades, consulta actual del diccionario y validación de datos pendientes. Este repositorio no incluye datos reales de localidades.

## Fuentes previstas

| Fuente | Uso previsto | Referencia | Estado actual |
| --- | --- | --- | --- |
| INEGI, Censo de Población y Vivienda 2020 | Contexto del programa y periodo. | [Página del programa](https://www.inegi.org.mx/programas/ccpv/2020/) | Prevista; registrar revisión de Jesus. |
| INEGI, ITER 2020 Guanajuato | Localidades, coordenadas, indicadores y diccionario. | [Paquete CSV, diccionario y metadatos](https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/iter/iter_11_cpv2020_csv.zip) | Prevista; no equivale a datos cargados o selección validada. |

## Indicadores iniciales

| Clave | Descripción prevista | Unidad | Periodo | Verificación pendiente |
| --- | --- | --- | --- | --- |
| POBTOT | Población total | Persona | 2020 | Definición y convenciones del diccionario. |
| VIVPAR_HAB | Viviendas particulares habitadas | Vivienda | 2020 | Universo y notas metodológicas. |
| VPH_C_ELEC | Viviendas particulares habitadas con energía eléctrica | Vivienda | 2020 | Universo, exclusiones y valores reservados. |

No derivar porcentajes sin verificar numerador y denominador. Los tres indicadores describen contexto; no permiten emitir dictámenes sobre construcción o riesgo.

## Selección propuesta de las 20 localidades

1. Identificar registros de localidad del municipio de Celaya mediante claves oficiales; excluir totales agregados que no sean localidades.
2. Revisar claves y coordenadas válidas para el mapa; documentar el criterio de selección.
3. Acordar 20 localidades, registrando los faltantes de sus indicadores sin sustituirlos por cero.
4. Completar un inventario con nombre, clave, fuente, periodo y estado. La lista definitiva sigue pendiente.

## Contrato CSV de diseño

Ejemplo **totalmente ficticio**, no para importar en producción ni presentar como información de Celaya:

```csv
clave_localidad,nombre_localidad,indicador,periodo,unidad,valor,estado,fuente
DEMO-A,Localidad ficticia A,POBTOT,2020,persona,0,DISPONIBLE,DEMO-SIN-VALIDEZ
DEMO-A,Localidad ficticia A,VIVPAR_HAB,2020,vivienda,,SIN_DATO,DEMO-SIN-VALIDEZ
```

Esta muestra ilustra que cero es un valor y una celda vacía tiene un estado. La clave `DEMO-A` no es una clave oficial y debe rechazarse para la carga real. Es un contrato preliminar, no un importador ejecutable.

## Checklist de Jesus

- [ ] Registrar fecha de consulta y ruta del diccionario revisado, sin subir muestras privadas.
- [ ] Confirmar las tres definiciones, unidades y tratamiento de reservas/faltantes.
- [ ] Definir y justificar las 20 localidades; no copiar la selección de ATLAS sin revisar procedencia y alcance.
- [ ] Comprobar claves únicas, periodo, coordenadas, valores no negativos y coherencia de estado/valor.
- [ ] Documentar que no hay resultados cargados ni validación territorial profesional concluida.
- [ ] Contrastar diccionario y modelo con Omar; etiquetas y ficha con Andres; abrir PR.
