import test from "node:test";
import assert from "node:assert/strict";
import { ApiError, crearCliente } from "../../src/services/clienteAutenticado.mjs";
import { APIError, esNoConfigurada } from "../../src/services/api.mjs";

// AbortSignal.timeout no mantiene vivo el proceso en Node: el vigía evita que
// node:test termine con una promesa pendiente mientras se espera el timeout.
async function vivo(promesa) {
  const vigia = setTimeout(() => {}, 5000);
  try {
    return await promesa;
  } finally {
    clearTimeout(vigia);
  }
}

// fetch falso que respeta la señal, como el real: rechaza al abortarse.
function fetchQueEspera() {
  return (_url, init) => new Promise((_resolve, reject) => {
    init.signal.addEventListener("abort", () => reject(init.signal.reason));
  });
}

function cuerpoQueEspera(signal) {
  return new ReadableStream({
    start(controller) {
      signal.addEventListener("abort", () => controller.error(signal.reason));
    },
  });
}

test("envía Bearer en lecturas y serializa cuerpos JSON en escrituras", async () => {
  const llamadas = [];
  const request = crearCliente(async () => "token-de-prueba", async (url, options) => {
    llamadas.push({ url, options });
    return Response.json({ ok: true });
  });
  await request("/localidades");
  assert.equal(llamadas[0].options.method, "GET");
  assert.equal(llamadas[0].options.headers.Authorization, "Bearer token-de-prueba");
  assert.equal(llamadas[0].options.redirect, "error");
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
    return new Response(new Blob(["%PDF-1.7\n"]), {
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
  await assert.rejects(request("/%2e%2e/admin"), TypeError);
  await assert.rejects(request("localidades"), TypeError);
});

test("una ruta con doble barra permanece relativa y bajo /api/v1", async () => {
  let destino;
  const request = crearCliente(async () => "token", async (url) => {
    destino = url;
    return Response.json({});
  });
  await request("//otro-origen.invalid/x");
  assert.equal(destino.startsWith("/api/v1/"), true);
});

test("traduce fallos de red a un error recuperable de API", async () => {
  const causa = new TypeError("fetch failed");
  const request = crearCliente(async () => "token", async () => { throw causa; });
  await assert.rejects(request("/localidades"), (error) =>
    error instanceof ApiError && error.status === 0 &&
    error.body.error === "CONNECTION_ERROR" && error.cause === causa,
  );
});

test("un corte de red al leer un cuerpo exitoso es CONNECTION_ERROR, no un TypeError crudo", async () => {
  const request = crearCliente(async () => "token", async () =>
    new Response(new ReadableStream({
      pull(controller) { controller.error(new TypeError("terminated")); },
    }), { status: 200, headers: { "Content-Type": "application/json" } }),
  );
  await assert.rejects(request("/localidades"), (error) =>
    error instanceof ApiError && error.body.error === "CONNECTION_ERROR",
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

test("un error HTTP sin JSON conserva el estado y entrega un cuerpo utilizable", async () => {
  const request = crearCliente(async () => "token", async () => new Response("boom", { status: 500 }));
  await assert.rejects(request("/localidades"), (error) =>
    error instanceof ApiError && error.status === 500 &&
    error.body !== null && error.body.error === "API_ERROR",
  );
});

test("los errores autenticados comparten el contrato APIError del cliente público", async () => {
  const request = crearCliente(async () => "token", async () =>
    Response.json({ error: "NOT_CONFIGURED", message: "Pendiente." }, { status: 503 }),
  );
  await assert.rejects(request("/localidades"), (error) =>
    error instanceof ApiError && error instanceof APIError &&
    error.code === "NOT_CONFIGURED" && esNoConfigurada(error),
  );
});

test("un 401 del servidor (token vencido o inválido) se propaga sin reintentos automáticos", async () => {
  let intentos = 0;
  const request = crearCliente(async () => "token-vencido", async () => {
    intentos += 1;
    return Response.json({ error: "AUTH_REQUIRED", message: "Sesión vencida." }, { status: 401 });
  });
  await assert.rejects(request("/localidades"), (error) =>
    error instanceof ApiError && error.status === 401 && error.body.error === "AUTH_REQUIRED",
  );
  assert.equal(intentos, 1);
});

test("sin token no se llama a la red y se responde 401 con código", async () => {
  let llamadas = 0;
  const request = crearCliente(async () => null, async () => {
    llamadas += 1;
    return Response.json({});
  });
  await assert.rejects(request("/localidades", { method: "POST", body: {} }), (error) =>
    error instanceof ApiError && error.status === 401 && error.body.error === "AUTH_REQUIRED",
  );
  assert.equal(llamadas, 0);
});

test("si el proveedor de token falla, no se envía la petición y el error es recuperable", async () => {
  let llamadas = 0;
  const request = crearCliente(async () => { throw new Error("proveedor caído"); }, async () => {
    llamadas += 1;
    return Response.json({});
  });
  await assert.rejects(request("/localidades"), (error) =>
    error instanceof ApiError && error.status === 401 &&
    error.body.error === "AUTH_TOKEN_UNAVAILABLE",
  );
  assert.equal(llamadas, 0);
});

test("un GET con cuerpo es un error de programación y no se informa como fallo de conexión", async () => {
  let llamadas = 0;
  const request = crearCliente(async () => "token", async () => {
    llamadas += 1;
    return Response.json({});
  });
  await assert.rejects(request("/localidades", { body: { a: 1 } }), TypeError);
  assert.equal(llamadas, 0);
});

test("timeoutMs inválido se rechaza antes de enviar", async () => {
  let llamadas = 0;
  const request = crearCliente(async () => "token", async () => {
    llamadas += 1;
    return Response.json({});
  });
  await assert.rejects(request("/localidades", { timeoutMs: 0 }), TypeError);
  await assert.rejects(request("/localidades", { timeoutMs: Number.NaN }), TypeError);
  assert.equal(llamadas, 0);
});

test("una cancelación del llamador durante la petición se propaga como AbortError", async () => {
  const controlador = new AbortController();
  const request = crearCliente(async () => "token", fetchQueEspera());
  const pendiente = request("/localidades", { signal: controlador.signal, timeoutMs: 60000 });
  controlador.abort();
  await vivo(assert.rejects(pendiente, { name: "AbortError" }));
});

test("un timeout durante la petición se traduce a TIMEOUT recuperable", async () => {
  const request = crearCliente(async () => "token", fetchQueEspera());
  await vivo(assert.rejects(request("/localidades", { timeoutMs: 10 }), (error) =>
    error instanceof ApiError && error.status === 0 && error.body.error === "TIMEOUT",
  ));
});

test("un timeout durante la lectura del cuerpo se traduce a TIMEOUT recuperable", async () => {
  const request = crearCliente(async () => "token", async (_url, init) =>
    new Response(cuerpoQueEspera(init.signal), {
      status: 200,
      headers: { "Content-Type": "application/json" },
    }),
  );
  await vivo(assert.rejects(request("/localidades", { timeoutMs: 20 }), (error) =>
    error instanceof ApiError && error.body.error === "TIMEOUT",
  ));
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
  await assert.rejects(request("/localidades", { timeoutMs: 5 }), (error) =>
    error instanceof ApiError && error.status === 0 && error.body.error === "TIMEOUT",
  );
  assert.equal(llamadas, 0);
});

test("el timeout termina la espera aunque el proveedor de token no responda", async () => {
  let llamadas = 0;
  const request = crearCliente(
    () => new Promise(() => {}),
    async () => { llamadas += 1; return Response.json({}); },
  );
  await vivo(assert.rejects(request("/localidades", { timeoutMs: 10 }), (error) =>
    error instanceof ApiError && error.body.error === "TIMEOUT",
  ));
  assert.equal(llamadas, 0);
});

test("un PDF declarado pero con contenido no PDF se rechaza", async () => {
  const request = crearCliente(async () => "token", async () =>
    new Response('{"error":"x"}', { status: 200, headers: { "Content-Type": "application/pdf" } }),
  );
  await assert.rejects(request("/fichas/1", { pdf: true }), (error) =>
    error instanceof ApiError && error.body.error === "INVALID_RESPONSE",
  );
});

test("un PDF pedido pero respondido como JSON se rechaza", async () => {
  const request = crearCliente(async () => "token", async () =>
    Response.json({ ok: true }),
  );
  await assert.rejects(request("/fichas/1", { pdf: true }), (error) =>
    error instanceof ApiError && error.body.error === "INVALID_RESPONSE",
  );
});

test("un error de la API en formato PDF sigue llegando como error JSON estructurado", async () => {
  const request = crearCliente(async () => "token", async () =>
    Response.json({ error: "NOT_FOUND", message: "Localidad inexistente." }, { status: 404 }),
  );
  await assert.rejects(request("/fichas/9", { pdf: true }), (error) =>
    error instanceof ApiError && error.status === 404 && error.body.error === "NOT_FOUND",
  );
});

test("una respuesta 204 devuelve null sin leer cuerpo", async () => {
  const request = crearCliente(async () => "token", async () => new Response(null, { status: 204 }));
  assert.equal(await request("/localidades/1", { method: "DELETE" }), null);
});
