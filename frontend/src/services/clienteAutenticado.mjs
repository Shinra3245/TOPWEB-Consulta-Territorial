// Cliente por capacidad: Firebase queda inyectado desde el arranque de la app.
// No importa ni inicializa un proyecto Firebase que aún no está configurado.
export class ApiError extends Error {
  constructor(status, body, options) {
    super(body?.message ?? `La solicitud falló (HTTP ${status}).`, options);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}

export function crearCliente(getToken, fetchImpl = globalThis.fetch) {
  if (typeof getToken !== "function") {
    throw new TypeError("Se requiere un proveedor de token.");
  }

  return async function request(path, {
    method = "GET", body, pdf = false, signal, timeoutMs = 10000,
  } = {}) {
    if (typeof path !== "string" || !path.startsWith("/")) {
      throw new TypeError("Se requiere una ruta interna de la API.");
    }
    const url = new URL(`/api/v1${path}`, "https://topweb.invalid");
    if (!url.pathname.startsWith("/api/v1/")) {
      throw new TypeError("La ruta debe permanecer bajo /api/v1.");
    }

    const timeout = AbortSignal.timeout(timeoutMs);
    const combined = signal ? AbortSignal.any([signal, timeout]) : timeout;
    combined.throwIfAborted();
    const token = await getToken();
    combined.throwIfAborted();
    if (!token) throw new ApiError(401, { message: "Inicia sesión." });

    const accept = pdf ? "application/pdf" : "application/json";
    const headers = { Accept: accept, Authorization: `Bearer ${token}` };
    const multipart = typeof FormData !== "undefined" && body instanceof FormData;
    if (body !== undefined && !multipart) headers["Content-Type"] = "application/json";

    let response;
    try {
      response = await fetchImpl(url.pathname + url.search, {
        method,
        headers,
        signal: combined,
        redirect: "error",
        body: multipart || body === undefined ? body : JSON.stringify(body),
      });
    } catch (error) {
      if (combined.aborted) throw error;
      throw new ApiError(0, {
        error: "CONNECTION_ERROR",
        message: "No se pudo conectar con la API. Puedes intentarlo de nuevo.",
      }, { cause: error });
    }

    if (!response.ok) {
      const details = await response.json().catch((error) => {
        combined.throwIfAborted();
        if (!(error instanceof SyntaxError)) throw error;
        return null;
      });
      throw new ApiError(response.status, details);
    }
    if (pdf) {
      const type = response.headers.get("Content-Type")?.split(";")[0].trim().toLowerCase();
      if (type !== "application/pdf") {
        throw new ApiError(response.status, { message: "La respuesta no es un PDF." });
      }
      return response.blob();
    }
    if (response.status === 204) return null;
    try {
      return await response.json();
    } catch (error) {
      if (combined.aborted) throw error;
      if (!(error instanceof SyntaxError)) throw error;
      throw new ApiError(response.status, {
        error: "INVALID_RESPONSE",
        message: "La API no devolvió un documento JSON válido.",
      }, { cause: error });
    }
  };
}
