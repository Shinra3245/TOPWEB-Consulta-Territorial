import React from "react";
import { ArrowRight, Database, FileText, LockKeyhole, MapPin } from "lucide-react";
import { Notice } from "../components/UI";

// Prototipo de acceso adaptado de ATLAS Access @9047da8. No solicita datos ni
// crea una sesión; el acceso real depende de Firebase y autorización FastAPI.
export function Acceso() {
  return (
    <main className="container page access-prototype" id="contenido" tabIndex={-1}>
      <div className="page-index"><span>00</span> CUADERNO TERRITORIAL <i /> PORTADA</div>
      <section className="access-intro" aria-labelledby="access-heading">
        <p className="eyebrow">Consulta Territorial <span>/</span> ITER 2020</p>
        <h1 id="access-heading"><span>Leer el territorio</span><em>desde sus datos.</em></h1>
        <p className="lead">
          Una herramienta de consulta para recorrer veinte localidades de Celaya y
          poner en contexto tres conteos de población y vivienda.
        </p>
      </section>

      <figure className="access-photo">
        <img
          src="/images/celaya-alameda.webp"
          alt="Vista de la Alameda de Celaya, con la torre de un templo y la Bola de Agua entre los árboles."
          width="1080"
          height="1440"
          fetchPriority="high"
        />
        <figcaption>Una vista de Celaya · Alameda y arquitectura del centro</figcaption>
      </figure>

      <ul className="access-benefits" aria-label="Alcance previsto">
        <li><MapPin aria-hidden="true" /><span><strong>Explora localidades</strong><small>Catálogo y mapa de puntos respaldados por coordenadas.</small></span></li>
        <li><Database aria-hidden="true" /><span><strong>Consulta indicadores</strong><small>Conteos de población y vivienda, con metadatos.</small></span></li>
        <li><FileText aria-hidden="true" /><span><strong>Conserva la referencia</strong><small>Fuentes y periodos acompañan cada observación.</small></span></li>
      </ul>

      <section className="access-card" aria-labelledby="access-status">
        <p className="eyebrow">Estado del proyecto <span>/</span> 01</p>
        <div className="status-seal"><span /> En preparación</div>
        <h2 id="access-status">Acceso de usuarios</h2>
        <p>
          La consulta autenticada y los permisos por rol forman parte de la siguiente etapa.
        </p>
        <Notice tone="warning" role="status">
          No hay sesión ni registro habilitados. Esta vista no solicita credenciales.
        </Notice>
        <a className="button button-primary access-return" href="#/catalogo">
          Revisar catálogo <ArrowRight size={18} aria-hidden="true" />
        </a>
        <a className="access-secondary" href="#/prototipos">Ver las maquetas administrativas y de ficha</a>
        <div className="access-card-foot"><LockKeyhole size={15} aria-hidden="true" /> IDENTIDAD INDEPENDIENTE · PERMISOS EN SERVIDOR</div>
      </section>
      <div className="access-footer"><span>01 — 03</span><span>POBLACIÓN · VIVIENDA · SERVICIOS BÁSICOS</span></div>
    </main>
  );
}
