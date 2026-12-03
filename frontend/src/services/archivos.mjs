// Servicios de archivos del cliente. Las rutas, el nombre del campo multipart y
// los parámetros los recibe el llamador desde el contrato de API v1
// (docs/contratos/openapi-v1.yaml); este módulo no fija endpoints.

function exigirRuta(ruta) {
  if (typeof ruta !== "string" || !ruta.startsWith("/") || /[?#]/.test(ruta)) {
    throw new TypeError("Se requiere una ruta interna sin query ni fragmento.");
  }
}

// Un valor ausente no debe llegar al servidor como texto "undefined" o "null".
function construirQuery(parametros = {}) {
  const query = new URLSearchParams();
  for (const [clave, valor] of Object.entries(parametros)) {
    const valido = typeof valor === "string" ? valor !== "" : Number.isFinite(valor);
    if (!valido) throw new TypeError(`Falta el valor del parámetro ${clave}.`);
    query.append(clave, String(valor));
  }
  return query.toString();
}

export async function importarCsv(request, ruta, campo, archivo, signal) {
  exigirRuta(ruta);
  if (typeof campo !== "string" || campo === "") {
    throw new TypeError("Se requiere el nombre del campo multipart.");
  }
  if (!(archivo instanceof Blob)) throw new TypeError("Se requiere un archivo CSV.");
  const body = new FormData();
  body.append(campo, archivo);
  return request(ruta, { method: "POST", body, signal });
}

export async function descargarFicha(request, ruta, parametros, nombre, signal) {
  exigirRuta(ruta);
  if (typeof nombre !== "string" || nombre === "") {
    throw new TypeError("Se requiere el nombre del archivo a descargar.");
  }
  const query = construirQuery(parametros);
  const blob = await request(query ? `${ruta}?${query}` : ruta, { pdf: true, signal });
  // Una respuesta que llega tarde (la sesión cambió o se canceló) no debe guardar ningún archivo.
  if (signal?.aborted) throw signal.reason ?? new DOMException("Descarga cancelada.", "AbortError");
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = nombre;
  try {
    link.click();
  } finally {
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
}
