// Cliente público de la API /api/v1 para salud y llamadas sin sesión. Las rutas
// protegidas usan clienteAutenticado.mjs y obtienen Bearer del proveedor real.

export const API_BASE = "/api/v1";

export class APIError extends Error {
  constructor(message, code, status, options) {
    super(message, options);
    this.name = "APIError";
    this.code = code;
    this.status = status;
  }
}

export const esNoConfigurada = (e) =>
  e instanceof APIError && (e.code === "NOT_CONFIGURED" || e.status === 503);

export async function request(
  path,
  { signal, timeoutMs = 10000, fetchImpl = globalThis.fetch } = {},
) {
  const timeout = AbortSignal.timeout(timeoutMs);
  const combined = signal ? AbortSignal.any([signal, timeout]) : timeout;
  let response;
  try {
    response = await fetchImpl(`${API_BASE}${path}`, {
      method: "GET",
      headers: { Accept: "application/json" },
      signal: combined,
    });
  } catch (error) {
    // Cancelación del llamador: se propaga para que la vista la ignore.
    if (signal?.aborted) throw error;
    throw new APIError(
      error?.name === "TimeoutError"
        ? "La API tardó demasiado en responder."
        : "No se pudo conectar con la API.",
      "CONNECTION_ERROR",
      0,
    );
  }
  let data = null;
  try {
    data = await response.json();
  } catch {
    if (response.ok)
      throw new APIError(
        "La API no devolvió un documento JSON válido.",
        "INVALID_RESPONSE",
        response.status,
      );
  }
  if (!response.ok)
    throw new APIError(
      data?.message || "No se pudo completar la solicitud.",
      data?.error || "API_ERROR",
      response.status,
    );
  return data;
}

export const api = {
  health: (opts) => request("/health", opts),
  ready: (opts) => request("/ready", opts),
  localidades: (opts) => request("/localidades", opts),
  fuentes: (opts) => request("/fuentes", opts),
};
