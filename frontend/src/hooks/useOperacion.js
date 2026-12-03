import { useEffect, useMemo, useSyncExternalStore } from "react";
import { crearCliente } from "../services/clienteAutenticado.mjs";
import { useAuth } from "../context/AuthContext";
import { claveDeSesion } from "./gestorConsulta.mjs";
import { crearGestorOperacion } from "./gestorOperacion.mjs";

// Una operación por instancia. Devuelve el estado de la sesión vigente (nunca el de otra) y `ejecutar`.
export function useOperacion() {
  const { estado: estadoSesion, usuario, obtenerToken } = useAuth();
  const clave = claveDeSesion(estadoSesion, usuario);
  const gestor = useMemo(() => crearGestorOperacion({ crearCliente }), []);
  const snapshot = useSyncExternalStore(gestor.suscribir, gestor.obtener);
  useEffect(() => { gestor.cambiarSesion(clave); }, [gestor, clave]);
  useEffect(() => () => gestor.detener(), [gestor]);
  const vigente = snapshot.clave === clave ? snapshot : { fase: "reposo", resultado: null, error: null };
  return {
    ...vigente,
    autenticada: estadoSesion === "autenticada",
    ejecutar: (operacion) => gestor.ejecutar({ clave, obtenerToken, operacion }),
    limpiar: () => gestor.detener(),
  };
}
