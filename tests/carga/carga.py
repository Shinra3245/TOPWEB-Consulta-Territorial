"""Ensayo de carga: N usuarios virtuales concurrentes (hilos con conexión persistente, ciclo cerrado sin pausa).

Mide por separado catálogo, detalle, comparación, PDF de detalle y PDF de comparación, y una fase mixta.
Cada fase dura `--segundos`; las latencias son de extremo a extremo vistas por el cliente (misma máquina).
Solo biblioteca estándar. Uso: python carga.py --base http://127.0.0.1:8020 --tokens tokens.json --segundos 30 --salida r.json
"""
import argparse
import http.client
import json
import math
import random
import statistics
import threading
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

PERIODO = 2020


def percentil(ordenado, p):
    if not ordenado:
        return None
    k = max(0, min(len(ordenado) - 1, math.ceil(p / 100 * len(ordenado)) - 1))  # rango más cercano (nearest-rank)
    return ordenado[k]


class Usuario(threading.Thread):
    def __init__(self, base, token, claves, fase, fin, semilla, pausa=None):
        super().__init__(daemon=True)
        u = urlparse(base)
        self.host, self.puerto = u.hostname, u.port
        self.h = {"Authorization": f"Bearer {token}", "Accept": "*/*"}
        self.claves, self.fase, self.fin = claves, fase, fin
        self.rng = random.Random(semilla)
        self.pausa = pausa  # (mín, máx) segundos de «lectura» entre solicitudes; None = ciclo cerrado sin pausa
        self.muestras = []  # (operacion, ms, ok)
        self.con = None

    def _con(self):
        if self.con is None:
            self.con = http.client.HTTPConnection(self.host, self.puerto, timeout=60)
        return self.con

    def pedir(self, op):
        a, b = self.rng.sample(self.claves, 2)
        ruta, pdf = {
            "catalogo": (f"/api/v1/localidades", False),
            "detalle": (f"/api/v1/localidades/{a}?periodo={PERIODO}", False),
            "comparacion": (f"/api/v1/comparaciones?localidad_a={a}&localidad_b={b}&periodo={PERIODO}", False),
            "pdf_detalle": (f"/api/v1/fichas/localidades/{a}/pdf?periodo={PERIODO}", True),
            "pdf_comparacion": (f"/api/v1/fichas/comparacion/pdf?localidad_a={a}&localidad_b={b}&periodo={PERIODO}", True),
        }[op]
        t0 = time.perf_counter()
        ok = False
        try:
            c = self._con()
            c.request("GET", ruta, headers=self.h)
            r = c.getresponse()
            cuerpo = r.read()
            ok = r.status == 200 and (cuerpo[:5] == b"%PDF-" if pdf else cuerpo[:1] in (b"{", b"["))
            if r.status != 200:
                self.con = None
        except Exception:
            self.con = None
        self.muestras.append((op, (time.perf_counter() - t0) * 1000, ok))

    def run(self):
        ops = self.fase
        while time.perf_counter() < self.fin:
            self.pedir(self.rng.choices([o for o, _ in ops], [w for _, w in ops])[0] if isinstance(ops[0], tuple) else ops[0])
            if self.pausa:
                time.sleep(self.rng.uniform(*self.pausa))


def fase(nombre, ops, base, tokens, claves, segundos, concurrencia, pausa=None):
    fin = time.perf_counter() + segundos
    us = [Usuario(base, tokens[i % len(tokens)], claves, ops, fin, 1000 + i, pausa) for i in range(concurrencia)]
    t0 = time.perf_counter()
    for u in us:
        u.start()
    for u in us:
        u.join()
    dur = time.perf_counter() - t0
    out = {"fase": nombre, "duracion_s": round(dur, 1), "usuarios": concurrencia, "operaciones": {}}
    todas = [m for u in us for m in u.muestras]
    for op in sorted({m[0] for m in todas}):
        ms = sorted(m[1] for m in todas if m[0] == op and m[2])
        total = sum(1 for m in todas if m[0] == op)
        out["operaciones"][op] = {
            "solicitudes": total, "errores": total - len(ms), "rps": round(total / dur, 1),
            "p50_ms": round(percentil(ms, 50), 1) if ms else None, "p95_ms": round(percentil(ms, 95), 1) if ms else None,
            "p99_ms": round(percentil(ms, 99), 1) if ms else None, "max_ms": round(ms[-1], 1) if ms else None,
            "media_ms": round(statistics.fmean(ms), 1) if ms else None,
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True); ap.add_argument("--tokens", required=True)
    ap.add_argument("--segundos", type=int, default=30); ap.add_argument("--usuarios", type=int, default=20)
    ap.add_argument("--calentamiento", type=int, default=5); ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import seguridad
    seguridad.exigir_base_http_local(a.base)  # ANTES de leer los tokens: nunca se envían fuera de loopback
    tokens = json.load(open(a.tokens))
    u = urlparse(a.base)
    c = http.client.HTTPConnection(u.hostname, u.port, timeout=30)
    c.request("GET", "/api/v1/localidades", headers={"Authorization": f"Bearer {tokens[0]}"})
    lista = json.loads(c.getresponse().read())["localidades"]
    claves = [l["clave_oficial"] for l in lista]
    res = {"localidades_en_catalogo": len(claves), "fases": []}
    fase("calentamiento", [("catalogo", 1), ("detalle", 1), ("comparacion", 1), ("pdf_detalle", 1), ("pdf_comparacion", 1)], a.base, tokens, claves, a.calentamiento, a.usuarios)
    for op in ("catalogo", "detalle", "comparacion", "pdf_detalle", "pdf_comparacion"):
        res["fases"].append(fase(op, [op], a.base, tokens, claves, a.segundos, a.usuarios))
    mixta = [("catalogo", 20), ("detalle", 45), ("comparacion", 25), ("pdf_detalle", 6), ("pdf_comparacion", 4)]
    res["fases"].append(fase("mixta_sin_pausa", mixta, a.base, tokens, claves, a.segundos * 2, a.usuarios))
    res["fases"].append(fase("mixta_con_pausa_1a3s", mixta, a.base, tokens, claves, a.segundos * 2, a.usuarios, pausa=(1.0, 3.0)))
    json.dump(res, open(a.salida, "w"), indent=1)
    for f in res["fases"]:
        for op, m in f["operaciones"].items():
            print(f"{f['fase']:16s} {op:16s} n={m['solicitudes']:6d} err={m['errores']:3d} rps={m['rps']:7.1f} p50={m['p50_ms']} p95={m['p95_ms']} p99={m['p99_ms']} max={m['max_ms']}")


if __name__ == "__main__":
    main()
