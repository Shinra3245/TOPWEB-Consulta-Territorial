import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { sesionFirebase } from "../services/firebase.mjs";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [sesion, setSesion] = useState({
    estado: sesionFirebase.errorConfiguracion
      ? "error"
      : sesionFirebase.configurada ? "cargando" : "no_configurada",
    usuario: null,
  });

  useEffect(() => {
    if (!sesionFirebase.configurada || sesionFirebase.errorConfiguracion) return undefined;
    let vigente = true;
    let dejarDeEscuchar;

    sesionFirebase.lista
      .then(() => {
        if (!vigente) return;
        dejarDeEscuchar = sesionFirebase.suscribir((usuario) => {
          setSesion({ estado: usuario ? "autenticada" : "sin_sesion", usuario });
        });
      })
      .catch(() => {
        if (vigente) setSesion({ estado: "error", usuario: null });
      });

    return () => {
      vigente = false;
      dejarDeEscuchar?.();
    };
  }, []);

  const iniciarSesion = useCallback(
    (correo, contrasena) => sesionFirebase.iniciarSesion(correo, contrasena),
    [],
  );
  const cerrarSesion = useCallback(() => sesionFirebase.cerrarSesion(), []);
  const obtenerToken = useCallback(
    () => sesion.usuario?.getIdToken() ?? Promise.resolve(null),
    [sesion.usuario],
  );
  const valor = useMemo(
    () => ({ ...sesion, iniciarSesion, cerrarSesion, obtenerToken }),
    [sesion, iniciarSesion, cerrarSesion, obtenerToken],
  );

  return <AuthContext.Provider value={valor}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const contexto = useContext(AuthContext);
  if (!contexto) throw new Error("useAuth debe usarse dentro de AuthProvider.");
  return contexto;
}
