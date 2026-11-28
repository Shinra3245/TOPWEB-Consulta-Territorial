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

export function observacionesParaTabla(observaciones) {
  const formato = new Intl.NumberFormat("es-MX");
  return observaciones.map(({ valor, ...metadatos }) => ({
    ...metadatos,
    conteo: valor === null ? "Sin dato" : formato.format(valor),
  }));
}

