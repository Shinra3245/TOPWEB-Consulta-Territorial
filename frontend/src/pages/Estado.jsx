import React from "react";
import { RefreshCw } from "lucide-react";
import { Button, ErrorNotice, Notice } from "../components/UI";
import { EstadoRecurso } from "../components/EstadoRecurso";
import { GeoPulse } from "../components/GeoPulse";
import { describirReady } from "../utils/estado.mjs";

const FILAS = [
  ["health", "API (/health)", "Responde si el servicio está levantado."],
  ["ready", "Preparación (/ready)", "Base de datos migrada; de la identidad solo se comprueba configuración."],
  ["localidades", "Catálogo de localidades", "Localidades de Celaya publicadas por la API."],
  ["fuentes", "Fuentes", "Fuentes de los indicadores publicadas por la API."],
];

export function Estado({ consulta }) {
  const { cargando, reintentar } = consulta;
  const health = consulta.health;
  const sinApi = health && health.estado === "error";
  return (
    <main className="container page" id="contenido" tabIndex={-1}>
      <div className="page-index"><span>01</span> ESTADO DEL SISTEMA <i /> API Y RECURSOS</div>
      <p className="eyebrow"><span />Base de proyecto</p>
      <h1>Consulta Territorial · Celaya</h1>
      <p className="lead">
        Consulta de indicadores por localidad de Celaya (20 localidades; POBTOT, VIVPAR_HAB y VPH_C_ELEC).
        Esta es la base del proyecto: aquí solo se muestra el estado real de la API. No hay datos de ejemplo.
      </p>
      {cargando && !health && <GeoPulse title="Consultando estado de la API…" delay={300} />}
      {sinApi && (
        <ErrorNotice
          titulo="No se pudo conectar con la API"
          error={`${health.mensaje} Verifica que el backend esté en ejecución (por defecto 127.0.0.1:8018).`}
          reintentar={reintentar}
        />
      )}
      {health && (
        <section aria-labelledby="estado-titulo" aria-busy={cargando}>
          <h2 id="estado-titulo">Estado del sistema</h2>
          <ul className="status-list">
            {FILAS.map(([clave, titulo, ayuda]) => (
              <li key={clave}>
                <div>
                  <strong>{titulo}</strong><small>{ayuda}</small>
                  {clave === "ready" && consulta.ready?.estado === "ok" && (
                    <small>{describirReady(consulta.ready.data) ?? "Respuesta 200 con contenido no reconocido; no se afirma que las dependencias estén verificadas."}</small>
                  )}
                </div>
                <EstadoRecurso estado={consulta[clave]?.estado} />
              </li>
            ))}
          </ul>
          <Button variant="outline" icon={RefreshCw} onClick={reintentar} loading={cargando}>Actualizar estado</Button>
        </section>
      )}
      <Notice tone="warning">
        Funciones pendientes de implementar: administración, importación CSV y fichas PDF. El acceso con Firebase solo funciona si el entorno define el proyecto, y aún no se ha probado con un proyecto real.
        Esta pantalla no afirma que estén disponibles.
      </Notice>
    </main>
  );
}
