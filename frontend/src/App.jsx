import React, { useEffect, useState } from "react";
import { Header } from "./components/Header";
import { useConsulta } from "./hooks/useConsulta";
import { Estado } from "./pages/Estado";
import { Catalogo } from "./pages/Catalogo";
import { Mapa } from "./pages/Mapa";
import { Acceso } from "./pages/Acceso";

const RUTAS_VALIDAS = ["catalogo", "mapa", "acceso"];

function rutaActual() {
  const id = window.location.hash.replace(/^#\/?/, "").split("/")[0];
  return RUTAS_VALIDAS.includes(id) ? id : "inicio";
}

export default function App() {
  const [ruta, setRuta] = useState(rutaActual);
  const [seleccionada, setSeleccionada] = useState(null);
  const consulta = useConsulta();

  useEffect(() => {
    const alCambiar = () => setRuta(rutaActual());
    window.addEventListener("hashchange", alCambiar);
    return () => window.removeEventListener("hashchange", alCambiar);
  }, []);

  return (
    <>
      <a className="skip-link" href="#contenido">Saltar al contenido</a>
      <Header ruta={ruta} />
      {ruta === "inicio" && <Estado consulta={consulta} />}
      {ruta === "catalogo" && <Catalogo consulta={consulta} seleccionada={seleccionada} onSelect={setSeleccionada} />}
      {ruta === "mapa" && <Mapa consulta={consulta} seleccionada={seleccionada} onSelect={setSeleccionada} />}
      {ruta === "acceso" && <Acceso />}
    </>
  );
}
