import React, { useEffect, useRef, useState } from "react";
import { Header } from "./components/Header";
import { Footer } from "./components/Footer";
import { useConsulta } from "./hooks/useConsulta";
import { Estado } from "./pages/Estado";
import { Inicio } from "./pages/Inicio";
import { Catalogo } from "./pages/Catalogo";
import { Mapa } from "./pages/Mapa";
import { Acceso } from "./pages/Acceso";
import {
  resolverComparacion,
  resolverSeleccion,
  urlDeComparacion,
  urlDeSeleccion,
} from "./utils/seleccion.mjs";
import { Comparacion } from "./pages/Comparacion";
import { Administracion } from "./pages/Administracion";

const RUTAS_VALIDAS = ["catalogo", "mapa", "comparar", "admin", "acceso", "estado"];

function navegacionActual() {
  const [path, search = ""] = window.location.hash.replace(/^#\/?/, "").split("?");
  return {
    ruta: RUTAS_VALIDAS.includes(path) ? path : "inicio",
    search: `?${search}`,
  };
}

export default function App() {
  const [navegacion, setNavegacion] = useState(navegacionActual);
  const rutaEnfocada = useRef(navegacion.ruta);
  const consulta = useConsulta();
  const localidades = consulta.localidades?.items ?? [];
  const seleccionada = resolverSeleccion(navegacion.search, localidades);
  const comparacion = resolverComparacion(navegacion.search, localidades);
  const mostrarPie = !["comparar", "admin"].includes(navegacion.ruta);

  useEffect(() => {
    const alCambiar = () => setNavegacion(navegacionActual());
    window.addEventListener("hashchange", alCambiar);
    return () => window.removeEventListener("hashchange", alCambiar);
  }, []);

  useEffect(() => {
    if (rutaEnfocada.current === navegacion.ruta) return;
    rutaEnfocada.current = navegacion.ruta;
    document.getElementById("contenido")?.focus({ preventScroll: true });
  }, [navegacion.ruta]);

  function seleccionar(localidad) {
    const ruta = ["catalogo", "mapa"].includes(navegacion.ruta)
      ? navegacion.ruta
      : "catalogo";
    window.location.hash = urlDeSeleccion(ruta, localidad);
  }

  function seleccionarComparacion(lado, clave) {
    const actual = resolverComparacion(navegacion.search, localidades);
    const localidad = localidades.find((item) => item.clave_oficial === clave) ?? null;
    const a = lado === "a" ? localidad : actual.a;
    const b = lado === "b" ? localidad : actual.b;
    window.location.hash = urlDeComparacion(a, b);
  }

  return (
    <div className={`app-shell${mostrarPie ? "" : " app-shell--sin-pie"}`}>
      <a className="skip-link" href="#contenido">Saltar al contenido</a>
      <Header ruta={navegacion.ruta} seleccionada={seleccionada} comparacion={comparacion} />
      {navegacion.ruta === "inicio" && <Inicio />}
      {navegacion.ruta === "estado" && <Estado consulta={consulta} />}
      {navegacion.ruta === "catalogo" && (
        <Catalogo
          consulta={consulta}
          seleccionada={seleccionada}
          onSelect={seleccionar}
        />
      )}
      {navegacion.ruta === "mapa" && (
        <Mapa
          consulta={consulta}
          seleccionada={seleccionada}
          onSelect={seleccionar}
        />
      )}
      {navegacion.ruta === "comparar" && (
        <Comparacion
          consulta={consulta}
          search={navegacion.search}
          onSelect={seleccionarComparacion}
        />
      )}
      {navegacion.ruta === "admin" && <Administracion consulta={consulta} />}
      {navegacion.ruta === "acceso" && <Acceso />}
      {mostrarPie && <Footer />}
    </div>
  );
}
