import test from "node:test";
import assert from "node:assert/strict";
import { ApiError } from "../../src/services/clienteAutenticado.mjs";
import { REPOSO_OP, crearGestorOperacion } from "../../src/hooks/gestorOperacion.mjs";

// El cliente simulado deja cada llamada pendiente hasta que la prueba la resuelve e IGNORA la señal (peor caso).
function entorno() {
  const pendientes = [];
  const crearCliente = (obtenerToken) => (ruta, opciones = {}) => new Promise((resolver, rechazar) => {
    pendientes.push({ ruta, opciones, resolver, rechazar, abortada: () => opciones.signal?.aborted });
  });
  return { crearCliente, pendientes };
}
const op = (ruta = "/admin/observaciones") => (cliente, signal) => cliente(ruta, { method: "POST", signal });
const tick = () => new Promise((r) => setTimeout(r, 0));
const ejecutar = (g, clave = "autenticada:A", operacion = op()) => g.ejecutar({ clave, obtenerToken: async () => clave, operacion });

test("éxito: enviando → ok con el resultado del servidor", async () => {
  const e = entorno();
  const g = crearGestorOperacion(e);
  g.cambiarSesion("autenticada:A");
  const p = ejecutar(g);
  assert.equal(g.obtener().fase, "enviando");
  e.pendientes[0].resolver({ insertadas: 3 });
  await p;
  assert.deepEqual(g.obtener().resultado, { insertadas: 3 });
});

test("403 del servidor se muestra como «prohibido»; la interfaz no decide el rol", async () => {
  const e = entorno();
  const g = crearGestorOperacion(e);
  g.cambiarSesion("autenticada:A");
  const p = ejecutar(g);
  e.pendientes[0].rechazar(new ApiError(403, { error: "FORBIDDEN", message: "x" }));
  await p;
  assert.equal(g.obtener().fase, "error");
  assert.equal(g.obtener().error.tipo, "prohibido");
});

test("cambiar de sesión borra resultado y errores en el acto; la respuesta tardía no reaparece", async () => {
  const e = entorno();
  const g = crearGestorOperacion(e);
  g.cambiarSesion("autenticada:A");
  const p1 = ejecutar(g);
  e.pendientes[0].resolver({ insertadas: 1 });
  await p1;
  assert.equal(g.obtener().fase, "ok");
  g.cambiarSesion("autenticada:B");                       // otro usuario
  assert.deepEqual(g.obtener(), REPOSO_OP);               // limpieza inmediata
  const p2 = ejecutar(g, "autenticada:B");
  g.cambiarSesion("sin_sesion:");                         // cierra sesión con la petición en vuelo
  assert.equal(e.pendientes[1].abortada(), true);
  assert.deepEqual(g.obtener(), REPOSO_OP);
  e.pendientes[1].resolver({ insertadas: 99 });           // llega tarde
  await p2; await tick();
  assert.deepEqual(g.obtener(), REPOSO_OP);
});

test("un error tardío tras salir tampoco reaparece", async () => {
  const e = entorno();
  const g = crearGestorOperacion(e);
  g.cambiarSesion("autenticada:A");
  const p = ejecutar(g);
  g.cambiarSesion("sin_sesion:");
  e.pendientes[0].rechazar(new ApiError(422, { error: "VALIDATION_ERROR", message: "x", details: [{ fila: 2, codigo: "X", mensaje: "m" }] }));
  await p; await tick();
  assert.deepEqual(g.obtener(), REPOSO_OP);
});

test("una operación nueva reemplaza a la anterior y solo la vigente escribe", async () => {
  const e = entorno();
  const g = crearGestorOperacion(e);
  g.cambiarSesion("autenticada:A");
  const p1 = ejecutar(g, "autenticada:A", op("/uno"));
  const p2 = ejecutar(g, "autenticada:A", op("/dos"));
  assert.equal(e.pendientes[0].abortada(), true);
  e.pendientes[1].resolver("dos");
  e.pendientes[0].resolver("uno");
  await Promise.all([p1, p2]);
  assert.equal(g.obtener().resultado, "dos");
});

test("desmontar limpia y descarta lo pendiente; la misma sesión no cancela", async () => {
  const e = entorno();
  const g = crearGestorOperacion(e);
  g.cambiarSesion("autenticada:A");
  const p = ejecutar(g);
  g.cambiarSesion("autenticada:A");
  assert.equal(e.pendientes[0].abortada(), false);
  g.detener();
  e.pendientes[0].resolver("x");
  await p;
  assert.deepEqual(g.obtener(), REPOSO_OP);
});

test("422 de formulario deja errores por campo y nada se marca como guardado", async () => {
  const e = entorno();
  const g = crearGestorOperacion(e);
  g.cambiarSesion("autenticada:A");
  const p = ejecutar(g);
  e.pendientes[0].rechazar(new ApiError(422, { error: "VALIDATION_ERROR", message: "x", details: [{ loc: ["body", "valor"], msg: "mal" }] }));
  await p;
  assert.equal(g.obtener().fase, "error");
  assert.equal(g.obtener().error.campos.valor, "mal");
  assert.equal(g.obtener().resultado, null);
});
