import React, { useEffect } from "react";
import {
  ArrowRight, ArrowUpRight, BookOpen, Check, Database, FileSearch, FileText,
  Layers, MapPin, Scale,
} from "lucide-react";
import { Logo, Notice } from "../components/UI";

// Portada derivada de ATLAS (frontend/src/pages/Landing.jsx @9047da8), adaptada al
// alcance real de Consulta Territorial: 20 localidades de Celaya, tres indicadores
// ITER 2020, comparación A/B, fichas PDF y administración. Sin planes, tipos de
// proyecto, análisis ni «ganador»: no existen aquí. La vista previa es ilustrativa
// y no contiene datos.
const BENEFICIOS = [
  [FileSearch, "Fuente y periodo visibles", "Cada observación indica su unidad, fuente y año de referencia."],
  [Scale, "Los mismos criterios para A y B", "La comparación muestra diferencias observables, sin un ganador automático."],
  [Database, "Faltantes explícitos", "Un valor ausente se muestra como tal; el cero es un valor, no un faltante."],
];
const FUNCIONES = [
  [MapPin, "Catálogo y mapa", "Busca entre veinte localidades de Celaya por nombre o clave y ubícalas en el mapa.", "#/catalogo", "CELAYA · 20 LOCALIDADES"],
  [Scale, "Comparación A/B", "Contrasta dos localidades con los mismos tres indicadores y el mismo periodo.", "#/comparar", "MISMOS CRITERIOS"],
  [FileText, "Ficha en PDF", "Descarga una ficha individual o comparativa que repite la consulta y sus advertencias.", "#/catalogo", "FUENTE · PERIODO · ADVERTENCIAS"],
];
const PASOS = [
  ["Elige una localidad", "Búscala en el catálogo o toca su marcador en el mapa."],
  ["Consulta los indicadores", "POBTOT, VIVPAR_HAB y VPH_C_ELEC con unidad, fuente y estado."],
  ["Compara con B", "Selecciona otra localidad y revisa las diferencias."],
  ["Descarga la ficha", "Guarda la consulta en PDF con sus advertencias."],
];
const ROLES = [
  [Layers, "Consulta", "Revisa catálogo, mapa, comparación y fichas con una cuenta habilitada."],
  [Database, "Administración", "Alta, cambio y baja de observaciones, catálogos e importación CSV; el servidor decide el permiso."],
];
const PREGUNTAS = [
  ["¿Dónde funciona?", "Solo con las veinte localidades de Celaya (Guanajuato) publicadas por la API. No hay otros municipios."],
  ["¿Qué indicadores hay?", "Población total (POBTOT), viviendas particulares habitadas (VIVPAR_HAB) y viviendas con electricidad (VPH_C_ELEC), del ITER 2020."],
  ["¿Qué ocurre si faltan datos?", "La interfaz lo indica de forma explícita. La ausencia de un dato no significa que el valor sea cero."],
  ["¿Hay datos de ejemplo?", "No. Si la API no responde, se muestra el estado real del servicio y no cifras inventadas."],
];

export function Inicio() {
  useEffect(() => {
    const h = window.location.hash;
    if (!h.startsWith("#") || h.startsWith("#/")) return undefined;
    const destino = decodeURIComponent(h.slice(1));
    const cuadro = requestAnimationFrame(() => {
      document.getElementById(destino)?.scrollIntoView({
        behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "instant" : "smooth",
        block: "start",
      });
    });
    return () => cancelAnimationFrame(cuadro);
  }, []);

  return (
    <main id="contenido" tabIndex={-1} className="landing">
      <section className="hero topo-background" aria-labelledby="inicio-titulo">
        <div className="hero-photograph" aria-hidden="true" />
        <div className="container hero-grid">
          <div className="hero-copy">
            <span className="eyebrow"><span />INFORMACIÓN TERRITORIAL, DECISIONES CON EVIDENCIA</span>
            <h1 id="inicio-titulo">
              Consulta y compara
              <br />indicadores territoriales
              <br /><em>de Celaya.</em>
            </h1>
            <p>
              Veinte localidades, tres indicadores del ITER 2020 y la fuente de cada dato a la vista.
            </p>
            <div className="hero-actions">
              <a className="button button-primary" href="#/catalogo">
                Explorar localidades <ArrowUpRight size={19} aria-hidden="true" />
              </a>
              <a className="button button-white" href="#como-funciona">
                <BookOpen size={18} aria-hidden="true" /> Cómo funciona
              </a>
            </div>
          </div>
          <div className="hero-preview" role="img" aria-label="Vista ilustrativa de la consulta: selector de localidad, tres indicadores y una fotografía de Celaya. No contiene datos.">
            <div className="preview-window" aria-hidden="true">
              <div className="preview-top"><Logo light /></div>
              <div className="preview-body">
                <aside>
                  <small>NUEVA CONSULTA</small>
                  <strong>Selecciona una localidad</strong>
                  <div className="preview-input">Celaya <span>⌄</span></div>
                  <small>INDICADORES</small>
                  <div className="preview-type"><Database size={15} /> POBTOT <Check size={12} /></div>
                  <div className="preview-type"><Database size={15} /> VIVPAR_HAB</div>
                  <div className="preview-type"><Database size={15} /> VPH_C_ELEC</div>
                  <div className="preview-tip"><MapPin size={18} /> Unidad: localidad<br />Periodo: 2020</div>
                </aside>
                <div className="preview-map preview-photo">
                  <img src="/images/celaya-alameda.webp" alt="" width="540" height="720" />
                  <span className="preview-map-caption">VISTA ILUSTRATIVA</span>
                </div>
              </div>
              <div className="preview-bottom"><span><ArrowRight size={17} /></span></div>
            </div>
          </div>
        </div>
      </section>

      <div className="container">
        <div className="benefits-row">
          {BENEFICIOS.map(([Icon, titulo, texto]) => (
            <article className="benefit" key={titulo}>
              <span className="icon-disc"><Icon size={24} aria-hidden="true" /></span>
              <div><h3>{titulo}</h3><p>{texto}</p></div>
            </article>
          ))}
        </div>
        <Notice>Consulta de indicadores del ITER 2020. No sustituye estudios técnicos ni dictámenes, y un dato faltante no significa que no exista.</Notice>
      </div>

      <section className="section container" id="capacidades" aria-labelledby="capacidades-titulo">
        <div className="section-heading">
          <span className="eyebrow">FUNCIONALIDADES PRINCIPALES</span>
          <h2 id="capacidades-titulo">Qué puedes <em>consultar</em></h2>
          <p>Los datos que necesitas, con su procedencia y sus límites a la vista.</p>
        </div>
        <div className="feature-grid">
          {FUNCIONES.map(([Icon, titulo, texto, href, pie]) => (
            <a className="feature-card" href={href} key={titulo}>
              <div className="feature-card-head">
                <span className="icon-disc"><Icon size={27} aria-hidden="true" /></span>
                <ArrowUpRight size={20} aria-hidden="true" />
              </div>
              <h3>{titulo}</h3>
              <p>{texto}</p>
              <div className="feature-illustration feature-illustration-texto"><small>{pie}</small></div>
            </a>
          ))}
        </div>
      </section>

      <section className="steps-section topo-background" id="como-funciona" aria-labelledby="pasos-titulo">
        <div className="container section">
          <div className="section-heading">
            <span className="eyebrow">DE LA LOCALIDAD A LA FICHA</span>
            <h2 id="pasos-titulo">Así <em>funciona</em></h2>
            <p>Un recorrido claro, sin saltar las preguntas importantes.</p>
          </div>
          <div className="steps-grid">
            {PASOS.map(([titulo, texto], i) => (
              <article className="step-card" key={titulo}>
                <svg className="step-contour" viewBox="0 0 200 140" preserveAspectRatio="xMaxYMin slice" aria-hidden="true">
                  <path pathLength="1" d="M118 10 C 146 8, 176 24, 190 52" />
                  <path pathLength="1" d="M132 -2 C 168 12, 198 42, 204 78" />
                </svg>
                <span className="step-number">0{i + 1}</span>
                <h3>{titulo}</h3>
                <p>{texto}</p>
                {i < 3 && <ArrowRight className="step-arrow" size={19} aria-hidden="true" />}
              </article>
            ))}
          </div>
          <Notice>La comparación presenta diferencias observables; no elige un ganador.</Notice>
        </div>
      </section>

      <section className="section container" id="usuarios" aria-labelledby="usuarios-titulo">
        <div className="section-heading">
          <span className="eyebrow">ACCESO POR ROL</span>
          <h2 id="usuarios-titulo">Quién puede <em>hacer qué</em></h2>
          <p>Las cuentas las habilita el equipo; el servidor valida cada operación.</p>
        </div>
        <div className="audience-grid audience-grid-roles">
          {ROLES.map(([Icon, titulo, texto]) => (
            <article className="audience-card audience-card-rol" key={titulo}>
              <span className="icon-disc"><Icon size={26} aria-hidden="true" /></span>
              <div className="audience-copy"><h3>{titulo}</h3><p>{texto}</p></div>
            </article>
          ))}
        </div>
      </section>

      <section className="section container faq-section" id="preguntas" aria-labelledby="preguntas-titulo">
        <div className="section-heading">
          <span className="eyebrow">DUDAS COMUNES</span>
          <h2 id="preguntas-titulo">Preguntas <em>frecuentes</em></h2>
        </div>
        <div className="faq-grid">
          {PREGUNTAS.map(([p, r]) => (
            <details key={p}><summary>{p}</summary><p>{r}</p></details>
          ))}
        </div>
      </section>

      <section className="container closing-cta topo-background">
        <div>
          <span className="eyebrow">CONSULTA CON EVIDENCIA</span>
          <h2>Revisa los datos<br /><em>y su procedencia.</em></h2>
          <p>Conoce lo que hay publicado y lo que falta.</p>
        </div>
        <a className="button button-primary" href="#/catalogo">Explorar localidades <ArrowUpRight size={20} aria-hidden="true" /></a>
      </section>
    </main>
  );
}
