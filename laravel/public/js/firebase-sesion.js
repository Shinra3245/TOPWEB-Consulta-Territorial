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


/**
 * JSON con enteros exactos, determinista y sin marcadores: BigInt se escribe como literal decimal;
 * el resto sigue la semántica de JSON.stringify (toJSON, undefined/funciones omitidos en objetos y
 * null en arreglos, números no finitos → null). Las cadenas se escapan con JSON.stringify, así que
 * ningún texto del usuario puede confundirse con un número.
 */
export function jsonExacto(valor) {
  const pila = new Set();
  const ser = (v, enArreglo) => {
    if (v !== null && typeof v === "object" && typeof v.toJSON === "function") v = v.toJSON();
    switch (typeof v) {
      case "bigint":
        return v.toString();
      case "string":
      case "boolean":
        return JSON.stringify(v);
      case "number":
        return Number.isFinite(v) ? JSON.stringify(v) : "null";
      case "undefined":
      case "function":
      case "symbol":
        return enArreglo ? "null" : undefined;
      default:
        break;
    }
    if (v === null) return "null";
    if (pila.has(v)) throw new TypeError("Estructura circular en el cuerpo JSON.");
    pila.add(v);
    try {
      if (Array.isArray(v)) return `[${v.map((x) => ser(x, true)).join(",")}]`;
      const partes = [];
      for (const k of Object.keys(v)) {
        const t = ser(v[k], false);
        if (t !== undefined) partes.push(`${JSON.stringify(k)}:${t}`);
      }
      return `{${partes.join(",")}}`;
    } finally {
      pila.delete(v);
    }
  };
  return ser(valor, false);
}

/** ¿El motor expone el texto fuente en el reviver de JSON.parse (context.source)? */
export const PARSE_CON_FUENTE = (() => {
  try {
    let ok = false;
    JSON.parse("[9007199254740993]", (_k, v, ctx) => {
      if (typeof v === "number" && ctx && ctx.source === "9007199254740993") ok = true;
      return v;
    });
    return ok;
  } catch {
    return false;
  }
})();

/** Analizador JSON estricto (RFC 8259) que conserva como BigInt los enteros fuera del rango seguro. */
export const JSON_MAX_PROFUNDIDAD = 512;

export function parseJsonExactoManual(texto) {
  if (typeof texto !== "string") throw new TypeError("Se esperaba texto JSON.");
  let i = 0;
  let prof = 0;
  const n = texto.length;
  const err = () => { throw new SyntaxError(`JSON inválido en la posición ${i}`); };
  const ws = () => { while (i < n && " \t\n\r".includes(texto[i])) i++; };
  const valor = () => {
    ws();
    const c = texto[i];
    if (c === "{" || c === "[") {
      if (++prof > JSON_MAX_PROFUNDIDAD) throw new SyntaxError(`JSON demasiado anidado (máximo ${JSON_MAX_PROFUNDIDAD} niveles)`);
    }
    if (c === "{") {
      i++;
      const o = {};
      ws();
      if (texto[i] === "}") { i++; prof--; return o; }
      for (;;) {
        ws();
        if (texto[i] !== '"') err();
        const k = cadena();
        ws();
        if (texto[i++] !== ":") err();
        // Como JSON.parse: la última aparición de una clave gana; "__proto__" queda como propiedad propia.
        Object.defineProperty(o, k, { value: valor(), enumerable: true, writable: true, configurable: true });
        ws();
        if (texto[i] === ",") { i++; continue; }
        if (texto[i] === "}") { i++; prof--; return o; }
        err();
      }
    }
    if (c === "[") {
      i++;
      const a = [];
      ws();
      if (texto[i] === "]") { i++; prof--; return a; }
      for (;;) {
        a.push(valor());
        ws();
        if (texto[i] === ",") { i++; continue; }
        if (texto[i] === "]") { i++; prof--; return a; }
        err();
      }
    }
    if (c === '"') return cadena();
    for (const [lit, v] of [["true", true], ["false", false], ["null", null]]) {
      if (texto.startsWith(lit, i)) { i += lit.length; return v; }
    }
    const m = /-?(?:0|[1-9][0-9]*)(\.[0-9]+)?([eE][-+]?[0-9]+)?/y;
    m.lastIndex = i;
    const r = m.exec(texto);
    if (!r) err();
    i = m.lastIndex;
    const num = Number(r[0]);
    return !r[1] && !r[2] && !Number.isSafeInteger(num) ? BigInt(r[0]) : num;
  };
  const cadena = () => {
    // Delimita la cadena respetando escapes y la decodifica con JSON.parse (exacto y estricto).
    const ini = i++;
    while (i < n && texto[i] !== '"') {
      if (texto[i] === "\\") i++;
      else if (texto.charCodeAt(i) < 0x20) err();
      i++;
    }
    if (i >= n) err();
    i++;
    return JSON.parse(texto.slice(ini, i));
  };
  const res = valor();
  ws();
  if (i !== n) err();
  return res;
}

/**
 * JSON.parse que conserva como BigInt los enteros fuera del rango seguro. Usa context.source del
 * motor si existe y, si no, el analizador manual: nunca devuelve un entero redondeado.
 */
export function parseJsonExacto(texto) {
  if (!PARSE_CON_FUENTE) return parseJsonExactoManual(texto);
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
