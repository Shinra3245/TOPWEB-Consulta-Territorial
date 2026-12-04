/* Validación pura de entradas administrativas (sin DOM): reutilizable y probada con node:test.
   Espeja las reglas del servidor (App\Http\Api\EntradaAdmin); el servidor sigue siendo la autoridad. */

export const CVEGEO_RE = /^[0-9]{9}$/;
/** Claves de indicador y códigos de fuente: seguros en una ruta URL (sin "/", "?", "#", "%" ni espacios). */
export const CLAVE_RE = /^[A-Za-z0-9_.-]{1,50}$/;
export const BIGINT_MAX = 9223372036854775807n;

/**
 * Entero no negativo exacto desde texto decimal: nunca pasa por Number, así que no redondea.
 * Devuelve { valor: BigInt } o { error }.
 */
export function enteroExacto(raw) {
  const t = String(raw ?? "").trim();
  if (!/^[0-9]+$/.test(t)) {
    return { error: "El valor debe ser un entero no negativo, sin signos, separadores ni decimales (0 es válido)." };
  }
  const v = BigInt(t);
  if (v > BIGINT_MAX) {
    return { error: `El valor excede el máximo representable (${BIGINT_MAX}).` };
  }
  return { valor: v };
}

/** Coordenada opcional: "" → ausente; si no, número finito decimal. */
function coordenada(raw) {
  const t = String(raw ?? "").trim();
  if (t === "") return { vacia: true };
  if (!/^-?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][-+]?[0-9]+)?$/.test(t)) return { error: true };
  const n = Number(t);
  return Number.isFinite(n) ? { valor: n } : { error: true };
}

export function validarCoordenadas(latRaw, lonRaw) {
  const la = coordenada(latRaw);
  const lo = coordenada(lonRaw);
  if (la.error || lo.error) return { error: "Las coordenadas deben ser números decimales finitos." };
  if (Boolean(la.vacia) !== Boolean(lo.vacia)) return { error: "Latitud y longitud deben proporcionarse juntas o ambas vacías." };
  if (la.vacia) return { vacias: true };
  if (la.valor < -90 || la.valor > 90) return { error: "Latitud fuera de rango (-90 a 90)." };
  if (lo.valor < -180 || lo.valor > 180) return { error: "Longitud fuera de rango (-180 a 180)." };
  return { latitud: la.valor, longitud: lo.valor };
}

/**
 * Cuerpo PATCH de localidad: solo campos con contenido. Coordenadas vacías se OMITEN (no borran);
 * borrarlas exige `borrarCoordenadas` explícito y es incompatible con escribir nuevas.
 */
export function patchLocalidad({ nombre = "", municipio = "", latRaw = "", lonRaw = "", borrarCoordenadas = false }) {
  const body = {};
  if (nombre.trim()) body.nombre = nombre.trim();
  if (municipio.trim()) body.municipio = municipio.trim();
  const c = validarCoordenadas(latRaw, lonRaw);
  if (c.error) return { error: c.error };
  if (borrarCoordenadas) {
    if (!c.vacias) return { error: "Para borrar las coordenadas deja vacíos latitud y longitud." };
    body.latitud = null;
    body.longitud = null;
  } else if (!c.vacias) {
    body.latitud = c.latitud;
    body.longitud = c.longitud;
  }
  if (Object.keys(body).length === 0) return { error: "Escribe al menos un campo a modificar." };
  return { body };
}

/** Enlace opcional: "" → null; si no, URL absoluta http(s). Nunca acepta javascript:, data:, etc. */
export function enlaceSeguro(raw) {
  const t = String(raw ?? "").trim();
  if (t === "") return { valor: null };
  let u;
  try {
    u = new URL(t);
  } catch {
    return { error: "El enlace debe ser una URL absoluta http:// o https://." };
  }
  if (u.protocol !== "http:" && u.protocol !== "https:") {
    return { error: "El enlace solo admite http:// o https://." };
  }
  return { valor: t };
}

/** Formato de lectura exacto para enteros (Number seguro o BigInt). */
export function formatoEntero(v) {
  return typeof v === "bigint" ? v.toLocaleString("es-MX") : Number(v).toLocaleString("es-MX");
}
