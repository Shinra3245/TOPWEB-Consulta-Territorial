import test from "node:test";
import assert from "node:assert/strict";
import {
  SIN_DATO, buscarPorId, filtrarLocalidades, formatearCoordenada,
  formatearValor, normalizarLista, normalizarLocalidad, tieneCoordenadas,
} from "../../src/utils/localidades.mjs";

// Fixtures explícitamente ficticias: solo para pruebas, nunca en la app.
const FICTICIA = { id: 1, clave_oficial: "110079999", nombre: "Localidad Ficticia", municipio: "Municipio Ficticio", latitud: 1.5, longitud: -2.5 };

test("normaliza una localidad válida", () => {
  assert.deepEqual(normalizarLocalidad(FICTICIA), FICTICIA);
});
test("coordenadas null se conservan como null", () => {
  const l = normalizarLocalidad({ ...FICTICIA, latitud: null, longitud: null });
  assert.equal(l.latitud, null);
  assert.equal(tieneCoordenadas(l), false);
});
test("coordenadas 0 son válidas", () => {
  const l = normalizarLocalidad({ ...FICTICIA, latitud: 0, longitud: 0 });
  assert.equal(tieneCoordenadas(l), true);
});
test("par de coordenadas incompleto o fuera de rango se anula", () => {
  assert.equal(normalizarLocalidad({ ...FICTICIA, longitud: null }).latitud, null);
  assert.equal(normalizarLocalidad({ ...FICTICIA, latitud: 200 }).longitud, null);
  assert.equal(normalizarLocalidad({ ...FICTICIA, latitud: "20.5" }).latitud, null);
});
test("rechaza id no entero o sin nombre", () => {
  assert.equal(normalizarLocalidad({ ...FICTICIA, id: "1" }), null);
  assert.equal(normalizarLocalidad({ ...FICTICIA, id: 1.5 }), null);
  assert.equal(normalizarLocalidad({ ...FICTICIA, nombre: "  " }), null);
  assert.equal(normalizarLocalidad(null), null);
});
test("rechaza CVEGEO que no sea texto de nueve dígitos", () => {
  assert.equal(normalizarLocalidad({ ...FICTICIA, clave_oficial: "1107" }), null);
  assert.equal(normalizarLocalidad({ ...FICTICIA, clave_oficial: 110079999 }), null);
});
test("normalizarLista descarta IDs no positivos e inválidos, y elimina duplicados", () => {
  const lista = normalizarLista([{ ...FICTICIA, id: 0 }, { ...FICTICIA, id: -1 }, { ...FICTICIA, id: 1, nombre: "Otro" }, { id: "x" }, FICTICIA]);
  assert.deepEqual(lista.map((l) => l.id), [1]);
  assert.equal(lista[0].nombre, "Otro");
  assert.deepEqual(normalizarLista(undefined), []);
});
test("buscarPorId acepta número o texto y rechaza IDs no positivos", () => {
  const lista = normalizarLista([FICTICIA]);
  assert.equal(buscarPorId(lista, 0), null);
  assert.equal(buscarPorId(lista, -1), null);
  assert.equal(buscarPorId(lista, "1").id, 1);
  assert.equal(buscarPorId(lista, ""), null);
  assert.equal(buscarPorId(lista, "abc"), null);
  assert.equal(buscarPorId(lista, 99), null);
});
test("formatearValor distingue null, cero y números", () => {
  assert.equal(formatearValor(null), SIN_DATO);
  assert.equal(formatearValor(undefined), SIN_DATO);
  assert.equal(formatearValor(NaN), SIN_DATO);
  assert.equal(formatearValor("5"), SIN_DATO);
  assert.equal(formatearValor(0), "0");
  assert.equal(formatearValor(1234, { unidad: "personas" }), "1,234 personas");
});
test("formatearCoordenada", () => {
  assert.equal(formatearCoordenada(null), SIN_DATO);
  assert.equal(formatearCoordenada(0), "0.00000");
});
test("filtrarLocalidades ignora acentos y mayúsculas", () => {
  const lista = normalizarLista([{ ...FICTICIA, nombre: "Ñandú Ficticio" }]);
  assert.equal(filtrarLocalidades(lista, "nandu").length, 1);
  assert.equal(filtrarLocalidades(lista, "zzz").length, 0);
  assert.equal(filtrarLocalidades(lista, "  ").length, 1);
});
