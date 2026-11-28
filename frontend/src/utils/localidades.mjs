// Utilidades propias de Consulta Territorial (no derivadas de ATLAS).
// Modelo: {id:number, clave_oficial:string, nombre:string, municipio:string,
// latitud:number|null, longitud:number|null}. Nunca se inventan valores.

export const SIN_DATO = "Sin dato";

const esNumero = (v) => typeof v === "number" && Number.isFinite(v);
const texto = (v) => (typeof v === "string" ? v.trim() : "");

// Devuelve la localidad normalizada o null si no cumple el contrato mínimo.
// Coordenadas fuera de rango o no numéricas pasan a null (0 es válido).
export function normalizarLocalidad(raw) {
  if (!raw || typeof raw !== "object") return null;
  if (!Number.isInteger(raw.id) || raw.id <= 0) return null;
  const claveOficial = texto(raw.clave_oficial);
  if (!/^\d{9}$/.test(claveOficial)) return null;
  const nombre = texto(raw.nombre);
  if (!nombre) return null;
  const latitud = esNumero(raw.latitud) && Math.abs(raw.latitud) <= 90 ? raw.latitud : null;
  const longitud = esNumero(raw.longitud) && Math.abs(raw.longitud) <= 180 ? raw.longitud : null;
  return {
    id: raw.id,
    clave_oficial: claveOficial,
    nombre,
    municipio: texto(raw.municipio),
    latitud: latitud !== null && longitud !== null ? latitud : null,
    longitud: latitud !== null && longitud !== null ? longitud : null,
  };
}

// Descarta registros inválidos, IDs repetidos y CVEGEO repetidos (conserva el
// primero). CVEGEO es la clave de ruta y de las opciones de comparación: dos
// localidades con la misma clave no pueden coexistir en el catálogo.
export function normalizarLista(lista) {
  if (!Array.isArray(lista)) return [];
  const ids = new Set();
  const claves = new Set();
  const salida = [];
  for (const raw of lista) {
    const item = normalizarLocalidad(raw);
    if (!item || ids.has(item.id) || claves.has(item.clave_oficial)) continue;
    ids.add(item.id);
    claves.add(item.clave_oficial);
    salida.push(item);
  }
  return salida;
}

export function tieneCoordenadas(loc) {
  return Boolean(loc) && esNumero(loc.latitud) && esNumero(loc.longitud);
}

const ENTERO_POSITIVO_TEXTO = /^[1-9]\d*$/;

// Busca por id interno: número entero positivo, o texto que sea exactamente
// un entero positivo (sin espacios, notación científica ni ceros a la izquierda).
export function buscarPorId(lista, id) {
  const n = typeof id === "string" && ENTERO_POSITIVO_TEXTO.test(id) ? Number(id) : id;
  if (!Number.isInteger(n) || n <= 0) return null;
  return lista.find((l) => l.id === n) ?? null;
}

const plano = (s) =>
  s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

export function filtrarLocalidades(lista, consulta) {
  const q = plano(texto(consulta));
  if (!q) return lista;
  return lista.filter((l) =>
    [l.nombre, l.municipio, l.clave_oficial].some((campo) => plano(campo).includes(q)),
  );
}

// Los conteos del ITER son enteros (contrato de API). null, undefined, NaN,
// texto o decimales -> "Sin dato"; 0 es un valor válido y se muestra como "0".
export function formatearValor(valor, { unidad = "", locale = "es-MX" } = {}) {
  if (!Number.isInteger(valor)) return SIN_DATO;
  const base = new Intl.NumberFormat(locale).format(valor);
  return unidad ? `${base} ${unidad}` : base;
}

export function formatearCoordenada(valor) {
  return esNumero(valor) ? valor.toFixed(5) : SIN_DATO;
}
