/* Módulo compartido de sesión Firebase Authentication para Consulta Territorial.
   - Único punto de inicialización del SDK modular Firebase (evita duplicar proveedores).
   - Persistencia explícita: initializeAuth con [browserSessionPersistence, inMemoryPersistence]
     (nunca getAuth() con IndexedDB/localStorage por defecto).
   - Nunca escribe contraseñas ni ID tokens en URL, consola ni localStorage.
   - Todas las peticiones protegidas envían Authorization: Bearer <ID token> con credentials: 'omit'. */

export const FIREBASE_APP_SDK = "https://www.gstatic.com/firebasejs/12.1.0/firebase-app.js";
export const FIREBASE_AUTH_SDK = "https://www.gstatic.com/firebasejs/12.1.0/firebase-auth.js";

let cachedSessionPromise = null;

export function parseFirebaseConfig(rawConfig) {
  if (!rawConfig) return null;
  try {
    const parsed = JSON.parse(rawConfig);
    if (
      parsed &&
      typeof parsed.apiKey === "string" &&
      typeof parsed.authDomain === "string" &&
      typeof parsed.projectId === "string" &&
      typeof parsed.appId === "string"
    ) {
      return parsed;
    }
    return null;
  } catch {
    return null;
  }
}

export async function initFirebaseSession(firebaseConfig) {
  if (cachedSessionPromise) {
    return cachedSessionPromise;
  }

  cachedSessionPromise = (async () => {
    const [appMod, authMod] = await Promise.all([
      import(FIREBASE_APP_SDK),
      import(FIREBASE_AUTH_SDK),
    ]);

    const app = appMod.getApps().length > 0
      ? appMod.getApp()
      : appMod.initializeApp(firebaseConfig);

    const allowedPersistence = [
      authMod.browserSessionPersistence,
      authMod.inMemoryPersistence,
    ];

    let auth = null;
    if (typeof authMod.initializeAuth === "function") {
      try {
        auth = authMod.initializeAuth(app, { persistence: allowedPersistence });
      } catch (initErr) {
        if (initErr && initErr.code === "auth/already-initialized" && typeof authMod.getAuth === "function") {
          auth = authMod.getAuth(app);
          await authMod.setPersistence(auth, authMod.browserSessionPersistence);
        } else {
          throw initErr;
        }
      }
    } else {
      auth = authMod.getAuth(app);
      await authMod.setPersistence(auth, authMod.browserSessionPersistence);
    }

    return { app, auth, authMod };
  })();

  try {
    return await cachedSessionPromise;
  } catch (err) {
    cachedSessionPromise = null;
    throw err;
  }
}


/** JSON con enteros exactos: BigInt se serializa como literal numérico decimal sin redondeo. */
export function jsonExacto(valor) {
  const marcas = [];
  const nonce = Array.from({ length: 4 }, () => Math.random().toString(36).slice(2)).join("");
  const texto = JSON.stringify(valor, (_k, v) => {
    if (typeof v === "bigint") {
      marcas.push(v.toString());
      return `@@BIG_${nonce}_${marcas.length - 1}@@`;
    }
    return v;
  });
  return texto.replace(new RegExp(`"@@BIG_${nonce}_(\\d+)@@"`, "g"), (_m, i) => marcas[Number(i)]);
}

/** JSON.parse que conserva como BigInt los enteros fuera del rango seguro (usa el texto fuente). */
export function parseJsonExacto(texto) {
  return JSON.parse(texto, (_k, v, ctx) => {
    if (typeof v === "number" && !Number.isSafeInteger(v) && ctx && typeof ctx.source === "string" && /^-?[0-9]+$/.test(ctx.source)) {
      return BigInt(ctx.source);
    }
    return v;
  });
}

async function leerJson(response) {
  try {
    return parseJsonExacto(await response.text());
  } catch {
    return null;
  }
}

function validarRutaApi(url) {
  const destino = new URL(url, window.location.origin);
  if (destino.origin !== window.location.origin || !destino.pathname.startsWith("/api/v1/")) {
    throw new TypeError("Destino de API no permitido");
  }
  return destino.href;
}

export async function apiFetchJson(url, user, signal) {
  url = validarRutaApi(url);
  const idToken = await user.getIdToken();
  if (signal && signal.aborted) {
    throw new DOMException("Aborted", "AbortError");
  }

  const response = await fetch(url, {
    method: "GET",
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${idToken}`,
    },
    cache: "no-store",
    credentials: "omit",
    redirect: "error",
    signal,
  });

  const payload = await leerJson(response);

  return {
    ok: response.ok,
    status: response.status,
    payload,
  };
}

export async function apiFetchPdf(url, user, signal) {
  url = validarRutaApi(url);
  const idToken = await user.getIdToken();
  if (signal && signal.aborted) {
    throw new DOMException("Aborted", "AbortError");
  }

  const response = await fetch(url, {
    method: "GET",
    headers: {
      Accept: "application/pdf, application/json",
      Authorization: `Bearer ${idToken}`,
    },
    cache: "no-store",
    credentials: "omit",
    redirect: "error",
    signal,
  });

  if (signal && signal.aborted) {
    throw new DOMException("Aborted", "AbortError");
  }

  if (!response.ok) {
    let payload = null;
    try {
      payload = await response.json();
    } catch {
      payload = null;
    }
    return {
      ok: false,
      status: response.status,
      payload,
      blob: null,
    };
  }

  const contentType = (response.headers.get("content-type") || "").toLowerCase();
  if (!contentType.startsWith("application/pdf")) {
    return {
      ok: false,
      status: response.status,
      payload: {
        error: "INVALID_PDF",
        message: "La respuesta del servidor no tiene tipo application/pdf.",
      },
      blob: null,
    };
  }

  const buffer = await response.arrayBuffer();
  if (signal && signal.aborted) {
    throw new DOMException("Aborted", "AbortError");
  }

  const bytes = new Uint8Array(buffer);
  const validSignature =
    bytes.length >= 5 &&
    bytes[0] === 0x25 &&
    bytes[1] === 0x50 &&
    bytes[2] === 0x44 &&
    bytes[3] === 0x46 &&
    bytes[4] === 0x2d;

  if (!validSignature) {
    return {
      ok: false,
      status: response.status,
      payload: {
        error: "INVALID_PDF",
        message: "El archivo recibido no tiene una firma PDF válida (%PDF-).",
      },
      blob: null,
    };
  }

  return {
    ok: true,
    status: response.status,
    payload: null,
    blob: new Blob([buffer], { type: "application/pdf" }),
  };
}

export async function apiRequestJson(url, user, { method = "POST", body = null, signal = undefined } = {}) {
  url = validarRutaApi(url);
  const idToken = await user.getIdToken();
  if (signal && signal.aborted) {
    throw new DOMException("Aborted", "AbortError");
  }

  const headers = {
    Accept: "application/json",
    Authorization: `Bearer ${idToken}`,
  };
  const init = {
    method,
    headers,
    cache: "no-store",
    credentials: "omit",
    redirect: "error",
    signal,
  };

  if (body !== null && method !== "GET" && method !== "DELETE") {
    headers["Content-Type"] = "application/json";
    init.body = jsonExacto(body);
  }

  const response = await fetch(url, init);
  if (signal && signal.aborted) {
    throw new DOMException("Aborted", "AbortError");
  }

  const payload = response.status !== 204 ? await leerJson(response) : null;

  return {
    ok: response.ok,
    status: response.status,
    payload,
  };
}

export async function apiUploadMultipart(url, user, formData, signal) {
  url = validarRutaApi(url);
  const idToken = await user.getIdToken();
  if (signal && signal.aborted) {
    throw new DOMException("Aborted", "AbortError");
  }

  const response = await fetch(url, {
    method: "POST",
    headers: {
      Accept: "application/json",
      Authorization: `Bearer ${idToken}`,
    },
    body: formData,
    cache: "no-store",
    credentials: "omit",
    redirect: "error",
    signal,
  });

  if (signal && signal.aborted) {
    throw new DOMException("Aborted", "AbortError");
  }

  const payload = await leerJson(response);

  return {
    ok: response.ok,
    status: response.status,
    payload,
  };
}

/**
 * La cabecera se renderiza en servidor sin conocer la sesión (vive en el
 * navegador). Ocultar "Iniciar sesión" mientras hay usuario evita mostrar un
 * estado contradictorio; el cierre de sesión sigue en el panel de la vista.
 */
export function syncHeaderSession(active) {
  for (const link of document.querySelectorAll(".header-signin")) {
    link.hidden = Boolean(active);
  }
}
