import test from "node:test";
import assert from "node:assert/strict";
import { ApiError, crearCliente } from "../../src/services/clienteAutenticado.mjs";

test("envía Bearer en lecturas y serializa cuerpos JSON en escrituras", async () => {
  const llamadas = [];
  const request = crearCliente(async () => "token-de-prueba", async (url, options) => {
    llamadas.push({ url, options });
    return Response.json({ ok: true });
  });
  await request("/localidades");
  assert.equal(llamadas[0].options.method, "GET");
  assert.equal(llamadas[0].options.headers.Authorization, "Bearer token-de-prueba");
  await request("/localidades?periodo=2020", { method: "POST", body: { clave: "001" } });
  assert.equal(llamadas[1].url, "/api/v1/localidades?periodo=2020");
  assert.equal(llamadas[1].options.headers.Authorization, "Bearer token-de-prueba");
  assert.equal(llamadas[1].options.headers["Content-Type"], "application/json");
  assert.equal(llamadas[1].options.body, '{"clave":"001"}');
});

test("multipart deja el Content-Type al navegador y el PDF devuelve Blob", async () => {
  const form = new FormData();
  form.append("archivo", new Blob(["csv"]), "datos.csv");
  let opciones;
  const request = crearCliente(async () => "token", async (_url, init) => {
    opciones = init;
    return new Response(new Blob(["pdf"]), {
      status: 200,
      headers: { "Content-Type": "application/pdf; charset=binary" },
    });
  });
  const blob = await request("/fichas", { method: "POST", body: form, pdf: true });
  assert.equal(opciones.headers.Accept, "application/pdf");
  assert.equal("Content-Type" in opciones.headers, false);
  assert.equal(blob.type.split(";")[0], "application/pdf");
});

test("preserva errores HTTP estructurados y rechaza rutas fuera de la API", async () => {
  const request = crearCliente(async () => "token", async () =>
    Response.json({ message: "No permitido", error: "FORBIDDEN" }, { status: 403 }),
  );
  await assert.rejects(request("/admin"), (error) =>
    error instanceof ApiError && error.status === 403 && error.body.error === "FORBIDDEN",
  );
  await assert.rejects(request("/../../admin"), TypeError);
});

test("traduce fallos de red a un error recuperable de API", async () => {
  const causa = new TypeError("fetch failed");
  const request = crearCliente(async () => "token", async () => { throw causa; });
  await assert.rejects(request("/localidades"), (error) =>
    error instanceof ApiError && error.status === 0 &&
    error.body.error === "CONNECTION_ERROR" && error.cause === causa,
  );
});

test("rechaza una respuesta exitosa que no contiene JSON válido", async () => {
  const request = crearCliente(async () => "token", async () =>
    new Response("no es json", { status: 200, headers: { "Content-Type": "application/json" } }),
  );
  await assert.rejects(request("/localidades"), (error) =>
    error instanceof ApiError && error.status === 200 && error.body.error === "INVALID_RESPONSE",
  );
});

test("no envía la petición si se cancela mientras se obtiene el token", async () => {
  let resolverToken;
  let llamadas = 0;
  const request = crearCliente(
    () => new Promise((resolve) => { resolverToken = resolve; }),
    async () => { llamadas += 1; return Response.json({}); },
  );
  const controller = new AbortController();
  const pendiente = request("/localidades", { signal: controller.signal });
  controller.abort();
  resolverToken("token");
  await assert.rejects(pendiente, { name: "AbortError" });
  assert.equal(llamadas, 0);
});

test("el timeout también evita enviar la petición si vence mientras se obtiene el token", async () => {
  let llamadas = 0;
  const request = crearCliente(
    () => new Promise((resolve) => setTimeout(() => resolve("token"), 25)),
    async () => { llamadas += 1; return Response.json({}); },
  );
  await assert.rejects(request("/localidades", { timeoutMs: 5 }), { name: "TimeoutError" });
  assert.equal(llamadas, 0);
});
