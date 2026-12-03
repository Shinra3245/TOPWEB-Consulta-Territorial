import test from "node:test";
import assert from "node:assert/strict";
import { APIError, api, esNoConfigurada, request } from "../../src/services/api.mjs";
import { describirReady, estadoDeRecurso, extraerLocalidades } from "../../src/utils/estado.mjs";

const respuesta = (status, cuerpo, { json = true } = {}) => async () => ({
  ok: status >= 200 && status < 300,
  status,
  json: async () => { if (!json) throw new SyntaxError("x"); return cuerpo; },
});

test("usa la base /api/v1 y devuelve JSON", async () => {
  let url;
  const f = async (u, o) => { url = u; assert.equal(o.method, "GET"); assert.equal(o.headers.Authorization, undefined); return respuesta(200, { status: "ok" })(); };
  assert.deepEqual(await request("/health", { fetchImpl: f }), { status: "ok" });
  assert.equal(url, "/api/v1/health");
});
test("503 NOT_CONFIGURED produce APIError reconocible", async () => {
  const f = respuesta(503, { error: "NOT_CONFIGURED", message: "No configurado" });
  await assert.rejects(api.localidades({ fetchImpl: f }), (e) => e instanceof APIError && e.code === "NOT_CONFIGURED" && e.status === 503 && esNoConfigurada(e));
});
test("error de red -> CONNECTION_ERROR", async () => {
  const f = async () => { throw new TypeError("fail"); };
  await assert.rejects(request("/x", { fetchImpl: f }), (e) => e.code === "CONNECTION_ERROR" && e.status === 0);
});
test("abort del llamador se propaga sin convertirse en error de conexión", async () => {
  const c = new AbortController();
  const f = async (_u, { signal }) => new Promise((_, rej) => signal.addEventListener("abort", () => rej(signal.reason)));
  const p = request("/x", { fetchImpl: f, signal: c.signal });
  c.abort();
  await assert.rejects(p, (e) => !(e instanceof APIError));
});
test("timeout -> CONNECTION_ERROR", async () => {
  const f = async (_u, { signal }) => new Promise((_, rej) => signal.addEventListener("abort", () => rej(signal.reason)));
  await assert.rejects(request("/x", { fetchImpl: f, timeoutMs: 5 }), (e) => e instanceof APIError && e.code === "CONNECTION_ERROR");
});
test("200 con cuerpo no JSON -> INVALID_RESPONSE; error sin JSON -> API_ERROR", async () => {
  await assert.rejects(request("/x", { fetchImpl: respuesta(200, null, { json: false }) }), (e) => e.code === "INVALID_RESPONSE");
  await assert.rejects(request("/x", { fetchImpl: respuesta(500, null, { json: false }) }), (e) => e.code === "API_ERROR" && e.status === 500);
});
test("estadoDeRecurso clasifica los resultados", () => {
  const rech = (e) => ({ status: "rejected", reason: e });
  assert.equal(estadoDeRecurso(rech(new APIError("m", "NOT_CONFIGURED", 503))).estado, "not_configured");
  assert.equal(estadoDeRecurso(rech(new APIError("m", "UNAUTHORIZED", 401))).estado, "auth_required");
  assert.equal(estadoDeRecurso(rech(new APIError("m", "FORBIDDEN", 403))).estado, "forbidden");
  assert.equal(estadoDeRecurso(rech(new APIError("m", "CONNECTION_ERROR", 0))).estado, "error");
  assert.equal(estadoDeRecurso({ status: "fulfilled", value: { localidades: [] } }, { lista: extraerLocalidades }).estado, "empty");
  const ok = estadoDeRecurso({ status: "fulfilled", value: { localidades: [{ id: 1, nombre: "Localidad de prueba", clave_oficial: "000000001", municipio: "Celaya", latitud: null, longitud: null }] } }, { lista: extraerLocalidades });
  assert.equal(ok.estado, "ok");
  assert.equal(ok.items[0].id, 1);
});

test("/ready: estados 200 y 503 se expresan sin sobreafirmar la identidad", () => {
  const rech = (e) => ({ status: "rejected", reason: e });
  assert.equal(estadoDeRecurso(rech(new APIError("m", "DEPENDENCY_UNAVAILABLE", 503))).estado, "dependency_unavailable");
  assert.equal(estadoDeRecurso(rech(new APIError("m", "NOT_CONFIGURED", 503))).estado, "not_configured");
  const cuerpo = { status: "ready", checks: { database: "ok", identity_configured: "ok", identity_verified: false, identity: "ok" } };
  const ok = estadoDeRecurso({ status: "fulfilled", value: cuerpo });
  assert.equal(ok.estado, "ok");
  const texto = describirReady(ok.data);
  assert.match(texto, /solo se comprobó que el proyecto Firebase esté configurado/);
  assert.match(texto, /no fue contactado/);
  assert.doesNotMatch(texto, /autenticación (disponible|verificada)/i);
  // compatibilidad con el alias obsoleto y rechazo de cuerpos que afirmarían de más
  assert.ok(describirReady({ status: "ready", checks: { database: "ok", identity: "ok" } }));
  assert.equal(describirReady({ status: "ready", checks: { database: "ok", identity_configured: "ok", identity_verified: true } }), null);
  assert.equal(describirReady({ status: "ready", checks: { database: "falla", identity_configured: "ok" } }), null);
  assert.equal(describirReady({}), null);
  assert.equal(describirReady(null), null);
});

test("estadoDeRecurso distingue forbidden, dependency_unavailable y not_configured", () => {
  const rech = (e) => ({ status: "rejected", reason: e });
  assert.equal(estadoDeRecurso(rech(new APIError("m", "FORBIDDEN", 403))).estado, "forbidden");
  assert.equal(estadoDeRecurso(rech(new APIError("m", "AUTH_INVALID", 401))).estado, "auth_required");
  assert.equal(estadoDeRecurso(rech(new APIError("m", "DEPENDENCY_UNAVAILABLE", 503))).estado, "dependency_unavailable");
  assert.equal(estadoDeRecurso(rech(new APIError("m", "AUTH_UNAVAILABLE", 503))).estado, "not_configured");
  assert.equal(estadoDeRecurso(rech(new APIError("m", "NOT_CONFIGURED", 503))).estado, "not_configured");
});
