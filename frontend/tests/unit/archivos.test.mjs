import test from "node:test";
import assert from "node:assert/strict";
import { descargarFicha, importarCsv } from "../../src/services/archivos.mjs";

test("importa CSV multipart usando ruta y nombre de campo recibidos", async () => {
  let llamada;
  const file = new Blob(["clave_localidad,valor\n"], { type: "text/csv" });
  const result = await importarCsv(async (...args) => { llamada = args; return { aceptado: true }; }, "/admin/importacion", "archivo_csv", file);
  assert.deepEqual(result, { aceptado: true });
  assert.equal(llamada[0], "/admin/importacion");
  assert.equal(llamada[1].method, "POST");
  assert.equal(llamada[1].body.get("archivo_csv").type, "text/csv");
});

test("descarga ficha PDF sin inventar ruta ni parámetros", async () => {
  const originalDocument = globalThis.document;
  const originalCreate = URL.createObjectURL;
  const originalRevoke = URL.revokeObjectURL;
  const originalTimeout = globalThis.setTimeout;
  let descargado;
  let revocado;
  let llamada;
  URL.createObjectURL = () => "blob: ficha";
  URL.revokeObjectURL = (url) => { revocado = url; };
  globalThis.setTimeout = (callback) => { callback(); return 0; };
  globalThis.document = {
    createElement: () => ({ click() { descargado = { href: this.href, name: this.download }; } }),
  };
  try {
    const blob = new Blob(["pdf"], { type: "application/pdf" });
    await descargarFicha(async (ruta, opciones) => { llamada = { ruta, opciones }; return blob; }, "/reportes/localidad", { cvEgeo: "010070001", periodo: "2020" }, "ficha.pdf");
  } finally {
    globalThis.document = originalDocument;
    URL.createObjectURL = originalCreate;
    URL.revokeObjectURL = originalRevoke;
    globalThis.setTimeout = originalTimeout;
  }
  assert.equal(llamada.ruta, "/reportes/localidad?cvEgeo=010070001&periodo=2020");
  assert.equal(llamada.opciones.pdf, true);
  assert.deepEqual(descargado, { href: "blob: ficha", name: "ficha.pdf" });
  assert.equal(revocado, "blob: ficha");
});
