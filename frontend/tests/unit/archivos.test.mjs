import test from "node:test";
import assert from "node:assert/strict";
import { descargarFicha, importarCsv } from "../../src/services/archivos.mjs";

// Rutas, campos y parámetros tomados de la propuesta OpenAPI (docs/contratos/openapi-v1.yaml).
// Son datos de prueba: el servicio no los fija, solo los recibe como argumentos.
const RUTA_IMPORTACION = "/admin/importaciones/observaciones";
const RUTA_FICHA_LOCALIDAD = "/fichas/localidades/110079001/pdf";
const RUTA_FICHA_COMPARACION = "/fichas/comparacion/pdf";

function pedidoFalso(respuesta = null) {
  const llamadas = [];
  const request = async (ruta, opciones) => {
    llamadas.push({ ruta, opciones });
    return respuesta;
  };
  return { request, llamadas };
}

// Sustituye document, URL y setTimeout solo durante la acción, y los restaura siempre.
async function conDescargaSimulada(accion) {
  const originalDocument = globalThis.document;
  const originalCreate = URL.createObjectURL;
  const originalRevoke = URL.revokeObjectURL;
  const originalTimeout = globalThis.setTimeout;
  const descargas = [];
  const revocadas = [];
  URL.createObjectURL = () => "blob: ficha";
  URL.revokeObjectURL = (url) => { revocadas.push(url); };
  globalThis.setTimeout = (callback) => { callback(); return 0; };
  globalThis.document = {
    createElement: () => ({
      click() { descargas.push({ href: this.href, name: this.download }); },
    }),
  };
  try {
    await accion();
  } finally {
    globalThis.document = originalDocument;
    URL.createObjectURL = originalCreate;
    URL.revokeObjectURL = originalRevoke;
    globalThis.setTimeout = originalTimeout;
  }
  return { descargas, revocadas };
}

test("importa CSV multipart con la ruta y el campo recibidos", async () => {
  const { request, llamadas } = pedidoFalso({ insertadas: 1 });
  const file = new Blob(["clave_localidad,nombre_localidad\n"], { type: "text/csv" });
  const result = await importarCsv(request, RUTA_IMPORTACION, "archivo", file);
  assert.deepEqual(result, { insertadas: 1 });
  assert.equal(llamadas[0].ruta, RUTA_IMPORTACION);
  assert.equal(llamadas[0].opciones.method, "POST");
  assert.equal(llamadas[0].opciones.body.get("archivo").type, "text/csv");
});

test("importarCsv rechaza un archivo ausente sin enviar la petición", async () => {
  for (const archivo of [undefined, null, "clave_localidad\n"]) {
    const { request, llamadas } = pedidoFalso();
    await assert.rejects(
      importarCsv(request, RUTA_IMPORTACION, "archivo", archivo),
      TypeError,
    );
    assert.equal(llamadas.length, 0);
  }
});

test("importarCsv rechaza un nombre de campo vacío y rutas con query", async () => {
  const file = new Blob(["x"], { type: "text/csv" });
  const { request, llamadas } = pedidoFalso();
  await assert.rejects(importarCsv(request, RUTA_IMPORTACION, "", file), TypeError);
  await assert.rejects(importarCsv(request, `${RUTA_IMPORTACION}?x=1`, "archivo", file), TypeError);
  assert.equal(llamadas.length, 0);
});

test("descarga la ficha individual con los parámetros recibidos", async () => {
  const blob = new Blob(["%PDF-"], { type: "application/pdf" });
  const { request, llamadas } = pedidoFalso(blob);
  const { descargas, revocadas } = await conDescargaSimulada(() =>
    descargarFicha(request, RUTA_FICHA_LOCALIDAD, { periodo: 2020 }, "ficha.pdf"));
  assert.equal(llamadas[0].ruta, `${RUTA_FICHA_LOCALIDAD}?periodo=2020`);
  assert.equal(llamadas[0].opciones.pdf, true);
  assert.deepEqual(descargas, [{ href: "blob: ficha", name: "ficha.pdf" }]);
  assert.deepEqual(revocadas, ["blob: ficha"]);
});

test("descarga la ficha comparativa con localidad A, B y periodo en el orden recibido", async () => {
  const blob = new Blob(["%PDF-"], { type: "application/pdf" });
  const { request, llamadas } = pedidoFalso(blob);
  await conDescargaSimulada(() => descargarFicha(
    request,
    RUTA_FICHA_COMPARACION,
    { localidad_a: "110079001", localidad_b: "110079002", periodo: 2020 },
    "ficha-comparacion.pdf",
  ));
  assert.equal(
    llamadas[0].ruta,
    `${RUTA_FICHA_COMPARACION}?localidad_a=110079001&localidad_b=110079002&periodo=2020`,
  );
});

test("descargarFicha no envía parámetros ausentes como texto undefined, null o vacío", async () => {
  for (const valor of [undefined, null, ""]) {
    const { request, llamadas } = pedidoFalso(new Blob(["%PDF-"]));
    await assert.rejects(
      descargarFicha(request, RUTA_FICHA_LOCALIDAD, { periodo: valor }, "ficha.pdf"),
      TypeError,
    );
    assert.equal(llamadas.length, 0);
  }
});

test("descargarFicha rechaza rutas con query y nombre de archivo ausente", async () => {
  const { request, llamadas } = pedidoFalso(new Blob(["%PDF-"]));
  await assert.rejects(
    descargarFicha(request, `${RUTA_FICHA_LOCALIDAD}?periodo=2020`, {}, "ficha.pdf"),
    TypeError,
  );
  await assert.rejects(
    descargarFicha(request, RUTA_FICHA_LOCALIDAD, { periodo: 2020 }, undefined),
    TypeError,
  );
  assert.equal(llamadas.length, 0);
});

test("descargarFicha no guarda nada si la respuesta llega tarde tras cancelar", async () => {
  const control = new AbortController();
  const request = async () => { control.abort(); return new Blob(["%PDF-1.4"], { type: "application/pdf" }); }; // ignora la señal
  const { descargas } = await conDescargaSimulada(async () => {
    await assert.rejects(descargarFicha(request, "/fichas/x/pdf", { periodo: 2020 }, "f.pdf", control.signal), (e) => e.name === "AbortError");
  });
  assert.equal(descargas.length, 0);
});
