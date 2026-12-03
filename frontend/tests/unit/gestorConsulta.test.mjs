import test from "node:test";
import assert from "node:assert/strict";
import { APIError } from "../../src/services/api.mjs";
import { INICIAL, claveDeSesion, crearGestorConsulta, datosVisibles } from "../../src/hooks/gestorConsulta.mjs";

// API simulada con promesas controladas: cada llamada queda pendiente hasta que la prueba la resuelve.
function entorno() {
  const pendientes = [];
  const pedir = (ruta, quien) => (opts = {}) => new Promise((resolver, rechazar) => {
    const p = { ruta, quien, resolver, rechazar, abortada: false };
    opts.signal?.addEventListener("abort", () => { p.abortada = true; });
    pendientes.push(p);
  });
  const api = { health: pedir("health", "publico"), ready: pedir("ready", "publico"),
    localidades: pedir("localidades", "anonimo"), fuentes: pedir("fuentes", "anonimo") };
  const crearCliente = (obtenerToken) => async (ruta, opts) => {
    const token = await obtenerToken();
    return pedir(ruta.slice(1), token)(opts);
  };
  const de = (quien) => pendientes.filter((p) => p.quien === quien);
  const publicas = () => pendientes.filter((p) => p.quien === "publico");
  const responder = (quien, datos) => {
    for (const p of de(quien)) p.resolver(datos[p.ruta]);
  };
  return { api, crearCliente, pendientes, de, publicas, responder };
}
const sesion = (uid, autenticada = true) => ({
  clave: claveDeSesion(autenticada ? "autenticada" : "sin_sesion", autenticada ? { uid } : null),
  autenticada, obtenerToken: async () => uid,
});
const loc = (n) => ({ id: n, clave_oficial: String(n).padStart(9, "0"), nombre: `Loc ${n}`, municipio: "Celaya", latitud: null, longitud: null });
const datosA = { localidades: { localidades: [loc(1)] }, fuentes: { fuentes: [{ codigo: "FA" }] } };
const datosB = { localidades: { localidades: [loc(2)] }, fuentes: { fuentes: [{ codigo: "FB" }] } };
const tick = () => new Promise((r) => setTimeout(r, 0));

test("la respuesta tardía de la sesión anterior no reaparece tras cerrar sesión", async () => {
  const e = entorno();
  const g = crearGestorConsulta(e);
  g.cambiarSesion(sesion("A"));
  await tick();
  assert.equal(e.de("A").length, 2);
  g.cambiarSesion(sesion("", false));          // logout con las solicitudes de A en vuelo
  assert.equal(g.obtener().localidades, null);  // limpio al instante, sin esperar nada
  assert.ok(e.de("A").every((p) => p.abortada)); // y se cancelaron
  e.responder("A", datosA);                     // llegan tarde (aunque cancelada, simulamos respuesta)
  await tick();
  assert.equal(g.obtener().localidades, null);
  assert.equal(g.obtener().fuentes, null);
  // la sesión anónima responde 401: ese es el único estado que debe verse
  for (const p of e.de("anonimo")) p.rechazar(new APIError("x", "AUTH_REQUIRED", 401));
  e.publicas().forEach((p) => p.resolver({ status: "ok" }));
  await tick();
  assert.equal(g.obtener().localidades.estado, "auth_required");
  assert.equal(g.obtener().fuentes.estado, "auth_required");
});

test("datos cargados de A se borran al cambiar a B antes de que B responda, y no vuelven", async () => {
  const e = entorno();
  const g = crearGestorConsulta(e);
  g.cambiarSesion(sesion("A"));
  await tick();
  e.responder("A", datosA); e.publicas().forEach((p) => p.resolver({}));
  await tick();
  assert.equal(g.obtener().localidades.items[0].id, 1);
  assert.equal(g.obtener().cargando, false);
  g.cambiarSesion(sesion("B"));
  assert.equal(g.obtener().localidades, null);  // A ya no es visible mientras B carga
  assert.equal(g.obtener().cargando, true);
  await tick();
  e.responder("B", datosB);
  e.publicas().filter((p) => !p.abortada).forEach((p) => p.resolver({}));
  await tick();
  assert.deepEqual(g.obtener().localidades.items.map((l) => l.id), [2]);
  assert.deepEqual(g.obtener().fuentes.items.map((f) => f.codigo), ["FB"]);
});

test("respuestas de A que llegan DESPUÉS de las de B no pisan a B (orden inverso)", async () => {
  const e = entorno();
  const g = crearGestorConsulta(e);
  g.cambiarSesion(sesion("A"));
  await tick();
  g.cambiarSesion(sesion("B"));
  await tick();
  e.responder("B", datosB);
  e.publicas().filter((p) => !p.abortada).forEach((p) => p.resolver({}));
  await tick();
  e.responder("A", datosA);
  e.publicas().forEach((p) => p.resolver({}));
  await tick();
  assert.deepEqual(g.obtener().localidades.items.map((l) => l.id), [2]);
});

test("datosVisibles oculta datos de otra sesión incluso antes de que el gestor se entere", () => {
  const cargado = { ...INICIAL, cargando: false, clave: "autenticada:A", localidades: { estado: "ok", items: [loc(1)] }, fuentes: { estado: "ok", items: [] } };
  assert.equal(datosVisibles(cargado, "autenticada:A"), cargado);
  const v = datosVisibles(cargado, "sin_sesion:");
  assert.equal(v.localidades, null);
  assert.equal(v.fuentes, null);
  assert.equal(v.cargando, true);
  assert.equal(datosVisibles(cargado, "autenticada:B").localidades, null);
});

test("reintentar con la misma sesión no borra los datos vigentes", async () => {
  const e = entorno();
  const g = crearGestorConsulta(e);
  g.cambiarSesion(sesion("A"));
  await tick();
  e.responder("A", datosA); e.publicas().forEach((p) => p.resolver({}));
  await tick();
  g.reintentar();
  assert.equal(g.obtener().localidades.items[0].id, 1);
  assert.equal(g.obtener().cargando, true);
  g.detener();
});

test("misma clave de sesión repetida (p. ej. renovación de token) no limpia", async () => {
  const e = entorno();
  const g = crearGestorConsulta(e);
  g.cambiarSesion(sesion("A"));
  await tick();
  e.responder("A", datosA); e.publicas().forEach((p) => p.resolver({}));
  await tick();
  g.cambiarSesion(sesion("A"));
  assert.equal(g.obtener().localidades.items[0].id, 1);
  g.detener();
});
