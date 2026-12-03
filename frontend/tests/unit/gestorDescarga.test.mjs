import test from "node:test";
import assert from "node:assert/strict";
import { APIError } from "../../src/services/api.mjs";
import { REPOSO, crearGestorDescarga, mensajeDeDescarga } from "../../src/hooks/gestorDescarga.mjs";

// descargarFicha simulada: queda pendiente hasta que la prueba la resuelve; IGNORA la señal (peor caso:
// la respuesta llega tarde aunque la petición ya se canceló) y registra si "guardó" el archivo.
function entorno() {
  const pendientes = [];
  const guardados = [];
  const descargarFicha = (cliente, ruta, parametros, nombre, signal) => new Promise((resolver, rechazar) => {
    pendientes.push({
      ruta, nombre, signal,
      terminar: () => { guardados.push(nombre); resolver(); }, // el "archivo guardado" ocurre al llegar la respuesta
      fallar: (e) => rechazar(e),
    });
  });
  return { descargarFicha, crearCliente: (t) => ({ t }), pendientes, guardados };
}
const datos = (clave, nombre = "f.pdf") => ({ clave, obtenerToken: async () => clave, ruta: "/fichas/x/pdf", parametros: { periodo: 2020 }, nombre });
const tick = () => new Promise((r) => setTimeout(r, 0));

test("flujo normal: descargando → listo", async () => {
  const e = entorno();
  const g = crearGestorDescarga(e);
  g.cambiarSesion("autenticada:A");
  const p = g.iniciar(datos("autenticada:A"));
  assert.equal(g.obtener().fase, "descargando");
  e.pendientes[0].terminar();
  await p;
  assert.equal(g.obtener().fase, "listo");
});

test("cambiar de sesión cancela la descarga y, aunque la respuesta llegue tarde, no queda estado ni mensaje", async () => {
  const e = entorno();
  const g = crearGestorDescarga(e);
  g.cambiarSesion("autenticada:A");
  const p = g.iniciar(datos("autenticada:A"));
  g.cambiarSesion("autenticada:B");               // cambia el usuario
  assert.equal(e.pendientes[0].signal.aborted, true);
  assert.deepEqual(g.obtener(), REPOSO);          // limpieza inmediata
  e.pendientes[0].terminar();                      // respuesta tardía
  await p; await tick();
  assert.deepEqual(g.obtener(), REPOSO);
});

test("cerrar sesión cancela; un error tardío tampoco reaparece", async () => {
  const e = entorno();
  const g = crearGestorDescarga(e);
  g.cambiarSesion("autenticada:A");
  const p = g.iniciar(datos("autenticada:A"));
  g.cambiarSesion("sin_sesion:");
  e.pendientes[0].fallar(new APIError("x", "FORBIDDEN", 403));
  await p; await tick();
  assert.deepEqual(g.obtener(), REPOSO);
});

test("una descarga nueva cancela la anterior y solo la vigente escribe estado", async () => {
  const e = entorno();
  const g = crearGestorDescarga(e);
  g.cambiarSesion("autenticada:A");
  const p1 = g.iniciar(datos("autenticada:A", "uno.pdf"));
  const p2 = g.iniciar(datos("autenticada:A", "dos.pdf"));
  assert.equal(e.pendientes[0].signal.aborted, true);
  e.pendientes[1].terminar();
  e.pendientes[0].terminar();
  await Promise.all([p1, p2]);
  assert.equal(g.obtener().fase, "listo");
  assert.equal(g.obtener().nombre, "dos.pdf");
});

test("desmontar (detener) cancela y no escribe estado", async () => {
  const e = entorno();
  const g = crearGestorDescarga(e);
  g.cambiarSesion("autenticada:A");
  const p = g.iniciar(datos("autenticada:A"));
  g.detener();
  e.pendientes[0].terminar();
  await p;
  assert.deepEqual(g.obtener(), REPOSO); // no se promueve a «listo» ni queda «descargando»
});

test("los errores se traducen a mensajes y no a archivos", async () => {
  for (const [status, code, texto] of [[401, "AUTH_INVALID", "sesión"], [403, "FORBIDDEN", "permiso"], [404, "NOT_FOUND", "no se generó"], [0, "CONNECTION_ERROR", "conectar"]]) {
    const e = entorno();
    const g = crearGestorDescarga(e);
    g.cambiarSesion("autenticada:A");
    const p = g.iniciar(datos("autenticada:A"));
    e.pendientes[0].fallar(new APIError("m", code, status));
    await p;
    assert.equal(g.obtener().fase, "error");
    assert.match(g.obtener().mensaje, new RegExp(texto));
  }
  assert.match(mensajeDeDescarga(new APIError("x", "INVALID_RESPONSE", 200)), /no devolvió un PDF/);
});

test("misma sesión informada de nuevo no cancela", async () => {
  const e = entorno();
  const g = crearGestorDescarga(e);
  g.cambiarSesion("autenticada:A");
  const p = g.iniciar(datos("autenticada:A"));
  g.cambiarSesion("autenticada:A");
  assert.equal(e.pendientes[0].signal.aborted, false);
  e.pendientes[0].terminar();
  await p;
  assert.equal(g.obtener().fase, "listo");
});
