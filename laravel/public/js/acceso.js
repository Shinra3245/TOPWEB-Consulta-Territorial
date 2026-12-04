/* Flujo cliente de acceso con Firebase Authentication y verificación de identidad/rol en servidor.
   Reutiliza el proveedor único de ./firebase-sesion.js (sin duplicar inicialización). */

import {
  apiFetchJson,
  apiRequestJson,
  initFirebaseSession,
  parseFirebaseConfig,
} from "./firebase-sesion.js";

const root = document.getElementById("main-content");
if (root) {
  const perfilUrl = root.dataset.perfilUrl || "/api/v1/perfil";
  const registroUrl = root.dataset.registroUrl || "/api/v1/registro";
  const registroPublico = root.dataset.registroPublico === "1";
  const REENVIO_ESPERA_S = 60;
  const firebaseConfig = parseFirebaseConfig(root.dataset.firebaseConfig || "");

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

  const confirmGroup = root.querySelector("[data-confirm-group]");
  const confirmInput = document.getElementById("acceso-password-confirm");
  const toggleRegisterBtn = root.querySelector("[data-toggle-register]");
  const verifyPanel = root.querySelector("[data-auth-verify]");
  const verifyEmailEl = root.querySelector("[data-verify-email]");
  const verifyCheckBtn = root.querySelector("[data-verify-check]");
  const verifyResendBtn = root.querySelector("[data-verify-resend]");
  const verifySignoutBtn = root.querySelector("[data-verify-signout]");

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
    confirmInput,
    toggleRegisterBtn,
  ].filter(Boolean);

  let resetMode = false;
  let registerMode = false;
  let resendUntil = 0;
  let resendTimer = null;
  let registroIntentado = false;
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
    errorEl.textContent = message || "";
    errorEl.hidden = !message;
  }

  function setStatus(message) {
    if (!statusEl) return;
    statusEl.textContent = message || "";
    statusEl.hidden = !message;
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
    if (verifyPanel) verifyPanel.hidden = true;
  }

  function clearSensitiveInputs() {
    if (passwordInput) {
      passwordInput.value = "";
      passwordInput.type = "password";
    }
    if (confirmInput) confirmInput.value = "";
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
        ? (resetMode ? "Enviando solicitud…" : registerMode ? "Creando cuenta…" : "Verificando acceso…")
        : submitLabel();
    }
    if (verifyCheckBtn) verifyCheckBtn.disabled = nextBusy;
    if (verifySignoutBtn) verifySignoutBtn.disabled = nextBusy;
    updateResendButton();
    if (signoutBtn) signoutBtn.disabled = nextBusy;
    if (signoutForbiddenBtn) signoutForbiddenBtn.disabled = nextBusy;
  }

  function submitLabel() {
    return resetMode ? "Enviar enlace de restablecimiento" : registerMode ? "Crear cuenta" : "Iniciar sesión";
  }

  function updateResendButton() {
    if (!verifyResendBtn) return;
    const restante = Math.ceil((resendUntil - Date.now()) / 1000);
    verifyResendBtn.disabled = busy || restante > 0;
    verifyResendBtn.textContent = restante > 0
      ? `Reenviar correo de verificación (${restante} s)`
      : "Reenviar correo de verificación";
    if (restante <= 0 && resendTimer) {
      clearInterval(resendTimer);
      resendTimer = null;
    }
  }

  function startResendCooldown() {
    resendUntil = Date.now() + REENVIO_ESPERA_S * 1000;
    if (resendTimer) clearInterval(resendTimer);
    resendTimer = setInterval(updateResendButton, 1000);
    updateResendButton();
  }

  function showVerifyPanel(user) {
    clearProfileState();
    clearSensitiveInputs();
    setStatus("");
    if (form) form.hidden = true;
    if (verifyEmailEl) verifyEmailEl.textContent = (user && user.email) || "—";
    if (verifyPanel) verifyPanel.hidden = false;
    updateResendButton();
  }

  function setRegisterMode(enabled) {
    if (enabled && !registroPublico) return;
    if (enabled) setResetMode(false);
    registerMode = enabled;
    setError("");
    setStatus("");
    if (confirmGroup) confirmGroup.hidden = !enabled;
    if (loginOptions) loginOptions.hidden = enabled;
    if (cancelResetBtn) cancelResetBtn.hidden = !enabled;
    if (toggleRegisterBtn) toggleRegisterBtn.hidden = enabled;
    if (passwordInput) passwordInput.setAttribute("autocomplete", enabled ? "new-password" : "current-password");
    if (headingEl) headingEl.textContent = enabled ? "Crear cuenta" : "Iniciar sesión";
    if (leadEl) {
      leadEl.textContent = enabled
        ? "Crea una cuenta de consulta con tu correo. Deberás verificarlo antes de usar el sistema."
        : "Ingresa con tu cuenta autorizada para validar tu identidad y consultar tu perfil.";
    }
    if (submitBtn) submitBtn.textContent = submitLabel();
    clearSensitiveInputs();
  }

  function setResetMode(enabled) {
    if (enabled && registerMode) setRegisterMode(false);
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
      case "auth/email-already-in-use":
        return "No fue posible crear la cuenta con ese correo. Si ya tienes una, inicia sesión.";
      case "auth/weak-password":
        return "La contraseña es demasiado débil. Usa al menos 8 caracteres.";
      case "auth/operation-not-allowed":
        return "El registro con correo y contraseña no está habilitado en el proveedor de identidad.";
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
      const { ok, status, payload } = await apiFetchJson(perfilUrl, user, controller.signal);
      if (seq !== requestSeq || controller.signal.aborted) return;

      if (ok && payload && typeof payload.rol === "string") {
        setStatus("");
        if (profileNombre) profileNombre.textContent = payload.nombre || "Sin nombre registrado";
        if (profileCorreo) profileCorreo.textContent = payload.correo || "—";
        if (profileRol) profileRol.textContent = payload.rol;
        if (sessionPanel) sessionPanel.hidden = false;
        if (form) form.hidden = true;
        clearSensitiveInputs();
        return;
      }

      if (status === 403 && payload && payload.error === "EMAIL_NOT_VERIFIED") {
        showVerifyPanel(user);
        return;
      }

      if (status === 403 && registroPublico && !registroIntentado && payload && payload.error === "FORBIDDEN") {
        // Cuenta verificada aún sin fila en el servidor: alta explícita e idempotente (rol fijo consulta, lo decide el servidor).
        registroIntentado = true;
        setStatus("Registrando tu cuenta de consulta en el servidor…");
        const alta = await apiRequestJson(registroUrl, user, { method: "POST", signal: controller.signal });
        if (seq !== requestSeq || controller.signal.aborted) return;
        if (alta.ok) {
          activeController = null;
          await verifyProfileOnServer(user);
          return;
        }
        setStatus("");
        if (alta.status === 403 && alta.payload && alta.payload.error === "EMAIL_NOT_VERIFIED") {
          showVerifyPanel(user);
          return;
        }
        if (form) form.hidden = true;
        if (forbiddenPanel) forbiddenPanel.hidden = false;
        setError(alta.status === 409
          ? "Ese correo ya está asociado a otra cuenta del sistema. Contacta a la administración."
          : "No fue posible registrar tu cuenta en el servidor. Intenta más tarde.");
        return;
      }

      if (status === 403) {
        setStatus("");
        if (forbiddenPanel) forbiddenPanel.hidden = false;
        if (form) form.hidden = true;
        clearSensitiveInputs();
        return;
      }

      if (status === 401) {
        setStatus("");
        if (form) form.hidden = false;
        setError("La sesión no es válida o expiró. Vuelve a iniciar sesión.");
        return;
      }

      if (status === 503) {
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

  async function handleVerifyCheck() {
    if (busy || !authInstance || !authMod) return;
    const user = authInstance.currentUser;
    if (!user) return;
    setError("");
    setBusy(true);
    try {
      await user.reload();
      const actual = authInstance.currentUser;
      if (!actual || actual.emailVerified !== true) {
        setStatus("Aún no se confirma la verificación. Abre el enlace del correo y vuelve a intentarlo.");
        return;
      }
      // Fuerza un ID token nuevo: el anterior no contiene email_verified=true y el servidor lo rechazaría.
      await actual.getIdToken(true);
      setStatus("");
      registroIntentado = false;
      await verifyProfileOnServer(actual);
    } catch (err) {
      setError(mapFirebaseError(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleResend() {
    if (busy || !authInstance || !authMod || Date.now() < resendUntil) return;
    const user = authInstance.currentUser;
    if (!user) return;
    setError("");
    setBusy(true);
    try {
      await authMod.sendEmailVerification(user);
      startResendCooldown();
      setStatus("Solicitamos un nuevo correo de verificación. Revisa también la carpeta de correo no deseado.");
    } catch (err) {
      if (err && err.code === "auth/too-many-requests") startResendCooldown();
      setError(mapFirebaseError(err));
    } finally {
      setBusy(false);
    }
  }

  async function handleSignOut() {
    if (resendTimer) {
      clearInterval(resendTimer);
      resendTimer = null;
    }
    resendUntil = 0;
    registroIntentado = false;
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

      if (registerMode) {
        if (password.length < 8) {
          setError("La contraseña debe tener al menos 8 caracteres.");
          passwordInput?.focus();
          return;
        }
        if (password !== (confirmInput?.value || "")) {
          setError("Las contraseñas no coinciden.");
          confirmInput?.focus();
          return;
        }
      } else if (!resetMode && password.length < 6) {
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

        if (registerMode) {
          await authMod.setPersistence(authInstance, authMod.browserSessionPersistence);
          const creada = await authMod.createUserWithEmailAndPassword(authInstance, email, password);
          clearSensitiveInputs();
          setRegisterMode(false);
          if (creada && creada.user) {
            try {
              await authMod.sendEmailVerification(creada.user);
              startResendCooldown();
              showVerifyPanel(creada.user);
              setStatus("Cuenta creada. Solicitamos el correo de verificación; ábrelo y luego pulsa «Ya verifiqué mi correo».");
            } catch (err) {
              showVerifyPanel(creada.user);
              setError("La cuenta se creó, pero no se pudo solicitar el correo de verificación. Usa «Reenviar».");
            }
          }
          return;
        }

        const persistence = persistCheckbox?.checked
          ? authMod.browserSessionPersistence
          : authMod.inMemoryPersistence;
        await authMod.setPersistence(authInstance, persistence);

        const credential = await authMod.signInWithEmailAndPassword(authInstance, email, password);
        clearSensitiveInputs();
        if (credential && credential.user) {
          if (credential.user.emailVerified !== true) {
            showVerifyPanel(credential.user);
          } else {
            await verifyProfileOnServer(credential.user);
          }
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

  if (toggleResetBtn) toggleResetBtn.addEventListener("click", () => setResetMode(true));
  if (cancelResetBtn) cancelResetBtn.addEventListener("click", () => setResetMode(false));
  if (signoutBtn) signoutBtn.addEventListener("click", handleSignOut);
  if (signoutForbiddenBtn) signoutForbiddenBtn.addEventListener("click", handleSignOut);
  if (verifySignoutBtn) verifySignoutBtn.addEventListener("click", handleSignOut);
  if (verifyCheckBtn) verifyCheckBtn.addEventListener("click", handleVerifyCheck);
  if (verifyResendBtn) verifyResendBtn.addEventListener("click", handleResend);
  if (toggleRegisterBtn) toggleRegisterBtn.addEventListener("click", () => setRegisterMode(true));
  if (cancelResetBtn) cancelResetBtn.addEventListener("click", () => setRegisterMode(false));

  setControlsEnabled(false);

  if (firebaseConfig && form) {
    setStatus("Inicializando servicio de identidad…");
    (async () => {
      try {
        const session = await initFirebaseSession(firebaseConfig);
        authInstance = session.auth;
        authMod = session.authMod;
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
          if (user.emailVerified !== true) {
            // La bandera del cliente solo decide qué se muestra; el servidor exige email_verified en el token.
            showVerifyPanel(user);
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
