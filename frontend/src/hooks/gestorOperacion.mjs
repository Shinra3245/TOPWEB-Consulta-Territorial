// Operación administrativa (alta, cambio, baja, lectura, importación) ligada a la sesión, sin React.
//  1. Cambiar de sesión o salir cancela la operación en curso y borra resultado, errores y detalles YA.
//  2. Una respuesta que llega tarde (o de una operación reemplazada) no escribe estado.
//  3. Nunca se declara un rol: el servidor responde 401/403 y eso es lo que se muestra.
import { errorDeAdmin } from "../utils/admin.mjs";

export const REPOSO_OP = { fase: "reposo", clave: null, resultado: null, error: null };

export function crearGestorOperacion({ crearCliente }) {
  let estado = REPOSO_OP;
  let generacion = 0;
  let controlador = null;
  let claveActual = null;
  const oyentes = new Set();
  const emitir = (nuevo) => { estado = nuevo; oyentes.forEach((f) => f()); };
  const cancelar = () => { generacion++; controlador?.abort(); controlador = null; };

  return {
    suscribir(f) { oyentes.add(f); return () => oyentes.delete(f); },
    obtener: () => estado,
    cambiarSesion(clave) {
      if (clave === claveActual) return;
      claveActual = clave;
      cancelar();
      if (estado !== REPOSO_OP) emitir(REPOSO_OP);
    },
    // `operacion(cliente, signal)` devuelve la promesa de la llamada real a la API.
    async ejecutar({ clave, obtenerToken, operacion }) {
      cancelar();
      claveActual = clave;
      const mia = generacion;
      const controller = (controlador = new AbortController());
      emitir({ fase: "enviando", clave, resultado: null, error: null });
      try {
        const resultado = await operacion(crearCliente(obtenerToken), controller.signal);
        if (mia !== generacion || controller.signal.aborted) return;
        emitir({ fase: "ok", clave, resultado, error: null });
      } catch (error) {
        if (mia !== generacion || controller.signal.aborted) return;
        emitir({ fase: "error", clave, resultado: null, error: errorDeAdmin(error) });
      }
    },
    detener() { cancelar(); if (estado !== REPOSO_OP) emitir(REPOSO_OP); },
  };
}
