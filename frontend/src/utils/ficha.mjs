// Detalle y comparación (T08): rutas, validación estricta de las respuestas y estados de UI.
// Nada se fabrica: lo que la API no devuelve no se muestra como dato, y una respuesta que no
// cumple el contrato (docs/contratos/openapi-v1.yaml) se trata como INVALID_RESPONSE.
import { APIError } from "../services/api.mjs";
import { normalizarLocalidad } from "./localidades.mjs";
import { estadoDeRecurso } from "./estado.mjs";

// El periodo es explícito y obligatorio en la API (sin «último disponible»). La interfaz consulta el
// periodo del alcance (ITER 2020) y lo muestra siempre.
export const PERIODO = 2020;
export const ESTADOS_OBSERVACION = ["DISPONIBLE", "SIN_DATO", "RESERVADO", "NO_APLICA"];
const CVEGEO = /^\d{9}$/;

export const rutaDetalle = (cvegeo, periodo = PERIODO) => `/localidades/${cvegeo}?periodo=${periodo}`;
export const rutaComparacion = (a, b, periodo = PERIODO) =>
  `/comparaciones?localidad_a=${a}&localidad_b=${b}&periodo=${periodo}`;
export const rutaPdfDetalle = (cvegeo) => `/fichas/localidades/${cvegeo}/pdf`;
export const rutaPdfComparacion = () => "/fichas/comparacion/pdf";
export const nombrePdfDetalle = (cvegeo, periodo = PERIODO) => `ficha-${cvegeo}-${periodo}.pdf`;
export const nombrePdfComparacion = (a, b, periodo = PERIODO) => `ficha-comparacion-${a}-${b}-${periodo}.pdf`;

const invalida = (detalle) =>
  new APIError(`La API devolvió datos que no cumplen el contrato (${detalle}).`, "INVALID_RESPONSE", 200);
const texto = (v) => typeof v === "string" && v.trim() !== "";

function validarObservacion(o, periodo) {
  if (!o || typeof o !== "object") throw invalida("observación");
  if (!texto(o.indicador) || !texto(o.unidad) || !texto(o.universo) || !texto(o.fuente)) {
    throw invalida("observación sin indicador, unidad, universo o fuente");
  }
  if (o.periodo !== periodo) throw invalida("periodo de la observación");
  if (!ESTADOS_OBSERVACION.includes(o.estado)) throw invalida("estado");
  if (o.estado === "DISPONIBLE") {
    if (!Number.isSafeInteger(o.valor) || o.valor < 0) throw invalida("valor de un estado DISPONIBLE");
  } else if (o.valor !== null) {
    throw invalida("un estado no disponible debe traer valor nulo");
  }
  if (o.nota !== undefined && o.nota !== null && typeof o.nota !== "string") throw invalida("nota");
  return o;
}

function validarFuentes(fuentes) {
  if (!Array.isArray(fuentes)) throw invalida("fuentes");
  for (const f of fuentes) {
    if (!f || !texto(f.codigo) || !texto(f.institucion) || !texto(f.titulo)) throw invalida("fuente");
  }
  return fuentes;
}

function validarLocalidad(raw, cvegeo) {
  const loc = normalizarLocalidad(raw);
  if (!loc || loc.clave_oficial !== cvegeo) throw invalida("localidad");
  return loc;
}

export function validarDetalle(cuerpo, cvegeo, periodo = PERIODO) {
  if (!cuerpo || typeof cuerpo !== "object" || cuerpo.periodo !== periodo) throw invalida("periodo");
  const localidad = validarLocalidad(cuerpo.localidad, cvegeo);
  if (!Array.isArray(cuerpo.observaciones)) throw invalida("observaciones");
  const fuentes = validarFuentes(cuerpo.fuentes);
  const codigos = new Set(fuentes.map((f) => f.codigo));
  const vistos = new Set();
  for (const o of cuerpo.observaciones) {
    validarObservacion(o, periodo);
    if (vistos.has(o.indicador)) throw invalida("indicador repetido");
    vistos.add(o.indicador);
    if (!codigos.has(o.fuente)) throw invalida("observación con fuente no incluida");
  }
  return { periodo, localidad, observaciones: cuerpo.observaciones, fuentes };
}

export function validarComparacion(cuerpo, a, b, periodo = PERIODO) {
  if (!cuerpo || typeof cuerpo !== "object" || cuerpo.periodo !== periodo) throw invalida("periodo");
  const localidadA = validarLocalidad(cuerpo.localidad_a, a);
  const localidadB = validarLocalidad(cuerpo.localidad_b, b);
  if (!Array.isArray(cuerpo.indicadores)) throw invalida("indicadores");
  const fuentes = validarFuentes(cuerpo.fuentes);
  const codigos = new Set(fuentes.map((f) => f.codigo));
  const claves = new Set();
  for (const fila of cuerpo.indicadores) {
    const i = fila?.indicador;
    if (!i || !texto(i.clave) || !texto(i.descripcion) || !texto(i.unidad) || !texto(i.universo)) throw invalida("indicador");
    if (claves.has(i.clave)) throw invalida("indicador repetido");
    claves.add(i.clave);
    for (const lado of [fila.a, fila.b]) {
      if (lado === null) continue;
      validarObservacion(lado, periodo);
      // A y B de un mismo indicador comparten unidad y universo: es lo que hace válida la comparación.
      if (lado.indicador !== i.clave || lado.unidad !== i.unidad || lado.universo !== i.universo) {
        throw invalida("observación inconsistente con su indicador");
      }
      if (!codigos.has(lado.fuente)) throw invalida("observación con fuente no incluida");
    }
  }
  return { periodo, localidadA, localidadB, indicadores: cuerpo.indicadores, fuentes };
}

// Estados de UI para un error de esta pantalla (superconjunto de estadoDeRecurso).
export function estadoDeFicha(error) {
  if (error instanceof APIError) {
    if (error.status === 404 && error.code === "PERIODO_NOT_FOUND") return { estado: "periodo_sin_datos", mensaje: error.message };
    if (error.status === 404) return { estado: "no_encontrada", mensaje: error.message };
    if (error.status === 400 && error.code === "INVALID_COMPARISON") return { estado: "comparacion_invalida", mensaje: error.message };
  }
  return estadoDeRecurso({ status: "rejected", reason: error });
}

export const esCvegeo = (v) => CVEGEO.test(v ?? "");

// Enlace de una fuente: la API admite texto libre (hasta 2000 caracteres), así que solo se convierte en
// hipervínculo si es una URL absoluta http/https sin credenciales. Cualquier otra cosa (javascript:, data:,
// vbscript:, rutas relativas, texto) se muestra como texto plano y nunca llega a un `href`.
export function enlaceSeguro(valor) {
  if (typeof valor !== "string") return null;
  const texto = valor.trim();
  if (texto === "" || texto.length > 2000) return null;
  let url;
  try {
    url = new URL(texto);
  } catch {
    return null;
  }
  if (url.protocol !== "https:" && url.protocol !== "http:") return null;
  if (url.username || url.password || url.hostname === "") return null;
  return url.href;
}
