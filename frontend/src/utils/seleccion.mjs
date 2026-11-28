import { SIN_DATO, formatearValor } from "./localidades.mjs";

const CVEGEO = /^\d{9}$/;

// La URL conserva la selección por CVEGEO, que es la clave pública estable.
// La localidad solo se devuelve si pertenece al catálogo real recibido de la API.
export function resolverSeleccion(search, localidades) {
  const clave = new URLSearchParams(search).get("localidad");
  if (!CVEGEO.test(clave ?? "") || !Array.isArray(localidades)) return null;
  return localidades.find((localidad) => localidad.clave_oficial === clave) ?? null;
}

export function urlDeSeleccion(ruta, localidad) {
  const base = `#/${ruta}`;
  if (!localidad || !CVEGEO.test(localidad.clave_oficial ?? "")) return base;
  const params = new URLSearchParams({ localidad: localidad.clave_oficial });
  return `${base}?${params}`;
}

export function resolverComparacion(search, localidades) {
  const params = new URLSearchParams(search);
  const buscar = (clave) => CVEGEO.test(clave ?? "")
    ? localidades.find((localidad) => localidad.clave_oficial === clave) ?? null
    : null;
  const a = Array.isArray(localidades) ? buscar(params.get("a")) : null;
  const b = Array.isArray(localidades) ? buscar(params.get("b")) : null;
  return { a, b, comparable: Boolean(a && b && a.clave_oficial !== b.clave_oficial) };
}

export function urlDeComparacion(a, b) {
  const params = new URLSearchParams();
  if (CVEGEO.test(a?.clave_oficial ?? "")) params.set("a", a.clave_oficial);
  if (CVEGEO.test(b?.clave_oficial ?? "")) params.set("b", b.clave_oficial);
  const query = params.toString();
  return `#/comparar${query ? `?${query}` : ""}`;
}

const ETIQUETA_ESTADO = new Map([
  ["SIN_DATO", SIN_DATO],
  ["RESERVADO", "Reservado"],
  ["NO_APLICA", "No aplica"],
]);

// Solo un estado DISPONIBLE con entero muestra número (0 incluido). Cualquier
// otro estado muestra su etiqueta y nunca convierte la ausencia en cero.
// Unidad, universo, periodo, fuente y estado se conservan en cada fila.
export function observacionesParaTabla(observaciones) {
  return observaciones.map(({ valor, ...metadatos }) => ({
    ...metadatos,
    conteo: metadatos.estado === "DISPONIBLE"
      ? formatearValor(valor)
      : (ETIQUETA_ESTADO.get(metadatos.estado) ?? SIN_DATO),
  }));
}

