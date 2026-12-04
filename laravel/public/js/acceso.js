/* Flujo cliente de acceso con Firebase Authentication y verificación de identidad/rol en servidor.
   - Fail-closed: los controles inician deshabilitados en SSR y solo se habilitan tras inicializar el SDK.
   - Persistencia explícita: initializeAuth con [browserSessionPersistence, inMemoryPersistence] (nunca IndexedDB/local).
   - Envía Authorization: Bearer <ID token> a GET /api/v1/perfil (sin cookies de auth ni rol en cliente).
   - Nunca escribe contraseñas ni tokens en consola, URL ni localStorage.
   - Limpia todo el estado local y cancela peticiones en curso al cerrar o cambiar sesión. */

const FIREBASE_APP_SDK = "https://www.gstatic.com/firebasejs/12.1.0/firebase-app.js";
const FIREBASE_AUTH_SDK = "https://www.gstatic.com/firebasejs/12.1.0/firebase-auth.js";

const root = document.getElementById("main-content");
if (root) {
  const perfilUrl = root.dataset.perfilUrl || "/api/v1/perfil";
  const rawConfig = root.dataset.firebaseConfig || "";

  const form = root.querySelector("[data-auth-form]");
  const emailInput = document.getElementById("acceso-email");
  const passwordInput = document.getElementById("acceso-password");
  const passwordGroup = root.querySelector("[data-password-group]");
  const loginOptions = root.querySelector("[data-login-options]");
  const persistCheckbox = document.getElementById("acceso-persist-session");
  const togglePasswordBtn = root.querySelector("[data-toggle-password]");
  const toggleResetBtn = root.querySelector("[data-toggle-reset]");
  const cancelResetBtn = root.querySelector("[data-cancel-reset]");
  const submitBtn = root.querySelector("[data-auth-submit]");
  const headingEl = root.querySelector("[data-auth-heading]");
  const leadEl = root.querySelector("[data-auth-lead]");

  const statusEl = root.querySelector("[data-auth-status]");
  const errorEl = root.querySelector("[data-auth-error]");
  const sessionPanel = root.querySelector("[data-auth-session]");
  const forbiddenPanel = root.querySelector("[data-auth-forbidden]");
  const signoutBtn = root.querySelector("[data-auth-signout]");
  const signoutForbiddenBtn = root.querySelector("[data-auth-signout-forbidden]");

  const profileNombre = root.querySelector("[data-profile-nombre]");
  const profileCorreo = root.querySelector("[data-profile-correo]");
  const profileRol = root.querySelector("[data-profile-rol]");

  const interactiveControls = [
    emailInput,
    passwordInput,
    persistCheckbox,
    togglePasswordBtn,
    toggleResetBtn,
    submitBtn,
  ].filter(Boolean);

  let resetMode = false;
  let busy = false;
  let sdkReady = false;
  let authInstance = null;
  let authMod = null;
  let activeController = null;
  let requestSeq = 0;

  function setControlsEnabled(enabled) {
    for (const el of interactiveControls) {
      el.disabled = !enabled;
      if (enabled) {
        el.removeAttribute("aria-disabled");
      } else {
        el.setAttribute("aria-disabled", "true");
      }
    }
  }

  function setError(message) {
    if (!errorEl) return;
    if (message) {
      errorEl.textContent = message;
      errorEl.hidden = false;
    } else {
      errorEl.textContent = "";
      errorEl.hidden = true;
    }
  }

  function setStatus(message) {
    if (!statusEl) return;
    if (message) {
      statusEl.textContent = message;
      statusEl.hidden = false;
    } else {
      statusEl.textContent = "";
      statusEl.hidden = true;
    }
  }

  function clearProfileState() {
    if (activeController) {
      activeController.abort();
      activeController = null;
    }
    requestSeq += 1;
    if (profileNombre) profileNombre.textContent = "—";
    if (profileCorreo) profileCorreo.textContent = "—";
    if (profileRol) profileRol.textContent = "—";
    if (sessionPanel) sessionPanel.hidden = true;
    if (forbiddenPanel) forbiddenPanel.hidden = true;
  }

  function clearSensitiveInputs() {
    if (passwordInput) {
      passwordInput.value = "";
      passwordInput.type = "password";
    }
    if (togglePasswordBtn) {
      togglePasswordBtn.setAttribute("aria-pressed", "false");
      togglePasswordBtn.setAttribute("aria-label", "Mostrar contraseña");
    }
  }

  function setBusy(nextBusy) {
    busy = nextBusy;
    if (submitBtn) {
      submitBtn.disabled = nextBusy || !sdkReady;
      submitBtn.textContent = nextBusy
        ? (resetMode ? "Enviando solicitud…" : "Verificando acceso…")
        : (resetMode ? "Enviar enlace de restablecimiento" : "Iniciar sesión");
    }
    if (signoutBtn) signoutBtn.disabled = nextBusy;
    if (signoutForbiddenBtn) signoutForbiddenBtn.disabled = nextBusy;
  }

  function setResetMode(enabled) {
    resetMode = enabled;
    setError("");
    setStatus("");
    if (passwordGroup) passwordGroup.hidden = enabled;
    if (loginOptions) loginOptions.hidden = enabled;
    if (cancelResetBtn) cancelResetBtn.hidden = !enabled;
    if (headingEl) headingEl.textContent = enabled ? "Restablecer contraseña" : "Iniciar sesión";
    if (leadEl) {
      leadEl.textContent = enabled
        ? "Escribe el correo de tu cuenta autorizada para solicitar un enlace de recuperación."
        : "Ingresa con tu cuenta autorizada para validar tu identidad y consultar tu perfil.";
    }
    if (submitBtn) {
      submitBtn.textContent = enabled ? "Enviar enlace de restablecimiento" : "Iniciar sesión";
    }
    clearSensitiveInputs();
  }

  function mapFirebaseError(err) {
    const code = err && typeof err.code === "string" ? err.code : "";
    switch (code) {
      case "auth/invalid-credential":
      case "auth/wrong-password":
      case "auth/user-not-found":
        return "No fue posible iniciar sesión con ese correo y contraseña.";
      case "auth/invalid-email":
        return "Escribe un correo electrónico válido.";
      case "auth/too-many-requests":
        return "Demasiados intentos. Espera unos minutos antes de volver a intentarlo.";
      case "auth/network-request-failed":
        return "No se pudo conectar con el servicio de identidad. Revisa tu conexión.";
      case "auth/user-disabled":
        return "Esta cuenta se encuentra deshabilitada.";
      default:
        return "No se pudo completar la autenticación en este momento.";
    }
  }

  async function verifyProfileOnServer(user) {
    clearProfileState();
    const seq = requestSeq;
    const controller = new AbortController();
    activeController = controller;

    if (form) form.hidden = true;
    setError("");
    setStatus("Verificando identidad y perfil en el servidor…");

    try {
      const idToken = await user.getIdToken();
      if (seq !== requestSeq || controller.signal.aborted) return;

      const response = await fetch(perfilUrl, {
        method: "GET",
        headers: {
          Accept: "application/json",
          Authorization: `Bearer ${idToken}`,
        },
        cache: "no-store",
        credentials: "omit",
        signal: controller.signal,
      });

      if (seq !== requestSeq || controller.signal.aborted) return;

      let payload = null;
      try {
        payload = await response.json();
      } catch {
        payload = null;
      }

      if (response.ok && payload && typeof payload.rol === "string") {
        setStatus("");
        if (profileNombre) profileNombre.textContent = payload.nombre || "Sin nombre registrado";
        if (profileCorreo) profileCorreo.textContent = payload.correo || "—";
        if (profileRol) profileRol.textContent = payload.rol;
        if (sessionPanel) sessionPanel.hidden = false;
        if (form) form.hidden = true;
        clearSensitiveInputs();
        return;
      }

      if (response.status === 403) {
        setStatus("");
        if (forbiddenPanel) forbiddenPanel.hidden = false;
        if (form) form.hidden = true;
        clearSensitiveInputs();
        return;
      }

      if (response.status === 401) {
        setStatus("");
        if (form) form.hidden = false;
        setError("La sesión no es válida o expiró. Vuelve a iniciar sesión.");
        return;
      }

      if (response.status === 503) {
        setStatus("");
        if (form) form.hidden = false;
        setError("El servicio de verificación de identidad o la base de datos no están disponibles temporalmente.");
        return;
      }

      setStatus("");
      if (form) form.hidden = false;
      setError("El servidor respondió de forma inesperada al consultar el perfil.");
    } catch {
      if (seq !== requestSeq || controller.signal.aborted) return;
      setStatus("");
      if (form) form.hidden = false;
      setError("No fue posible verificar tu perfil con el servidor.");
    } finally {
      if (activeController === controller) {
        activeController = null;
      }
    }
  }

  async function handleSignOut() {
    clearProfileState();
    clearSensitiveInputs();
    setError("");
    setStatus("Cerrando sesión…");
    setBusy(true);
    try {
      if (authMod && authInstance) {
        await authMod.signOut(authInstance);
      }
    } catch {
      setError("No se pudo confirmar el cierre de sesión con el proveedor, pero el estado local se limpió.");
    } finally {
      clearProfileState();
      clearSensitiveInputs();
      if (form) form.hidden = false;
      setStatus("");
      setBusy(false);
    }
  }

  // Bloquea cualquier envío nativo del formulario desde el primer momento (fail-closed).
  if (form) {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (busy || !sdkReady || !authInstance || !authMod) return;
      setError("");
      setStatus("");

      const email = (emailInput?.value || "").trim();
      const password = passwordInput?.value || "";

      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
        setError("Escribe un correo electrónico válido.");
        emailInput?.focus();
        return;
      }

      if (!resetMode && password.length < 6) {
        setError("Escribe tu contraseña.");
        passwordInput?.focus();
        return;
      }

      setBusy(true);
      try {
        if (resetMode) {
          await authMod.sendPasswordResetEmail(authInstance, email);
          setStatus("Si el correo corresponde a una cuenta registrada, recibirás un enlace para restablecer tu contraseña.");
          return;
        }

        const persistence = persistCheckbox?.checked
          ? authMod.browserSessionPersistence
          : authMod.inMemoryPersistence;
        await authMod.setPersistence(authInstance, persistence);

        const credential = await authMod.signInWithEmailAndPassword(authInstance, email, password);
        clearSensitiveInputs();
        if (credential && credential.user) {
          await verifyProfileOnServer(credential.user);
        }
      } catch (err) {
        clearSensitiveInputs();
        setError(mapFirebaseError(err));
      } finally {
        setBusy(false);
      }
    });
  }

  if (togglePasswordBtn && passwordInput) {
    togglePasswordBtn.addEventListener("click", () => {
      const visible = passwordInput.type === "text";
      passwordInput.type = visible ? "password" : "text";
      togglePasswordBtn.setAttribute("aria-pressed", visible ? "false" : "true");
      togglePasswordBtn.setAttribute("aria-label", visible ? "Mostrar contraseña" : "Ocultar contraseña");
    });
  }

  if (toggleResetBtn) {
    toggleResetBtn.addEventListener("click", () => setResetMode(true));
  }
  if (cancelResetBtn) {
    cancelResetBtn.addEventListener("click", () => setResetMode(false));
  }
  if (signoutBtn) {
    signoutBtn.addEventListener("click", handleSignOut);
  }
  if (signoutForbiddenBtn) {
    signoutForbiddenBtn.addEventListener("click", handleSignOut);
  }

  setControlsEnabled(false);

  if (rawConfig && form) {
    let firebaseConfig = null;
    try {
      firebaseConfig = JSON.parse(rawConfig);
    } catch {
      firebaseConfig = null;
    }

    if (firebaseConfig) {
      setStatus("Inicializando servicio de identidad…");
      (async () => {
        try {
          const [appMod, importedAuth] = await Promise.all([
            import(FIREBASE_APP_SDK),
            import(FIREBASE_AUTH_SDK),
          ]);
          authMod = importedAuth;
          const app = appMod.getApps().length > 0
            ? appMod.getApp()
            : appMod.initializeApp(firebaseConfig);

          // Evita la persistencia por defecto (IndexedDB/local) usando explícitamente sesión de pestaña o memoria.
          const allowedPersistence = [
            authMod.browserSessionPersistence,
            authMod.inMemoryPersistence,
          ];
          if (typeof authMod.initializeAuth === "function") {
            try {
              authInstance = authMod.initializeAuth(app, {
                persistence: allowedPersistence,
              });
            } catch (initErr) {
              if (initErr && initErr.code === "auth/already-initialized" && typeof authMod.getAuth === "function") {
                authInstance = authMod.getAuth(app);
                await authMod.setPersistence(authInstance, authMod.browserSessionPersistence);
              } else {
                throw initErr;
              }
            }
          } else {
            authInstance = authMod.getAuth(app);
            await authMod.setPersistence(authInstance, authMod.browserSessionPersistence);
          }

          sdkReady = true;
          setStatus("");
          setControlsEnabled(true);

          authMod.onAuthStateChanged(authInstance, (user) => {
            if (!user) {
              clearProfileState();
              clearSensitiveInputs();
              setStatus("");
              if (form) form.hidden = false;
              return;
            }
            verifyProfileOnServer(user);
          });
        } catch {
          sdkReady = false;
          authInstance = null;
          clearSensitiveInputs();
          setControlsEnabled(false);
          setStatus("");
          setError("No fue posible inicializar el SDK de autenticación. Los campos permanecen deshabilitados por seguridad.");
        }
      })();
    }
  }
}
