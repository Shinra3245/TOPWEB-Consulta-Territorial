import test from "node:test";
import assert from "node:assert/strict";
import { ApiError } from "../../src/services/clienteAutenticado.mjs";
import { APIError } from "../../src/services/api.mjs";
import {
  FORMULARIO_VACIO, construirAlta, construirCambio, errorDeAdmin, formularioDesdeDetalle, identidadObservacion, rutaObservacion,
  validarObservacionAdmin, validarResultadoImportacion,
} from "../../src/utils/admin.mjs";

const form = (o = {}) => ({ ...FORMULARIO_VACIO, localidad: "011000001", indicador: " POBTOT ", periodo: "2020", valor: "0", estado: "DISPONIBLE", fuente: " F1 ", ...o });

test("el alta conserva el CVEGEO con ceros, convierte números y el cero es valor", () => {
  const { cuerpo } = construirAlta(form());
  assert.deepEqual(cuerpo, { localidad: "011000001", indicador: "POBTOT", periodo: 2020, valor: 0, estado: "DISPONIBLE", fuente: "F1", nota: null });
});

test("un estado no disponible envía valor null y la nota escrita", () => {
  const { cuerpo } = construirAlta(form({ estado: "RESERVADO", valor: "", nota: "Reservado por la fuente" }));
  assert.equal(cuerpo.valor, null);
  assert.equal(cuerpo.nota, "Reservado por la fuente");
});

test("el cliente no corrige lo que no entiende: lo envía tal cual para que el servidor responda 422", () => {
  assert.equal(construirAlta(form({ valor: "1.5" })).cuerpo.valor, "1.5");
  assert.equal(construirAlta(form({ valor: "-3" })).cuerpo.valor, "-3");
  assert.equal(construirAlta(form({ valor: "1e3" })).cuerpo.valor, "1e3");
  assert.equal(construirAlta(form({ valor: "99999999999999999999" })).cuerpo.valor, "99999999999999999999");
  // NO convierte un valor escrito en un estado no disponible: el servidor decide.
  assert.equal(construirAlta(form({ estado: "SIN_DATO", valor: "5" })).cuerpo.valor, 5);
});

test("sin lo necesario para armar la solicitud no se envía nada", () => {
  const r = construirAlta(form({ localidad: "", indicador: " ", periodo: "20x0", fuente: "" }));
  assert.deepEqual(Object.keys(r.errores).sort(), ["fuente", "indicador", "localidad", "periodo"]);
  assert.equal(r.cuerpo, undefined);
  assert.ok(construirCambio(form({ localidad: "1234" })).errores.localidad);
});

test("el cambio incluye estado junto con valor y la fuente solo si se escribió", () => {
  assert.deepEqual(construirCambio(form({ fuente: "" })).cuerpo, { valor: 0, estado: "DISPONIBLE", nota: null });
  assert.equal(construirCambio(form()).cuerpo.fuente, "F1");
});

test("la ruta de una observación codifica el indicador", () => {
  assert.equal(rutaObservacion("011000001", "A/B C", "2020"), "/admin/observaciones/011000001/A%2FB%20C/2020");
});

test("la confirmación captura una clave natural válida y normaliza el periodo", () => {
  const { clave, errores } = identidadObservacion(form({ localidad: "011000001", indicador: " POBTOT ", periodo: "02020" }));
  assert.deepEqual(errores, undefined);
  assert.deepEqual(clave, { localidad: "011000001", indicador: "POBTOT", periodo: "2020" });
  assert.deepEqual(identidadObservacion(form({ indicador: " " })).errores, { indicador: "Indica la clave del indicador." });
});

const api = (status, error, message, details) => new ApiError(status, details === undefined ? { error, message } : { error, message, details });

test("errores de administración: 401, 403, 409, 503 y red", () => {
  assert.equal(errorDeAdmin(api(401, "AUTH_REQUIRED", "x")).tipo, "sesion");
  const e403 = errorDeAdmin(api(403, "FORBIDDEN", "x"));
  assert.equal(e403.tipo, "prohibido");
  assert.match(e403.mensaje, /no tiene el rol de administrador/);
  assert.match(errorDeAdmin(api(409, "CONFLICT", "Ya existe una observación.")).mensaje, /Ya existe.*No se guardó nada/);
  assert.equal(errorDeAdmin(api(503, "DEPENDENCY_UNAVAILABLE", "x")).status, 503);
  assert.equal(errorDeAdmin(api(0, "CONNECTION_ERROR", "sin red")).tipo, "red");
  assert.equal(errorDeAdmin(new Error("boom")).tipo, "red");
  assert.match(errorDeAdmin(api(413, "FILE_TOO_LARGE", "x")).mensaje, /ninguna fila/);
  assert.match(errorDeAdmin(api(415, "UNSUPPORTED_MEDIA_TYPE", "x")).mensaje, /CSV/);
});

test("422 de formulario: errores por campo; lo que no es de un campo va al resumen", () => {
  const r = errorDeAdmin(api(422, "VALIDATION_ERROR", "x", [
    { loc: ["body", "valor"], msg: "Input should be a valid integer" },
    { loc: ["body", "periodo"], msg: "Input should be >= 1900" },
    { loc: ["body"], msg: "Value error, El estado DISPONIBLE exige un valor" },
  ]));
  assert.equal(r.tipo, "validacion");
  assert.equal(r.campos.valor, "Input should be a valid integer");
  assert.equal(r.campos.periodo, "Input should be >= 1900");
  assert.ok(r.campos.body);
});

test("422 de importación: filas con línea, columna y código; todo se rechazó", () => {
  const filas = [{ fila: 3, columna: "valor", codigo: "ESTADO_VALOR_INCONSISTENTE", mensaje: "m" }, { fila: 7, columna: null, codigo: "DUPLICADO_EN_BD", mensaje: "d" }];
  const r = errorDeAdmin(api(422, "VALIDATION_ERROR", "El archivo contiene errores; no se guardó ninguna fila.", filas));
  assert.equal(r.tipo, "filas");
  assert.equal(r.rollback, true);
  assert.deepEqual(r.filas.map((f) => f.fila), [3, 7]);
});

test("respuestas de éxito inválidas no se muestran como «guardado»", () => {
  assert.throws(() => validarObservacionAdmin({ x: 1 }), (e) => e instanceof APIError && e.code === "INVALID_RESPONSE");
  assert.throws(() => validarResultadoImportacion({ insertadas: -1 }), APIError);
  assert.throws(() => validarResultadoImportacion({ insertadas: "3" }), APIError);
  assert.deepEqual(validarResultadoImportacion({ insertadas: 0 }), { insertadas: 0 });
  assert.equal(validarObservacionAdmin({ localidad: "011000001", indicador: "I", estado: "DISPONIBLE", valor: 0 }).valor, 0);
});

test("el formulario se rellena desde el detalle leído del servidor y devuelve null si no existe", () => {
  const loc = { id: 1, clave_oficial: "011000001", nombre: "L", municipio: "M", latitud: null, longitud: null };
  const o = { indicador: "POBTOT", unidad: "persona", universo: "U", periodo: 2020, valor: 0, estado: "DISPONIBLE", fuente: "F1", nota: null };
  const detalle = { periodo: 2020, localidad: loc, observaciones: [o], fuentes: [{ codigo: "F1", institucion: "I", titulo: "T" }] };
  const f = formularioDesdeDetalle(detalle, "011000001", "POBTOT", 2020);
  assert.deepEqual(f, { localidad: "011000001", indicador: "POBTOT", periodo: "2020", estado: "DISPONIBLE", valor: "0", fuente: "F1", nota: "" });
  assert.equal(formularioDesdeDetalle(detalle, "011000001", "OTRO", 2020), null);
});
