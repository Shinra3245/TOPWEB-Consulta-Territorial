import React, { useEffect, useRef, useState } from "react";
import { ArrowUpRight, ChevronDown, LogIn, Map, Menu, MapPin, Activity, BookOpen, X } from "lucide-react";
import { Logo } from "./UI";
import { useAuth } from "../context/AuthContext";
import { urlDeComparacion, urlDeSeleccion } from "../utils/seleccion.mjs";

export const RUTAS = [
  { id: "catalogo", etiqueta: "Catálogo", hash: "#/catalogo" },
  { id: "mapa", etiqueta: "Mapa", hash: "#/mapa" },
  { id: "comparar", etiqueta: "Comparar", hash: "#/comparar" },
  { id: "admin", etiqueta: "Administración", hash: "#/admin" },
];

// Páginas secundarias del menú «Más» (equivalente al menú de vistas de ATLAS).
const MAS = [
  ["Estado del sistema", "#/estado", Activity, "Salud real de la API y los recursos"],
  ["Cómo funciona", "#como-funciona", BookOpen, "Del catálogo a la ficha, en cuatro pasos"],
  ["Mapa de localidades", "#/mapa", Map, "Puntos respaldados por coordenadas"],
];

// Estructura derivada del encabezado de ATLAS (frontend/src/components/Header.jsx @9047da8):
// barra azul con placa blanca de marca, enlaces, menú «Más», acceso y llamada principal.
// Sin planes, guía «Geo» ni selector de municipios: no existen en este proyecto.
export function Header({ ruta, seleccionada, comparacion }) {
  const [abierto, setAbierto] = useState(false);
  const [masAbierto, setMasAbierto] = useState(false);
  const masRef = useRef(null);
  const { estado, usuario } = useAuth();
  const conSesion = estado === "autenticada" && usuario;

  useEffect(() => {
    if (!masAbierto) return undefined;
    const fuera = (e) => { if (!masRef.current?.contains(e.target)) setMasAbierto(false); };
    const tecla = (e) => {
      if (e.key === "Escape") { setMasAbierto(false); masRef.current?.querySelector("button")?.focus(); }
    };
    document.addEventListener("pointerdown", fuera);
    document.addEventListener("keydown", tecla);
    return () => { document.removeEventListener("pointerdown", fuera); document.removeEventListener("keydown", tecla); };
  }, [masAbierto]);

  const cerrar = () => { setAbierto(false); setMasAbierto(false); };
  const hrefDe = (r) =>
    r.id === "comparar" && comparacion
      ? urlDeComparacion(comparacion.a, comparacion.b)
      : seleccionada && ["catalogo", "mapa"].includes(r.id)
      ? urlDeSeleccion(r.id, seleccionada)
      : r.hash;

  return (
    <header className="site-header system-header public-header">
      <div className="header-inner">
        <Logo light />
        <span className="header-location"><MapPin size={16} aria-hidden="true" /> Celaya, Guanajuato</span>
        <button
          type="button"
          className="icon-button menu-toggle"
          aria-label={abierto ? "Cerrar menú" : "Abrir menú"}
          aria-expanded={abierto}
          aria-controls="navegacion-principal"
          onClick={() => { setAbierto(!abierto); setMasAbierto(false); }}
        >
          {abierto ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}
        </button>
        <nav id="navegacion-principal" aria-label="Principal" className={`navigation public-navigation${abierto ? " navigation-open" : ""}`}>
          <div className="public-primary-links">
            <a href="#/" onClick={cerrar} aria-current={ruta === "inicio" ? "page" : undefined}>Inicio</a>
            {RUTAS.map((r) => (
              <a key={r.id} href={hrefDe(r)} onClick={cerrar} aria-current={ruta === r.id ? "page" : undefined}>
                {r.etiqueta}
              </a>
            ))}
          </div>
          <div className={`public-pages${masAbierto ? " is-open" : ""}${ruta === "estado" ? " has-current" : ""}`} ref={masRef}>
            <button
              type="button"
              className="public-pages-trigger"
              aria-label="Abrir más vistas"
              aria-controls="vistas-adicionales"
              aria-expanded={masAbierto}
              onClick={() => setMasAbierto((v) => !v)}
            >
              <Menu size={19} aria-hidden="true" />
              <span>Más</span>
              <ChevronDown size={15} aria-hidden="true" />
            </button>
            <div className="public-pages-panel" id="vistas-adicionales" aria-label="Más vistas">
              <span className="public-pages-heading">VISTAS ADICIONALES</span>
              {MAS.map(([etiqueta, href, Icon, detalle]) => (
                <a key={etiqueta} href={href} onClick={cerrar} aria-current={ruta === "estado" && href === "#/estado" ? "page" : undefined}>
                  <span className="public-pages-icon"><Icon size={18} aria-hidden="true" /></span>
                  <span className="public-pages-copy"><strong>{etiqueta}</strong><small>{detalle}</small></span>
                  <ArrowUpRight size={16} aria-hidden="true" />
                </a>
              ))}
            </div>
          </div>
          <a className="button button-outline header-signin" href="#/acceso" onClick={cerrar}>
            <LogIn size={17} aria-hidden="true" />
            {conSesion ? "Mi sesión" : "Iniciar sesión"}
          </a>
          <a className="button button-primary header-cta" href="#/catalogo" onClick={cerrar}>
            Explorar localidades <ArrowUpRight size={17} aria-hidden="true" />
          </a>
        </nav>
      </div>
    </header>
  );
}
