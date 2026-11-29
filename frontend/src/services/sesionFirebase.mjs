const CAMPOS_CONFIGURACION = ["apiKey", "authDomain", "projectId", "appId"];

export function crearSesionFirebase({ config, sdk }) {
  const configurada = CAMPOS_CONFIGURACION.every((campo) =>
    typeof config?.[campo] === "string" && config[campo].trim() !== ""
      && !config[campo].trim().toLowerCase().startsWith("replace-"),
  );

  if (!configurada) {
    return {
      configurada: false,
      lista: Promise.resolve(),
      suscribir: () => () => {},
      iniciarSesion: async () => { throw new Error("FIREBASE_NOT_CONFIGURED"); },
      cerrarSesion: async () => {},
    };
  }

  let auth;
  let lista;
  try {
    const app = sdk.getApps().length ? sdk.getApp() : sdk.initializeApp(config);
    auth = sdk.getAuth(app);
    lista = sdk.setPersistence(auth, sdk.browserSessionPersistence);
  } catch {
    return {
      configurada: true,
      errorConfiguracion: true,
      lista: Promise.resolve(),
      suscribir: () => () => {},
      iniciarSesion: async () => { throw new Error("FIREBASE_CONFIG_ERROR"); },
      cerrarSesion: async () => { throw new Error("FIREBASE_CONFIG_ERROR"); },
    };
  }

  return {
    configurada: true,
    errorConfiguracion: false,
    lista,
    suscribir: (alCambiar) => sdk.onAuthStateChanged(auth, alCambiar),
    iniciarSesion: async (correo, contrasena) => {
      const credencial = await lista.then(() =>
        sdk.signInWithEmailAndPassword(auth, correo.trim(), contrasena),
      );
      return credencial.user;
    },
    cerrarSesion: () => lista.then(() => sdk.signOut(auth)),
  };
}

export function mensajeDeErrorAuth(error) {
  switch (error?.code) {
    case "auth/network-request-failed":
      return "No se pudo conectar con el servicio de acceso. Inténtalo de nuevo.";
    case "auth/too-many-requests":
      return "Se limitaron temporalmente los intentos. Prueba más tarde.";
    case "auth/invalid-credential":
    case "auth/invalid-email":
    case "auth/user-disabled":
    case "auth/user-not-found":
    case "auth/wrong-password":
      return "No se pudo iniciar sesión. Verifica tus datos o solicita acceso al equipo.";
    default:
      return "No se pudo completar el acceso. Inténtalo de nuevo.";
  }
}
