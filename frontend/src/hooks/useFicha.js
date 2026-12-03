import { useCallback, useEffect, useMemo, useSyncExternalStore } from "react";
import { crearCliente } from "../services/clienteAutenticado.mjs";
import { useAuth } from "../context/AuthContext";
import { claveDeSesion } from "./gestorConsulta.mjs";
import { crearGestorFicha, fichaVisible } from "./gestorFicha.mjs";

// `objetivo` = { ruta, validar } o null. Sin sesión autenticada no se hace ninguna solicitud.
export function useFicha(objetivo) {
  const { estado: estadoSesion, usuario, obtenerToken } = useAuth();
  const gestor = useMemo(() => crearGestorFicha({ crearCliente }), []);
  const clave = claveDeSesion(estadoSesion, usuario);
  const snapshot = useSyncExternalStore(gestor.suscribir, gestor.obtener);
  const ruta = objetivo?.ruta ?? null;
  const validar = objetivo?.validar;

  useEffect(() => {
    gestor.configurar(
      { clave, autenticada: estadoSesion === "autenticada", obtenerToken },
      ruta ? { ruta, validar } : null,
    );
  }, [gestor, clave, estadoSesion, obtenerToken, ruta, validar]);
  useEffect(() => () => gestor.detener(), [gestor]);

  const reintentar = useCallback(() => gestor.reintentar(), [gestor]);
  return { ...fichaVisible(snapshot, clave, ruta), autenticada: estadoSesion === "autenticada", reintentar };
}
