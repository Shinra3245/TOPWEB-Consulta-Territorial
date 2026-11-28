import test from "node:test";
import assert from "node:assert/strict";
import {
  observacionesParaTabla,
  resolverComparacion,
  resolverSeleccion,
  urlDeComparacion,
  urlDeSeleccion,
} from "../../src/utils/seleccion.mjs";

const localidad = { id: 7, clave_oficial: "110070001", nombre: "Localidad recibida" };
const localidadB = { id: 8, clave_oficial: "110070002", nombre: "Otra localidad" };

test("recupera una selección solo si su CVEGEO existe en el catálogo recibido", () => {
  assert.equal(resolverSeleccion("?localidad=110070001", [localidad]), localidad);
  assert.equal(resolverSeleccion("?localidad=110070002", [localidad]), null);
});

test("rechaza claves que no tienen nueve dígitos y preserva ceros", () => {
  assert.equal(resolverSeleccion("?localidad=1107", [localidad]), null);
  assert.equal(urlDeSeleccion("mapa", { clave_oficial: "010070001" }), "#/mapa?localidad=010070001");
});

test("una selección ausente o inválida genera la ruta limpia", () => {
  assert.equal(urlDeSeleccion("catalogo", null), "#/catalogo");
  assert.equal(urlDeSeleccion("catalogo", { clave_oficial: "sin-clave" }), "#/catalogo");
});

test("resuelve A/B desde el catálogo real y exige CVEGEO diferentes", () => {
  const seleccion = resolverComparacion("?a=110070001&b=110070002", [localidad, localidadB]);
  assert.equal(seleccion.a, localidad);
  assert.equal(seleccion.b, localidadB);
  assert.equal(seleccion.comparable, true);
  assert.equal(resolverComparacion("?a=110070001&b=110070001", [localidad]).comparable, false);
  assert.equal(resolverComparacion("?a=000000001&b=110070002", [localidadB]).a, null);
});

test("la URL comparativa conserva CVEGEO como texto, incluidos ceros", () => {
  assert.equal(
    urlDeComparacion({ clave_oficial: "010070001" }, localidadB),
    "#/comparar?a=010070001&b=110070002",
  );
});

test("formatea observaciones sin convertir cero en faltante y conserva metadatos", () => {
  assert.deepEqual(observacionesParaTabla([
    { indicador: "POBTOT", periodo: 2020, valor: 0, fuente: "INEGI" },
    { indicador: "VIVPAR_HAB", periodo: 2020, valor: null, fuente: "INEGI" },
  ]), [
    { indicador: "POBTOT", periodo: 2020, fuente: "INEGI", conteo: "0" },
    { indicador: "VIVPAR_HAB", periodo: 2020, fuente: "INEGI", conteo: "Sin dato" },
  ]);
});
