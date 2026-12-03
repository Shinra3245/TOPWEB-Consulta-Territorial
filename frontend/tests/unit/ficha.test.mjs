import test from "node:test";
import assert from "node:assert/strict";
import { APIError } from "../../src/services/api.mjs";
import {
  PERIODO, estadoDeFicha, nombrePdfComparacion, nombrePdfDetalle, rutaComparacion, rutaDetalle, validarComparacion, validarDetalle,
} from "../../src/utils/ficha.mjs";

const loc = (clave, nombre = "L") => ({ id: Number(clave), clave_oficial: clave, nombre, municipio: "Celaya", latitud: null, longitud: null });
const obs = (o = {}) => ({ indicador: "IND_A", unidad: "persona", universo: "U", periodo: 2020, valor: 0, estado: "DISPONIBLE", fuente: "F1", nota: null, ...o });
const fuente = { codigo: "F1", institucion: "I", titulo: "T", enlace: null, edicion: null, fecha_consulta: "2026-01-02" };
const detalle = (o = {}) => ({ periodo: 2020, localidad: loc("011000001"), observaciones: [obs()], fuentes: [fuente], ...o });

test("rutas y nombres de archivo siguen el contrato, con periodo explícito y CVEGEO con ceros", () => {
  assert.equal(PERIODO, 2020);
  assert.equal(rutaDetalle("011000001"), "/localidades/011000001?periodo=2020");
  assert.equal(rutaComparacion("011000001", "011000002"), "/comparaciones?localidad_a=011000001&localidad_b=011000002&periodo=2020");
  assert.equal(nombrePdfDetalle("011000001"), "ficha-011000001-2020.pdf");
  assert.equal(nombrePdfComparacion("011000001", "011000002"), "ficha-comparacion-011000001-011000002-2020.pdf");
});

test("el detalle válido conserva el cero y los estados no disponibles con valor nulo", () => {
  const d = validarDetalle(detalle({ observaciones: [obs(), obs({ indicador: "IND_B", valor: null, estado: "RESERVADO", nota: "x" })] }), "011000001");
  assert.equal(d.observaciones[0].valor, 0);
  assert.equal(d.observaciones[1].valor, null);
});

test("respuestas que violan el contrato se rechazan como INVALID_RESPONSE", () => {
  const casos = {
    "periodo distinto": detalle({ periodo: 2010 }),
    "otra localidad": detalle({ localidad: loc("011000002") }),
    "DISPONIBLE sin valor": detalle({ observaciones: [obs({ valor: null })] }),
    "DISPONIBLE negativo": detalle({ observaciones: [obs({ valor: -1 })] }),
    "DISPONIBLE decimal": detalle({ observaciones: [obs({ valor: 1.5 })] }),
    "DISPONIBLE texto": detalle({ observaciones: [obs({ valor: "3" })] }),
    "reservado con cero": detalle({ observaciones: [obs({ estado: "RESERVADO", valor: 0 })] }),
    "estado desconocido": detalle({ observaciones: [obs({ estado: "OTRO", valor: null })] }),
    "sin universo": detalle({ observaciones: [obs({ universo: "" })] }),
    "indicador repetido": detalle({ observaciones: [obs(), obs()] }),
    "fuente no incluida": detalle({ observaciones: [obs({ fuente: "F9" })] }),
    "periodo de observación": detalle({ observaciones: [obs({ periodo: 2019 })] }),
    "observaciones no lista": detalle({ observaciones: null }),
  };
  for (const [nombre, cuerpo] of Object.entries(casos)) {
    assert.throws(() => validarDetalle(cuerpo, "011000001"), (e) => e instanceof APIError && e.code === "INVALID_RESPONSE", nombre);
  }
  assert.throws(() => validarDetalle(null, "011000001"), APIError);
});

const comp = (o = {}) => ({
  periodo: 2020, localidad_a: loc("011000001"), localidad_b: loc("011000002"), fuentes: [fuente],
  indicadores: [{ indicador: { clave: "IND_A", descripcion: "d", unidad: "persona", universo: "U" }, a: obs(), b: null }], ...o,
});

test("la comparación acepta un lado ausente y no lo convierte en cero", () => {
  const c = validarComparacion(comp(), "011000001", "011000002");
  assert.equal(c.indicadores[0].b, null);
  assert.equal(c.indicadores[0].a.valor, 0);
});

test("la comparación rechaza unidades o universos distintos entre indicador y observación", () => {
  const malo = comp();
  malo.indicadores[0].a = obs({ universo: "OTRO" });
  assert.throws(() => validarComparacion(malo, "011000001", "011000002"), (e) => e.code === "INVALID_RESPONSE");
  const malo2 = comp({ localidad_b: loc("011000003") });
  assert.throws(() => validarComparacion(malo2, "011000001", "011000002"), (e) => e.code === "INVALID_RESPONSE");
});

test("estadoDeFicha distingue 401, 403, 404, 400, 503 y red", () => {
  const e = (status, code) => new APIError("m", code, status);
  assert.equal(estadoDeFicha(e(401, "AUTH_INVALID")).estado, "auth_required");
  assert.equal(estadoDeFicha(e(403, "FORBIDDEN")).estado, "forbidden");
  assert.equal(estadoDeFicha(e(404, "NOT_FOUND")).estado, "no_encontrada");
  assert.equal(estadoDeFicha(e(404, "PERIODO_NOT_FOUND")).estado, "periodo_sin_datos");
  assert.equal(estadoDeFicha(e(400, "INVALID_COMPARISON")).estado, "comparacion_invalida");
  assert.equal(estadoDeFicha(e(503, "DEPENDENCY_UNAVAILABLE")).estado, "dependency_unavailable");
  assert.equal(estadoDeFicha(e(0, "CONNECTION_ERROR")).estado, "error");
});

import { enlaceSeguro } from "../../src/utils/ficha.mjs";

test("enlaceSeguro acepta el enlace oficial y http/https válidos", () => {
  const oficial = "https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/iter/iter_11_cpv2020_csv.zip";
  assert.equal(enlaceSeguro(oficial), oficial);
  assert.equal(enlaceSeguro("  http://ejemplo.invalid/ruta?x=1  "), "http://ejemplo.invalid/ruta?x=1");
  assert.equal(enlaceSeguro("HTTPS://Ejemplo.INVALID/a"), "https://ejemplo.invalid/a");
});

test("enlaceSeguro rechaza javascript:, data:, vbscript:, file:, relativos, credenciales y basura", () => {
  const malos = [
    "javascript:alert(1)", "JaVaScRiPt:alert(1)", "  javascript:alert(1)", "java\nscript:alert(1)", "java\tscript:alert(1)",
    "data:text/html,<script>alert(1)</script>", "vbscript:msgbox(1)", "file:///etc/passwd", "blob:https://x/1",
    "ftp://ejemplo.invalid/a", "//ejemplo.invalid/a", "/ruta/relativa", "ejemplo.invalid", "not a url", "",
    "   ", "https://", "https://usuario:clave@ejemplo.invalid/", "https://usuario@ejemplo.invalid/",
    "https://ejemplo.invalid/" + "a".repeat(2000), null, undefined, 42, {}, ["https://ejemplo.invalid"],
  ];
  for (const m of malos) assert.equal(enlaceSeguro(m), null, String(m).slice(0, 40));
});
