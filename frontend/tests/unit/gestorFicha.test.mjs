import test from "node:test";
import assert from "node:assert/strict";
import { APIError } from "../../src/services/api.mjs";
import { INICIAL_FICHA, crearGestorFicha, fichaVisible } from "../../src/hooks/gestorFicha.mjs";

function entorno() {
  const pendientes = [];
  const crearCliente = (obtenerToken) => async (ruta, opts = {}) => {
    const token = await obtenerToken();
    return new Promise((resolver, rechazar) => {
      const p = { ruta, token, resolver, rechazar, abortada: false };
      opts.signal?.addEventListener("abort", () => { p.abortada = true; });
      pendientes.push(p);
    });
  };
  return { crearCliente, pendientes };
}
const sesion = (uid, autenticada = true) => ({ clave: `${autenticada ? "autenticada" : "sin_sesion"}:${uid}`, autenticada, obtenerToken: async () => uid });
const objetivo = (ruta, validar = (x) => x) => ({ ruta, validar });
const tick = () => new Promise((r) => setTimeout(r, 0));

test("sin sesión no hay solicitudes", async () => {
  const e = entorno();
  const g = crearGestorFicha(e);
  g.configurar(sesion("", false), objetivo("/localidades/1?periodo=2020"));
  await tick();
  assert.equal(e.pendientes.length, 0);
  assert.equal(g.obtener().fase, "inactiva");
});

test("carga con el Bearer de la sesión y valida el cuerpo", async () => {
  const e = entorno();
  const g = crearGestorFicha(e);
  g.configurar(sesion("A"), objetivo("/r", (c) => ({ ...c, validado: true })));
  await tick();
  assert.equal(g.obtener().fase, "cargando");
  assert.equal(e.pendientes[0].token, "A");
  e.pendientes[0].resolver({ x: 1 });
  await tick();
  assert.deepEqual(g.obtener().datos, { x: 1, validado: true });
});

test("un cuerpo inválido termina en error, no en datos", async () => {
  const e = entorno();
  const g = crearGestorFicha(e);
  g.configurar(sesion("A"), objetivo("/r", () => { throw new APIError("x", "INVALID_RESPONSE", 200); }));
  await tick();
  e.pendientes[0].resolver({});
  await tick();
  assert.equal(g.obtener().fase, "error");
  assert.equal(g.obtener().datos, null);
});

test("403, 404 y 401 se traducen a estados de UI", async () => {
  for (const [status, code, esperado] of [[403, "FORBIDDEN", "forbidden"], [404, "PERIODO_NOT_FOUND", "periodo_sin_datos"], [401, "AUTH_INVALID", "auth_required"]]) {
    const e = entorno();
    const g = crearGestorFicha(e);
    g.configurar(sesion("A"), objetivo("/r"));
    await tick();
    e.pendientes[0].rechazar(new APIError("m", code, status));
    await tick();
    assert.equal(g.obtener().error.estado, esperado);
  }
});

test("al cambiar de sesión los datos se borran de inmediato y la respuesta tardía no reaparece", async () => {
  const e = entorno();
  const g = crearGestorFicha(e);
  g.configurar(sesion("A"), objetivo("/r"));
  await tick();
  e.pendientes[0].resolver({ de: "A" });
  await tick();
  assert.deepEqual(g.obtener().datos, { de: "A" });
  g.configurar(sesion("B"), objetivo("/r"));
  assert.equal(g.obtener().datos, null);        // borrado en el acto
  await tick();
  g.configurar(sesion("", false), objetivo("/r")); // cierra sesión antes de que B responda
  assert.equal(g.obtener().fase, "inactiva");
  e.pendientes[1].resolver({ de: "B" });          // llega tarde
  await tick();
  assert.equal(g.obtener().datos, null);
  assert.equal(e.pendientes[1].abortada, true);
});

test("cambiar de ficha cancela la anterior y descarta su respuesta", async () => {
  const e = entorno();
  const g = crearGestorFicha(e);
  g.configurar(sesion("A"), objetivo("/uno"));
  await tick();
  g.configurar(sesion("A"), objetivo("/dos"));
  await tick();
  assert.equal(e.pendientes[0].abortada, true);
  e.pendientes[0].resolver({ ruta: "uno" });
  e.pendientes[1].resolver({ ruta: "dos" });
  await tick();
  assert.deepEqual(g.obtener().datos, { ruta: "dos" });
});

test("reconfigurar con lo mismo no vuelve a pedir; reintentar sí", async () => {
  const e = entorno();
  const g = crearGestorFicha(e);
  g.configurar(sesion("A"), objetivo("/r"));
  await tick();
  g.configurar(sesion("A"), objetivo("/r"));
  await tick();
  assert.equal(e.pendientes.length, 1);
  g.reintentar();
  await tick();
  assert.equal(e.pendientes.length, 2);
});

test("fichaVisible oculta datos de otra sesión o de otra ruta", () => {
  const estado = { clave: "autenticada:A", ruta: "/r", fase: "ok", datos: { x: 1 }, error: null };
  assert.equal(fichaVisible(estado, "autenticada:A", "/r").datos.x, 1);
  assert.equal(fichaVisible(estado, "autenticada:B", "/r").datos, null);
  assert.equal(fichaVisible(estado, "autenticada:A", "/otra").datos, null);
  assert.equal(fichaVisible(INICIAL_FICHA, "x", null).fase, "inactiva");
});

test("detener y volver a configurar (StrictMode) vuelve a pedir y no se queda cargando", async () => {
  const e = entorno();
  const g = crearGestorFicha(e);
  g.configurar(sesion("A"), objetivo("/r"));
  await tick();
  g.detener();                                  // limpieza del primer montaje
  g.configurar(sesion("A"), objetivo("/r"));    // segundo montaje
  await tick();
  assert.equal(e.pendientes.length, 2);
  assert.equal(e.pendientes[0].abortada, true);
  e.pendientes[1].resolver({ ok: 1 });
  await tick();
  assert.equal(g.obtener().fase, "ok");
});
