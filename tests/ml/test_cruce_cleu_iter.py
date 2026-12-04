"""Casos ficticios; no sustituyen la comprobación de fuentes oficiales."""
import csv
import io
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from ml.cruce_cleu_iter import cruzar, ITER_MEMBER
from ml.experimento_inundacion import _ajustar_preprocesamiento, _metricas_binarias


def tabla(columnas, filas, encoding):
    texto = io.StringIO(newline='')
    w = csv.DictWriter(texto, fieldnames=columnas, lineterminator='\n')
    w.writeheader()
    w.writerows(filas)
    return texto.getvalue().encode(encoding)


class TestCruce(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.cleu = self.base / 'cleu.csv'
        self.iter = self.base / 'iter.zip'
        self.c = [dict(CVEGEO='110070001', ENT='11', MUN='007', LOC='0001', INUNDACION='Con daño'), dict(CVEGEO='110170001', ENT='11', MUN='017', LOC='0001', INUNDACION='Sin daño')]
        self.i = [dict(ENTIDAD='11', MUN='007', LOC='0001', ALTITUD='0', POBTOT='20', VIVPAR_HAB='*', VPH_C_ELEC='0'), dict(ENTIDAD='11', MUN='017', LOC='0001', ALTITUD='100', POBTOT='2', VIVPAR_HAB='1', VPH_C_ELEC='1'), dict(ENTIDAD='11', MUN='017', LOC='0000', ALTITUD='', POBTOT='', VIVPAR_HAB='', VPH_C_ELEC='')]
        self.guardar()

    def guardar(self):
        self.cleu.write_bytes(tabla(list(self.c[0]), self.c, 'cp1252'))
        with zipfile.ZipFile(self.iter, 'w') as z:
            z.writestr(ITER_MEMBER, tabla(list(self.i[0]), self.i, 'utf-8'))

    def test_conteos_ceros_y_supresion(self):
        filas, calidad = cruzar(self.cleu, self.iter)
        self.assertEqual(len(filas), 2)
        self.assertEqual((filas[0]['altitud_m'], filas[0]['vivpar_hab'], filas[0]['vph_c_elec']), ('0', '', '0'))
        self.assertEqual(calidad['iter']['totales_y_no_especificadas'], 1)
        self.assertEqual(calidad['faltantes_numericos']['vivpar_hab'], 1)
        self.assertEqual(calidad['etiquetas_por_municipio'], {'11007:1': 1, '11017:0': 1})

    def test_rechaza_duplicados_clave_etiqueta_y_numero_invalidos(self):
        for caso in ('duplicado', 'clave', 'unicode', 'etiqueta', 'numero', 'columna'):
            with self.subTest(caso=caso):
                self.setUp()
                if caso == 'duplicado': self.c.append(self.c[0].copy())
                if caso == 'clave': self.c[0]['CVEGEO'] = '110170001'
                if caso == 'unicode': self.i[0]['LOC'] = '٠٠٠١'
                if caso == 'etiqueta': self.c[0]['INUNDACION'] = 'desconocida'
                if caso == 'numero': self.i[0]['POBTOT'] = 'NaN'
                if caso == 'columna':
                    for r in self.i: del r['POBTOT']
                self.guardar()
                with self.assertRaises(ValueError): cruzar(self.cleu, self.iter)

    def test_salida_existente_incluida_entrada_y_enlace_simbolico(self):
        enlace = self.base / 'enlace.csv'
        enlace.symlink_to(self.cleu)
        for destino in (self.cleu, enlace):
            antes = self.cleu.read_bytes()
            p = subprocess.run([sys.executable, 'ml/cruce_cleu_iter.py', '--cleu', str(self.cleu), '--iter', str(self.iter), '--salida', str(destino)], capture_output=True)
            self.assertNotEqual(p.returncode, 0)
            self.assertEqual(self.cleu.read_bytes(), antes)

    def test_ajuste_solo_entrenamiento_y_metricas(self):
        train = [{'x': '0'}, {'x': '2'}, {'x': ''}]
        columnas, medianas, medias, _ = _ajustar_preprocesamiento(train, ['x'])
        self.assertEqual((columnas, medianas['x'], medias[0]), (['x'], 1, 1))
        self.assertEqual(_metricas_binarias([1]*18 + [0]*6, [1]*2 + [0]*16 + [1]*6)['precision'], 0.25)
        self.assertEqual(_metricas_binarias([1]*18 + [0]*6, [1]*2 + [0]*16 + [1]*6)['recall'], 0.1111)
        with self.assertRaises(ValueError): _metricas_binarias([1, 0], [1])


if __name__ == '__main__': unittest.main()
