import { useCallback, useEffect, useMemo, useSyncExternalStore } from "react";
import { api } from "../services/api.mjs";
import { crearCliente } from "../services/clienteAutenticado.mjs";
import { useAuth } from "../context/AuthContext";
import { claveDeSesion, crearGestorConsulta, datosVisibles } from "./gestorConsulta.mjs";

// Consulta el estado de la API y el catálogo. No fabrica datos y nunca muestra datos protegidos de una
// sesión anterior: ver gestorConsulta.mjs.
export function useConsulta() {
  const { estado: estadoSesion, usuario, obtenerToken } = useAuth();
  const gestor = useMemo(() => crearGestorConsulta({ api, crearCliente }), []);
  const clave = claveDeSesion(estadoSesion, usuario);
  const snapshot = useSyncExternalStore(gestor.suscribir, gestor.obtener);

  useEffect(() => {
    gestor.cambiarSesion({ clave, autenticada: estadoSesion === "autenticada", obtenerToken });
  }, [gestor, clave, estadoSesion, obtenerToken]);
  useEffect(() => () => gestor.detener(), [gestor]);

  const reintentar = useCallback(() => gestor.reintentar(), [gestor]);
  return { ...datosVisibles(snapshot, clave), reintentar };
}
