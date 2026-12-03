// Estado de consulta ligado a la sesión, sin React para poder probarlo. Garantías:
//  1. Al cambiar de sesión (entrar, salir o cambiar de usuario) los datos protegidos se borran DE INMEDIATO,
//     sin esperar a que terminen las nuevas solicitudes.
//  2. Las solicitudes de la sesión anterior se cancelan y, aunque lleguen tarde, sus resultados se descartan
//     (cada carga lleva su generación; solo la vigente puede escribir).
//  3. `datosVisibles` oculta los datos cuya clave de sesión no sea la actual incluso antes de que el gestor
//     se entere del cambio (el render previo al efecto).
// No fabrica datos: cada recurso queda en su estado real.
import { estadoDeRecurso, extraerFuentes, extraerLocalidades } from "../utils/estado.mjs";

export const INICIAL = { cargando: true, health: null, ready: null, localidades: null, fuentes: null, clave: null };

export function claveDeSesion(estado, usuario) {
  return `${estado}:${usuario?.uid ?? ""}`;
}

// Datos que el render puede mostrar para la sesión `claveActual`: los protegidos de otra sesión nunca.
export function datosVisibles(estado, claveActual) {
  if (estado.clave === claveActual) return estado;
  return { ...estado, cargando: true, localidades: null, fuentes: null };
}

export function crearGestorConsulta({ api, crearCliente }) {
  let estado = INICIAL;
  let generacion = 0;
  let controlador = null;
  let sesionActual = null;
  const oyentes = new Set();
  const emitir = (nuevo) => { estado = nuevo; oyentes.forEach((f) => f()); };

  function cargar(sesion) {
    controlador?.abort();
    const mia = ++generacion;
    const controller = (controlador = new AbortController());
    const opts = { signal: controller.signal };
    const cliente = sesion.autenticada ? crearCliente(sesion.obtenerToken) : null;
    emitir({ ...estado, cargando: true, clave: sesion.clave });
    Promise.allSettled([
      api.health(opts),
      api.ready(opts),
      cliente ? cliente("/localidades", opts) : api.localidades(opts),
      cliente ? cliente("/fuentes", opts) : api.fuentes(opts),
    ]).then(([health, ready, localidades, fuentes]) => {
      if (mia !== generacion || controller.signal.aborted) return; // sesión cambiada o recarga posterior
      emitir({
        cargando: false,
        clave: sesion.clave,
        health: estadoDeRecurso(health),
        ready: estadoDeRecurso(ready),
        localidades: estadoDeRecurso(localidades, { lista: extraerLocalidades }),
        fuentes: estadoDeRecurso(fuentes, { lista: extraerFuentes }),
      });
    });
  }

  return {
    suscribir(f) { oyentes.add(f); return () => oyentes.delete(f); },
    obtener: () => estado,
    // Informa la sesión vigente; si cambió, limpia lo protegido en el acto y recarga.
    cambiarSesion(sesion) {
      const cambio = sesionActual?.clave !== sesion.clave;
      sesionActual = sesion;
      if (cambio) {
        estado = { ...estado, localidades: null, fuentes: null, cargando: true, clave: sesion.clave };
        oyentes.forEach((f) => f());
      }
      cargar(sesion);
    },
    reintentar() { if (sesionActual) cargar(sesionActual); },
    detener() { generacion++; controlador?.abort(); },
  };
}
