// Cliente por capacidad: Firebase queda inyectado desde el arranque de la app.
// No importa ni inicializa un proyecto Firebase que aún no está configurado.
// Solo envía el token a rutas bajo /api/v1 y nunca sigue redirecciones con él.
import { APIError } from "./api.mjs";

const METODOS_SIN_CUERPO = new Set(["GET", "HEAD"]);
const CABECERA_PDF = "%PDF-";

export class ApiError extends APIError {
  constructor(status, body, options) {
    const errorBody = body ?? {};
    super(
      errorBody.message ?? `La solicitud falló (HTTP ${status}).`,
      errorBody.error ?? "API_ERROR",
      status,
      options,
    );
    this.name = "ApiError";
    this.body = errorBody;
  }
}

export function crearCliente(getToken, fetchImpl = globalThis.fetch) {
  if (typeof getToken !== "function") {
    throw new TypeError("Se requiere un proveedor de token.");
  }

  return async function request(path, {
    method = "GET", body, pdf = false, signal, timeoutMs = 10000,
  } = {}) {
    const url = rutaDeApi(path);
    const verbo = validarPeticion(method, body, timeoutMs);

    const timeout = AbortSignal.timeout(timeoutMs);
    const ctx = {
      signal,
      timeout,
      combined: signal ? AbortSignal.any([signal, timeout]) : timeout,
    };

    const token = await obtenerToken(getToken, ctx);

    const headers = {
      Accept: pdf ? "application/pdf" : "application/json",
      Authorization: `Bearer ${token}`,
    };
    const multipart = typeof FormData !== "undefined" && body instanceof FormData;
    if (body !== undefined && !multipart) headers["Content-Type"] = "application/json";

    let response;
    try {
      response = await fetchImpl(url, {
        method: verbo,
        headers,
        signal: ctx.combined,
        redirect: "error",
        body: multipart || body === undefined ? body : JSON.stringify(body),
      });
    } catch (error) {
      throw errorDeTransporte(error, ctx);
    }

    if (!response.ok) {
      const datos = await leerErrorDeApi(response, ctx);
      throw new ApiError(response.status, datos);
    }
    if (pdf) return leerPdf(response, ctx);
    if (response.status === 204) return null;
    return leerJsonDeExito(response, ctx);
  };
}

// Ruta interna: debe empezar por "/" y, tras normalizar "..", seguir bajo /api/v1/.
function rutaDeApi(path) {
  if (typeof path !== "string" || !path.startsWith("/")) {
    throw new TypeError("Se requiere una ruta interna de la API.");
  }
  const url = new URL(`/api/v1${path}`, "https://topweb.invalid");
  if (!url.pathname.startsWith("/api/v1/")) {
    throw new TypeError("La ruta debe permanecer bajo /api/v1.");
  }
  return url.pathname + url.search;
}

function validarPeticion(method, body, timeoutMs) {
  if (typeof method !== "string" || method.length === 0) {
    throw new TypeError("El método HTTP debe ser texto.");
  }
  const verbo = method.toUpperCase();
  if (body !== undefined && METODOS_SIN_CUERPO.has(verbo)) {
    throw new TypeError(`El método ${verbo} no admite cuerpo.`);
  }
  if (!Number.isFinite(timeoutMs) || timeoutMs <= 0) {
    throw new TypeError("El timeout debe ser un número positivo de milisegundos.");
  }
  return verbo;
}

// Obtiene el token y comprueba cancelación/timeout antes de enviar la petición.
async function obtenerToken(getToken, ctx) {
  let token;
  const interrupcion = esperarInterrupcion(ctx.combined);
  try {
    token = await Promise.race([getToken(), interrupcion.promise]);
  } catch (error) {
    lanzarSiInterrumpido(ctx);
    throw new ApiError(401, {
      error: "AUTH_TOKEN_UNAVAILABLE",
      message: "No se pudo obtener tu sesión. Inicia sesión de nuevo.",
    }, { cause: error });
  } finally {
    interrupcion.limpiar();
  }
  lanzarSiInterrumpido(ctx);
  if (!token) {
    throw new ApiError(401, { error: "AUTH_REQUIRED", message: "Inicia sesión para continuar." });
  }
  return token;
}

function esperarInterrupcion(signal) {
  let rechazar;
  const promise = new Promise((_, reject) => { rechazar = reject; });
  const alInterrumpir = () => rechazar(signal.reason);
  if (signal.aborted) alInterrumpir();
  else signal.addEventListener("abort", alInterrumpir, { once: true });
  return {
    promise,
    limpiar: () => signal.removeEventListener("abort", alInterrumpir),
  };
}

function lanzarSiInterrumpido({ signal, timeout }) {
  if (signal?.aborted) throw signal.reason ?? new DOMException("Petición cancelada.", "AbortError");
  if (timeout.aborted) throw errorDeTimeout();
}

// Cancelación del llamador se propaga tal cual; timeout y red son errores recuperables.
function errorDeTransporte(error, { signal, timeout }) {
  if (signal?.aborted) return signal.reason ?? error;
  if (timeout.aborted) return errorDeTimeout(error);
  return new ApiError(0, {
    error: "CONNECTION_ERROR",
    message: "No se pudo conectar con la API. Puedes intentarlo de nuevo.",
  }, { cause: error });
}

function errorDeTimeout(cause) {
  return new ApiError(0, {
    error: "TIMEOUT",
    message: "La API tardó demasiado en responder. Puedes intentarlo de nuevo.",
  }, { cause });
}

// Error HTTP: el estado ya describe el fallo; un cuerpo ilegible no lo oculta.
async function leerErrorDeApi(response, ctx) {
  try {
    const datos = await response.json();
    return datos !== null && typeof datos === "object" ? datos : { error: "API_ERROR" };
  } catch (error) {
    if (ctx.signal?.aborted || ctx.timeout.aborted) throw errorDeTransporte(error, ctx);
    return { error: "API_ERROR" };
  }
}

async function leerJsonDeExito(response, ctx) {
  try {
    return await response.json();
  } catch (error) {
    if (error instanceof SyntaxError) {
      throw new ApiError(response.status, {
        error: "INVALID_RESPONSE",
        message: "La API no devolvió un documento JSON válido.",
      }, { cause: error });
    }
    throw errorDeTransporte(error, ctx);
  }
}

async function leerPdf(response, ctx) {
  const tipo = response.headers.get("Content-Type")?.split(";")[0].trim().toLowerCase();
  if (tipo !== "application/pdf") {
    throw new ApiError(response.status, {
      error: "INVALID_RESPONSE",
      message: "La API no devolvió un PDF.",
    });
  }
  let blob;
  try {
    blob = await response.blob();
  } catch (error) {
    throw errorDeTransporte(error, ctx);
  }
  const cabecera = await blob.slice(0, CABECERA_PDF.length).text();
  if (cabecera !== CABECERA_PDF) {
    throw new ApiError(response.status, {
      error: "INVALID_RESPONSE",
      message: "El archivo recibido no es un PDF válido.",
    });
  }
  return blob;
}
