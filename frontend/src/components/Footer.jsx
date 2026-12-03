import React from "react";

const RUTAS_FOOTER = [
  ["Inicio", "#/"],
  ["Estado", "#/estado"],
  ["Catálogo", "#/catalogo"],
  ["Mapa", "#/mapa"],
  ["Comparar", "#/comparar"],
];

export function Footer() {
  return (
    <footer className="site-footer">
      <div className="container site-footer-inner">
        <div className="footer-project">
          <strong>Consulta Territorial</strong>
          <span>Celaya · Indicadores ITER 2020</span>
        </div>
        <nav className="footer-navigation" aria-label="Navegación del pie">
          {RUTAS_FOOTER.map(([label, href]) => <a key={href} href={href}>{label}</a>)}
        </nav>
        <p className="footer-credit">
          Foto: <a href="https://commons.wikimedia.org/wiki/File:Celaya_-_Vista_a_la_Alameda.jpg" target="_blank" rel="noreferrer">ViajanteVerde</a>,
          <a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noreferrer"> CC BY 4.0</a>
          <span> · Imagen optimizada y recortada para la interfaz.</span>
        </p>
      </div>
    </footer>
  );
}
