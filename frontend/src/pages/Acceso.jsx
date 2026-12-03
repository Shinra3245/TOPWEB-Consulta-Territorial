import React, { useState } from "react";
import { ArrowRight, Database, FileText, LockKeyhole, LogOut, MapPin } from "lucide-react";
import { Button, Notice } from "../components/UI";
import { useAuth } from "../context/AuthContext";
import { mensajeDeErrorAuth } from "../services/sesionFirebase.mjs";

// Acceso con Firebase independiente. El servidor conserva la decisión de rol.
export function Acceso() {
  const { estado, usuario, iniciarSesion, cerrarSesion } = useAuth();
  const [correo, setCorreo] = useState("");
  const [contrasena, setContrasena] = useState("");
  const [pendiente, setPendiente] = useState(false);
  const [error, setError] = useState("");

  async function enviar(evento) {
    evento.preventDefault();
    setError("");
    setPendiente(true);
    try {
      await iniciarSesion(correo, contrasena);
      setContrasena("");
    } catch (fallo) {
      setError(mensajeDeErrorAuth(fallo));
    } finally {
      setPendiente(false);
    }
  }

  async function salir() {
    setError("");
    setPendiente(true);
    try {
      await cerrarSesion();
    } catch (fallo) {
      setError(mensajeDeErrorAuth(fallo));
    } finally {
      setPendiente(false);
    }
  }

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
        <div className="status-seal"><span /> {estado === "autenticada" ? "Sesión activa" : estado === "sin_sesion" ? "Inicia sesión" : "Acceso controlado"}</div>
        <h2 id="access-status">Acceso de usuarios</h2>
        <p>Las cuentas se habilitan por el equipo. No hay registro público.</p>
        {estado === "no_configurada" && (
          <Notice tone="warning" role="status">
            Firebase no está configurado para este entorno. No se envían credenciales.
          </Notice>
        )}
        {estado === "cargando" && <Notice role="status">Preparando el servicio de acceso…</Notice>}
        {estado === "error" && (
          <Notice tone="warning" role="alert">
            No se pudo preparar la sesión. Revisa la configuración Firebase de este entorno.
          </Notice>
        )}
        {estado === "autenticada" && (
          <div className="auth-session">
            <p>Sesión iniciada como <strong>{usuario.email}</strong>.</p>
            <Notice role="status">Los permisos para cada operación los valida el servidor.</Notice>
            {error && <Notice tone="warning" role="alert">{error}</Notice>}
            <Button icon={LogOut} variant="outline" loading={pendiente} onClick={salir}>
              Cerrar sesión
            </Button>
          </div>
        )}
        {estado === "sin_sesion" && (
          <form className="auth-form" onSubmit={enviar}>
            <label htmlFor="access-email">Correo electrónico</label>
            <input
              id="access-email"
              name="email"
              type="email"
              autoComplete="username"
              value={correo}
              onChange={(evento) => setCorreo(evento.target.value)}
              required
              disabled={pendiente}
            />
            <label htmlFor="access-password">Contraseña</label>
            <input
              id="access-password"
              name="password"
              type="password"
              autoComplete="current-password"
              value={contrasena}
              onChange={(evento) => setContrasena(evento.target.value)}
              required
              disabled={pendiente}
            />
            {error && <Notice tone="warning" role="alert">{error}</Notice>}
            <Button type="submit" loading={pendiente}>
              Iniciar sesión <ArrowRight size={18} aria-hidden="true" />
            </Button>
          </form>
        )}
        <a className="button button-primary access-return" href="#/catalogo">
          Revisar catálogo <ArrowRight size={18} aria-hidden="true" />
        </a>
        <a className="access-secondary" href="#/admin">Ir a administración (el servidor decide el acceso)</a>
        <div className="access-card-foot"><LockKeyhole size={15} aria-hidden="true" /> IDENTIDAD FIREBASE · ROLES EN SERVIDOR</div>
      </section>
      <div className="access-footer"><span>01 — 03</span><span>POBLACIÓN · VIVIENDA · SERVICIOS BÁSICOS</span></div>
    </main>
  );
}
