import { useEffect, useState } from "react";
import { useOperacion } from "./useOperacion";
import { ENTIDADES, validarLista } from "../utils/adminCatalogos.mjs";

// Lista de un catálogo leída del servidor con la sesión vigente. Se vuelve a pedir tras cada cambio; mientras
// tanto se conserva la última lista de ESTA sesión (el árbol se vuelve a montar al cambiar de sesión, así que
// nunca se ve la lista de otro usuario). Sin sesión no se pide nada.
export function useCatalogo(tipo) {
  const op = useOperacion();
  const [items, setItems] = useState(null);
  const recargar = () =>
    op.ejecutar((cliente, signal) => cliente(ENTIDADES[tipo].lectura, { signal }).then((c) => validarLista(tipo, c)));
  useEffect(() => { if (op.autenticada) recargar(); }, [op.autenticada]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { if (op.fase === "ok") setItems(op.resultado); }, [op.fase, op.resultado]);
  return { items, cargando: op.fase === "enviando", error: op.fase === "error" ? op.error : null, recargar };
}
