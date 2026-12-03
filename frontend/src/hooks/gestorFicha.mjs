// Carga de una ficha (detalle o comparación) ligada a la sesión, sin React para poder probarla.
// Mismas garantías que gestorConsulta.mjs: al cambiar de sesión se borra lo protegido en el acto,
// la solicitud anterior se cancela y una respuesta tardía nunca escribe (generación vigente).
import { estadoDeFicha } from "../utils/ficha.mjs";

export const INICIAL_FICHA = { clave: null, ruta: null, fase: "inactiva", datos: null, error: null };

// Lo que el render puede mostrar para (sesión, ruta): nada de otra sesión ni de otra ruta.
export function fichaVisible(estado, clave, ruta) {
  if (estado.clave === clave && estado.ruta === ruta) return estado;
  return { ...INICIAL_FICHA, clave, ruta, fase: ruta ? "cargando" : "inactiva" };
}

export function crearGestorFicha({ crearCliente }) {
  let estado = INICIAL_FICHA;
  let generacion = 0;
  let controlador = null;
  let sesion = null;
  let objetivo = null; // { ruta, validar }
  const oyentes = new Set();
  const emitir = (nuevo) => { estado = nuevo; oyentes.forEach((f) => f()); };

  function cargar() {
    controlador?.abort();
    const mia = ++generacion;
    const clave = sesion?.clave ?? null;
    const ruta = objetivo?.ruta ?? null;
    if (!ruta || !sesion?.autenticada) {
      controlador = null;
      emitir({ ...INICIAL_FICHA, clave, ruta });
      return;
    }
    const controller = (controlador = new AbortController());
    emitir({ ...INICIAL_FICHA, clave, ruta, fase: "cargando" });
    const { validar } = objetivo;
    crearCliente(sesion.obtenerToken)(ruta, { signal: controller.signal })
      .then((cuerpo) => validar(cuerpo))
      .then(
        (datos) => {
          if (mia !== generacion || controller.signal.aborted) return;
          emitir({ clave, ruta, fase: "ok", datos, error: null });
        },
        (error) => {
          if (mia !== generacion || controller.signal.aborted) return;
          emitir({ clave, ruta, fase: "error", datos: null, error: estadoDeFicha(error) });
        },
      );
  }

  return {
    suscribir(f) { oyentes.add(f); return () => oyentes.delete(f); },
    obtener: () => estado,
    // Informa sesión y ficha deseada; recarga solo si cambió alguna de las dos.
    configurar(nuevaSesion, nuevoObjetivo) {
      const mismaSesion = sesion?.clave === nuevaSesion.clave;
      const mismaRuta = objetivo?.ruta === (nuevoObjetivo?.ruta ?? null);
      sesion = nuevaSesion;
      objetivo = nuevoObjetivo ?? null;
      if (mismaSesion && mismaRuta && estado.clave === nuevaSesion.clave) return;
      cargar();
    },
    reintentar() { if (sesion) cargar(); },
    // Desmontaje (también el de React StrictMode): cancela y olvida sesión y ficha, de modo que un
    // `configurar` posterior vuelva a pedir en lugar de quedarse esperando una solicitud abortada.
    detener() { generacion++; controlador?.abort(); sesion = null; objetivo = null; },
  };
}
