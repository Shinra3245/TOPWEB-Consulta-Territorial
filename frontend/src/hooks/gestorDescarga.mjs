// Descarga de una ficha PDF ligada a la sesión, sin React para poder probarla. Garantías:
//  1. Cambiar de sesión (o salir) cancela la descarga en curso y borra su estado/mensaje.
//  2. Aunque la respuesta llegue tarde, no se guarda ningún archivo ni se escribe estado (generación vigente).
//  3. Iniciar otra descarga cancela la anterior.
export const REPOSO = { fase: "reposo", clave: null, nombre: null, mensaje: null };

export function mensajeDeDescarga(error) {
  if (error?.status === 401) return "Tu sesión no es válida. Inicia sesión de nuevo.";
  if (error?.status === 403) return "Tu cuenta no tiene permiso para descargar la ficha.";
  if (error?.status === 404) return "No se encontró la localidad o el periodo; no se generó el PDF.";
  if (error?.status === 400) return error.message || "La solicitud de la ficha no es válida.";
  if (error?.code === "INVALID_RESPONSE") return "El servidor no devolvió un PDF válido; no se guardó ningún archivo.";
  if (error?.status === 0) return "No se pudo conectar con la API. Inténtalo de nuevo.";
  return error?.message || "No se pudo descargar la ficha.";
}

export function crearGestorDescarga({ crearCliente, descargarFicha }) {
  let estado = REPOSO;
  let generacion = 0;
  let controlador = null;
  let claveActual = null;
  const oyentes = new Set();
  const emitir = (nuevo) => { estado = nuevo; oyentes.forEach((f) => f()); };
  const cancelar = () => { generacion++; controlador?.abort(); controlador = null; };

  return {
    suscribir(f) { oyentes.add(f); return () => oyentes.delete(f); },
    obtener: () => estado,
    // Informa la sesión vigente; si cambió, cancela y limpia en el acto.
    cambiarSesion(clave) {
      if (clave === claveActual) return;
      claveActual = clave;
      cancelar();
      if (estado !== REPOSO) emitir(REPOSO);
    },
    async iniciar({ clave, obtenerToken, ruta, parametros, nombre }) {
      cancelar();
      claveActual = clave;
      const mia = generacion;
      const controller = (controlador = new AbortController());
      emitir({ fase: "descargando", clave, nombre, mensaje: null });
      try {
        await descargarFicha(crearCliente(obtenerToken), ruta, parametros, nombre, controller.signal);
        if (mia !== generacion || controller.signal.aborted) return;
        emitir({ fase: "listo", clave, nombre, mensaje: null });
      } catch (error) {
        if (mia !== generacion || controller.signal.aborted) return;
        emitir({ fase: "error", clave, nombre, mensaje: mensajeDeDescarga(error) });
      }
    },
    detener() { cancelar(); if (estado !== REPOSO) emitir(REPOSO); },
  };
}
