import { useCallback, useEffect, useState } from "react";
import { api } from "../services/api.mjs";
import {
  estadoDeRecurso,
  extraerFuentes,
  extraerLocalidades,
} from "../utils/estado.mjs";

const INICIAL = {
  cargando: true,
  health: null,
  ready: null,
  localidades: null,
  fuentes: null,
};

// Consulta el estado de la API y el catálogo. No fabrica datos: cada
// recurso queda en su estado real (ok, not_configured, error, ...).
export function useConsulta() {
  const [revision, setRevision] = useState(0);
  const [estado, setEstado] = useState(INICIAL);

  useEffect(() => {
    const controller = new AbortController();
    const opts = { signal: controller.signal };
    setEstado((s) => ({ ...s, cargando: true }));
    Promise.allSettled([
      api.health(opts),
      api.ready(opts),
      api.localidades(opts),
      api.fuentes(opts),
    ]).then(([health, ready, localidades, fuentes]) => {
      if (controller.signal.aborted) return;
      setEstado({
        cargando: false,
        health: estadoDeRecurso(health),
        ready: estadoDeRecurso(ready),
        localidades: estadoDeRecurso(localidades, { lista: extraerLocalidades }),
        fuentes: estadoDeRecurso(fuentes, { lista: extraerFuentes }),
      });
    });
    return () => controller.abort();
  }, [revision]);

  const reintentar = useCallback(() => setRevision((n) => n + 1), []);
  return { ...estado, reintentar };
}
