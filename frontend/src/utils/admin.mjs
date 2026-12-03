// Administración (T11): construcción de cuerpos y traducción de errores del servidor.
// El cliente NO decide permisos ni reglas de negocio: solo convierte lo escrito en el JSON del contrato
// (docs/contratos/openapi-v1.yaml) y deja que el servidor valide (401/403/404/409/422). Un texto que no se puede
// convertir a número se envía tal cual para que el servidor lo rechace con 422 en lugar de corregirlo en silencio.
import { APIError } from "../services/api.mjs";
import { PERIODO, validarDetalle } from "./ficha.mjs";

export const RUTA_OBSERVACIONES = "/admin/observaciones";
export const RUTA_IMPORTACION = "/admin/importaciones/observaciones";
export const CAMPO_ARCHIVO = "archivo";
export const ESTADOS = [
  { valor: "DISPONIBLE", texto: "Disponible (usa el valor)" },
  { valor: "SIN_DATO", texto: "Sin dato (valor vacío; requiere nota)" },
  { valor: "RESERVADO", texto: "Reservado (valor vacío; requiere nota)" },
  { valor: "NO_APLICA", texto: "No aplica (valor vacío; requiere nota)" },
];
export const FORMULARIO_VACIO = { localidad: "", indicador: "", periodo: String(PERIODO), valor: "", estado: "DISPONIBLE", fuente: "", nota: "" };

const ENTERO = /^\d+$/;
const aEntero = (texto) => (ENTERO.test(texto.trim()) && Number.isSafeInteger(Number(texto.trim())) ? Number(texto.trim()) : texto);

export const rutaObservacion = (cvegeo, indicador, periodo) =>
  `${RUTA_OBSERVACIONES}/${cvegeo}/${encodeURIComponent(indicador)}/${periodo}`;

// Identifica la observación (clave natural). Sin estos tres datos no hay ruta que construir.
export function claveNatural(f) {
  const errores = {};
  if (!/^\d{9}$/.test(f.localidad)) errores.localidad = "Elige una localidad del catálogo.";
  if (f.indicador.trim() === "") errores.indicador = "Indica la clave del indicador.";
  if (!ENTERO.test(f.periodo.trim())) errores.periodo = "Indica el periodo como año (número entero).";
  return errores;
}

// Captura una clave natural válida para operaciones que deben quedar ligadas al registro confirmado.
export function identidadObservacion(f) {
  const errores = claveNatural(f);
  if (Object.keys(errores).length) return { errores };
  return {
    clave: {
      localidad: f.localidad,
      indicador: f.indicador.trim(),
      periodo: String(Number(f.periodo.trim())),
    },
  };
}

function parsearValor(texto) {
  const t = texto.trim();
  return t === "" ? null : aEntero(t);
}

// Alta: POST /admin/observaciones.
export function construirAlta(f) {
  const errores = claveNatural(f);
  if (f.fuente.trim() === "") errores.fuente = "Indica el código de la fuente.";
  if (Object.keys(errores).length) return { errores };
  return {
    cuerpo: {
      localidad: f.localidad,
      indicador: f.indicador.trim(),
      periodo: aEntero(f.periodo),
      valor: parsearValor(f.valor),
      estado: f.estado,
      fuente: f.fuente.trim(),
      nota: f.nota.trim() === "" ? null : f.nota,
    },
  };
}

// Cambio: PATCH. El contrato exige enviar `valor` junto con `estado`; la fuente solo si se escribió.
export function construirCambio(f) {
  const errores = claveNatural(f);
  if (Object.keys(errores).length) return { errores };
  const cuerpo = { valor: parsearValor(f.valor), estado: f.estado, nota: f.nota.trim() === "" ? null : f.nota };
  if (f.fuente.trim() !== "") cuerpo.fuente = f.fuente.trim();
  return { cuerpo };
}

// Rellena el formulario con una observación ya guardada (lectura real; no se inventa nada).
export function formularioDesdeDetalle(cuerpo, cvegeo, indicador, periodo = PERIODO) {
  const d = validarDetalle(cuerpo, cvegeo, periodo);
  const o = d.observaciones.find((x) => x.indicador === indicador.trim());
  if (!o) return null;
  return {
    localidad: cvegeo, indicador: o.indicador, periodo: String(periodo), estado: o.estado,
    valor: o.valor === null ? "" : String(o.valor), fuente: o.fuente, nota: o.nota ?? "",
  };
}

const MENSAJES = {
  401: "Tu sesión no es válida o caducó. Inicia sesión de nuevo; no se guardó nada.",
  403: "El servidor rechazó la acción: esta cuenta no tiene el rol de administrador. No se guardó nada.",
  404: "El recurso no existe en el servidor.",
  413: "El archivo supera el tamaño que acepta el servidor; no se guardó ninguna fila.",
  415: "El servidor solo acepta un archivo CSV (multipart/form-data); no se guardó ninguna fila.",
  503: "La API o su base de datos no está disponible. Inténtalo de nuevo; no se guardó nada.",
};

// Traduce un error del servidor a lo que la interfaz muestra: mensaje general, errores por campo (422 de
// formulario) y errores por fila (422 de importación). `rollback` indica que la API garantiza que no quedó nada.
export function errorDeAdmin(error) {
  if (!(error instanceof APIError)) return { tipo: "red", mensaje: error?.message || "Ocurrió un error inesperado.", campos: {}, filas: [] };
  const status = error.status;
  const detalles = Array.isArray(error.body?.details) ? error.body.details : [];
  if (status === 422) {
    const filas = detalles.filter((d) => d && Number.isInteger(d.fila));
    if (filas.length) {
      return { tipo: "filas", status, mensaje: error.message, campos: {}, filas, rollback: true };
    }
    const campos = {};
    for (const d of detalles) {
      const campo = Array.isArray(d?.loc) ? String(d.loc[d.loc.length - 1]) : null;
      if (campo && !(campo in campos)) campos[campo] = d.msg;
    }
    return { tipo: "validacion", status, mensaje: "El servidor rechazó los datos; no se guardó nada.", campos, filas: [] };
  }
  if (status === 409) return { tipo: "conflicto", status, mensaje: `${error.message} No se guardó nada.`, campos: {}, filas: [] };
  if (status === 401 || status === 403 || status === 404 || status === 413 || status === 415 || status === 503) {
    return { tipo: status === 403 ? "prohibido" : status === 401 ? "sesion" : "api", status, mensaje: MENSAJES[status], campos: {}, filas: [] };
  }
  if (error.code === "INVALID_RESPONSE") return { tipo: "api", status, mensaje: "La API devolvió una respuesta que no cumple el contrato; no se puede confirmar el resultado.", campos: {}, filas: [] };
  if (status === 0) return { tipo: "red", status, mensaje: error.message, campos: {}, filas: [] };
  return { tipo: "api", status, mensaje: error.message, campos: {}, filas: [] };
}

// Valida estrictamente la respuesta de éxito para no mostrar «guardado» ante un cuerpo inesperado.
export function validarObservacionAdmin(cuerpo) {
  const ok = cuerpo && typeof cuerpo === "object" && /^\d{9}$/.test(cuerpo.localidad ?? "")
    && typeof cuerpo.indicador === "string" && typeof cuerpo.estado === "string" && "valor" in cuerpo;
  if (!ok) throw new APIError("La API devolvió una observación que no cumple el contrato.", "INVALID_RESPONSE", 200);
  return cuerpo;
}

export function validarResultadoImportacion(cuerpo) {
  if (!cuerpo || !Number.isInteger(cuerpo.insertadas) || cuerpo.insertadas < 0) {
    throw new APIError("La API devolvió un resultado de importación que no cumple el contrato.", "INVALID_RESPONSE", 201);
  }
  return cuerpo;
}
