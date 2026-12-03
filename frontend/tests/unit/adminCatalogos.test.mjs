import test from "node:test";
import assert from "node:assert/strict";
import { APIError } from "../../src/services/api.mjs";
import { ApiError } from "../../src/services/clienteAutenticado.mjs";
import { errorDeAdmin } from "../../src/utils/admin.mjs";
import {
  ENTIDADES, TIPOS, construirAltaCatalogo, construirCambioCatalogo, formularioDeItem, formularioVacio, rutaCatalogo, validarItem, validarLista,
} from "../../src/utils/adminCatalogos.mjs";

test("las tres entidades usan las rutas del contrato", () => {
  assert.deepEqual(TIPOS, ["localidades", "indicadores", "fuentes"]);
  assert.equal(rutaCatalogo("localidades", "011000001"), "/admin/localidades/011000001");
  assert.equal(rutaCatalogo("indicadores", "A/B C"), "/admin/indicadores/A%2FB%20C");
  assert.equal(rutaCatalogo("fuentes", "F 1"), "/admin/fuentes/F%201");
  assert.deepEqual(TIPOS.map((t) => ENTIDADES[t].lectura), ["/localidades", "/indicadores", "/fuentes"]);
});

test("alta de localidad: CVEGEO como texto con ceros, coordenadas numéricas o null", () => {
  const f = { ...formularioVacio("localidades"), clave_oficial: " 011000001 ", nombre: " Árbol ", municipio: "Celaya", latitud: "20.5", longitud: "-100.8" };
  assert.deepEqual(construirAltaCatalogo("localidades", f).cuerpo, { clave_oficial: "011000001", nombre: "Árbol", municipio: "Celaya", latitud: 20.5, longitud: -100.8 });
  const sin = construirAltaCatalogo("localidades", { ...f, latitud: "", longitud: " " }).cuerpo;
  assert.equal(sin.latitud, null); assert.equal(sin.longitud, null);
  assert.equal(construirAltaCatalogo("localidades", { ...f, latitud: "abc" }).cuerpo.latitud, "abc"); // el servidor responde 422
});

test("alta de indicador y fuente: lo vacío requerido no se corrige, lo opcional vacío es null", () => {
  assert.deepEqual(construirAltaCatalogo("indicadores", { clave: "I", descripcion: "", unidad: "u", universo: "U" }).cuerpo, { clave: "I", descripcion: "", unidad: "u", universo: "U" });
  const f = { codigo: "F", institucion: "I", titulo: "T", enlace: "", edicion: " 2020 ", fecha_consulta: "2026-01-02" };
  assert.deepEqual(construirAltaCatalogo("fuentes", f).cuerpo, { codigo: "F", institucion: "I", titulo: "T", enlace: null, edicion: "2020", fecha_consulta: "2026-01-02" });
});

test("cambio: solo lo modificado; sin cambios no hay solicitud", () => {
  const orig = { clave: "I", descripcion: "D", unidad: "u", universo: "U" };
  const f = { ...formularioDeItem("indicadores", orig), unidad: "viviendas" };
  assert.deepEqual(construirCambioCatalogo("indicadores", f, orig).cuerpo, { unidad: "viviendas" });
  const r = construirCambioCatalogo("indicadores", formularioDeItem("indicadores", orig), orig);
  assert.equal(r.cuerpo, undefined); assert.ok(r.errores._general);
});

test("cambio: no se puede vaciar un texto ya guardado (el contrato no admite null)", () => {
  const orig = { codigo: "F", institucion: "I", titulo: "T", enlace: "https://x.mx", edicion: null, fecha_consulta: "2026-01-02" };
  const f = { ...formularioDeItem("fuentes", orig), enlace: "" };
  assert.ok(construirCambioCatalogo("fuentes", f, orig).errores.enlace);
});

test("cambio de localidad: las coordenadas viajan siempre como par y pueden quedar en null", () => {
  const orig = { clave_oficial: "011000001", nombre: "A", municipio: "C", latitud: 20.5, longitud: -100.8 };
  const base = formularioDeItem("localidades", orig);
  assert.deepEqual(construirCambioCatalogo("localidades", { ...base, latitud: "21" }, orig).cuerpo, { latitud: 21, longitud: -100.8 });
  assert.deepEqual(construirCambioCatalogo("localidades", { ...base, latitud: "", longitud: "" }, orig).cuerpo, { latitud: null, longitud: null });
  assert.equal(formularioDeItem("localidades", { ...orig, latitud: null, longitud: null }).latitud, "");
});

test("validación de listas y elementos devueltos por la API", () => {
  const ind = { clave: "I", descripcion: "D", unidad: "u", universo: "U" };
  assert.deepEqual(validarLista("indicadores", { indicadores: [ind] }), [ind]);
  assert.deepEqual(validarLista("indicadores", { indicadores: [] }), []);
  for (const mal of [{}, { indicadores: "x" }, { indicadores: [{ clave: "I" }] }, { indicadores: [null] }, [ind]]) {
    assert.throws(() => validarLista("indicadores", mal), (e) => e instanceof APIError && e.code === "INVALID_RESPONSE");
  }
  assert.throws(() => validarLista("localidades", { localidades: [{ clave_oficial: "1234", nombre: "N", municipio: "M" }] }), APIError);
  assert.throws(() => validarItem("fuentes", { codigo: "F" }), APIError);
  assert.equal(validarItem("fuentes", { codigo: "F", institucion: "I", titulo: "T" }).codigo, "F");
});

test("errores de catálogo: 409 de borrado y 422 por campo", () => {
  const e409 = errorDeAdmin(new ApiError(409, { error: "CONFLICT", message: "La fuente tiene observaciones y no puede eliminarse." }));
  assert.equal(e409.tipo, "conflicto"); assert.match(e409.mensaje, /tiene observaciones/);
  const e422 = errorDeAdmin(new ApiError(422, { error: "VALIDATION_ERROR", message: "x", details: [{ loc: ["body", "fecha_consulta"], msg: "fecha futura" }, { loc: ["body", "clave_oficial"], msg: "mal" }] }));
  assert.deepEqual(Object.keys(e422.campos).sort(), ["clave_oficial", "fecha_consulta"]);
});
