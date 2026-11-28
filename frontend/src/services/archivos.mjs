// Rutas y nombre del campo multipart los provee el contrato acordado del API.
export async function importarCsv(request, ruta, campo, archivo, signal) {
  if (!campo) throw new TypeError("Se requiere el nombre del campo multipart.");
  const body = new FormData();
  body.append(campo, archivo);
  return request(ruta, { method: "POST", body, signal });
}

export async function descargarFicha(request, ruta, parametros, nombre, signal) {
  const query = new URLSearchParams(parametros);
  const suffix = query.toString();
  const blob = await request(`${ruta}${suffix ? `?${suffix}` : ""}`, { pdf: true, signal });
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
