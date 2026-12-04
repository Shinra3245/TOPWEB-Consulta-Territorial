"""Cruce experimental CLEU 2014 e ITER 2020; no realiza descargas ni inferencias."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import zipfile
from collections import Counter
from pathlib import Path

MUNICIPIOS = {'11007', '11017'}
CLEU_MEMBER = 'resloc_11csv14.csv'
ITER_MEMBER = 'iter_11_cpv2020/conjunto_de_datos/conjunto_de_datos_iter_11CSV20.csv'
COLUMNAS = ['cvegeo', 'cve_mun', 'altitud_m', 'pobtot', 'vivpar_hab', 'vph_c_elec', 'riesgo_inundacion_2014']


def sha(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def leer(ruta, miembro, encoding):
    if zipfile.is_zipfile(ruta):
        with zipfile.ZipFile(ruta) as z:
            nombres = [n for n in z.namelist() if n == miembro or (miembro == CLEU_MEMBER and n.rsplit('/', 1)[-1] == miembro)]
            if len(nombres) != 1:
                raise ValueError(f'Miembro ausente o ambiguo: {miembro}')
            contenido = z.read(nombres[0])
    else:
        contenido = ruta.read_bytes()
    lector = csv.DictReader(io.StringIO(contenido.decode(encoding), newline=''), strict=True)
    if not lector.fieldnames or len(set(lector.fieldnames)) != len(lector.fieldnames):
        raise ValueError('Cabecera ausente o duplicada')
    return lector.fieldnames, list(lector)


def indexar(filas, origen, columnas):
    requeridas = {'ENT', 'MUN', 'LOC', 'CVEGEO', 'INUNDACION'} if origen == 'CLEU' else {'ENTIDAD', 'MUN', 'LOC', 'ALTITUD', 'POBTOT', 'VIVPAR_HAB', 'VPH_C_ELEC'}
    if not requeridas.issubset(columnas):
        raise ValueError(f'{origen}: faltan columnas {sorted(requeridas - set(columnas))}')
    datos, conteo = {}, Counter()
    for num, r in enumerate(filas, 2):
        if None in r or any(v is None for v in r.values()):
            raise ValueError(f'{origen} fila {num}: cantidad de columnas inválida')
        ent = r['ENT' if origen == 'CLEU' else 'ENTIDAD'].strip()
        mun, loc = r['MUN'].strip(), r['LOC'].strip()
        if not re.fullmatch(r'[0-9]{2}', ent) or not re.fullmatch(r'[0-9]{3}', mun) or not re.fullmatch(r'[0-9]{4}', loc):
            raise ValueError(f'{origen} fila {num}: clave inválida')
        clave = ent + mun + loc
        if origen == 'CLEU' and r['CVEGEO'].strip() != clave:
            raise ValueError(f'{origen} fila {num}: CVEGEO inconsistente')
        conteo['filas_total'] += 1
        if ent + mun not in MUNICIPIOS:
            conteo['otros_municipios'] += 1
            continue
        if loc in {'0000', '9998', '9999'}:
            conteo['totales_y_no_especificadas'] += 1
            continue
        if clave in datos:
            raise ValueError(f'{origen}: clave duplicada {clave}')
        if origen == 'CLEU' and r['INUNDACION'].strip() not in {'Con daño', 'Sin daño', ''}:
            raise ValueError(f'{origen} fila {num}: etiqueta desconocida')
        if origen == 'ITER':
            for col in ('ALTITUD', 'POBTOT', 'VIVPAR_HAB', 'VPH_C_ELEC'):
                v = r[col].strip()
                if v not in {'', '*', 'N/D'} and not re.fullmatch(r'[0-9]+', v):
                    raise ValueError(f'{origen} fila {num}: {col} inválido')
        datos[clave] = r
    conteo['localidades_seleccionadas'] = len(datos)
    return datos, conteo


def cruzar(cleu, iter_):
    ccols, cf = leer(cleu, CLEU_MEMBER, 'cp1252')
    icols, inf = leer(iter_, ITER_MEMBER, 'utf-8-sig')
    c, cc = indexar(cf, 'CLEU', ccols)
    i, ic = indexar(inf, 'ITER', icols)
    claves = sorted(c.keys() & i.keys())
    resultado, faltantes = [], Counter()
    etiquetas = {'Con daño': '1', 'Sin daño': '0', '': ''}
    for clave in claves:
        etiqueta = c[clave]['INUNDACION'].strip()
        if etiqueta not in etiquetas:
            raise ValueError(f'CLEU {clave}: etiqueta desconocida {etiqueta!r}')
        fila = {'cvegeo': clave, 'cve_mun': clave[:5], 'riesgo_inundacion_2014': etiquetas[etiqueta]}
        for origen, destino in [('ALTITUD', 'altitud_m'), ('POBTOT', 'pobtot'), ('VIVPAR_HAB', 'vivpar_hab'), ('VPH_C_ELEC', 'vph_c_elec')]:
            valor = i[clave][origen].strip()
            if valor in {'', '*', 'N/D'}:
                faltantes[destino] += 1
                valor = ''
            elif not re.fullmatch(r'[0-9]+', valor):
                raise ValueError(f'ITER {clave}: {origen} inválido {valor!r}')
            fila[destino] = valor
        resultado.append(fila)
    resumen = {'sha256_cleu': sha(cleu), 'sha256_iter': sha(iter_), 'cleu': dict(cc), 'iter': dict(ic), 'solo_cleu': len(c.keys() - i.keys()), 'solo_iter': len(i.keys() - c.keys()), 'cruce': len(claves), 'etiquetas_por_municipio': dict(Counter(f"{x['cve_mun']}:{x['riesgo_inundacion_2014'] or 'faltante'}" for x in resultado)), 'faltantes_numericos': dict(faltantes)}
    return resultado, resumen


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--cleu', type=Path, required=True)
    p.add_argument('--iter', type=Path, required=True)
    p.add_argument('--salida', type=Path, required=True)
    a = p.parse_args()
    filas, resumen = cruzar(a.cleu, a.iter)
    with a.salida.open('x', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNAS, lineterminator='\n')
        w.writeheader()
        w.writerows(filas)
    resumen['sha256_salida'] = sha(a.salida)
    print(json.dumps(resumen, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
