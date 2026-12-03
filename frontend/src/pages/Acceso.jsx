import React, { useState } from "react";
import { ArrowRight, Database, FileText, LockKeyhole, LogOut, MapPin } from "lucide-react";
import { Button, Logo, Notice } from "../components/UI";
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

  const textoEstado = estado === "autenticada" ? "Sesión activa" : estado === "sin_sesion" ? "Inicia sesión" : "Acceso controlado";
  return (
    <main className="access-page" id="contenido" tabIndex={-1}>
      <div className="access-backdrop" aria-hidden="true" />
      <div className="access-grid">
        <section className="access-intro" aria-labelledby="access-heading">
          <p className="access-chip"><MapPin size={15} aria-hidden="true" /> Celaya · ITER 2020</p>
          <h1 id="access-heading">Accede a tu<br />consulta territorial</h1>
          <p className="lead">
            Recorre veinte localidades de Celaya y pon en contexto tres conteos de población y vivienda,
            siempre con su fuente.
          </p>
          <ul className="access-benefits" aria-label="Alcance previsto">
            <li><span className="icon-disc"><MapPin aria-hidden="true" /></span><span><strong>Explora localidades</strong><small>Catálogo y mapa de puntos respaldados por coordenadas.</small></span></li>
            <li><span className="icon-disc"><Database aria-hidden="true" /></span><span><strong>Consulta indicadores</strong><small>Conteos de población y vivienda, con metadatos.</small></span></li>
            <li><span className="icon-disc"><FileText aria-hidden="true" /></span><span><strong>Conserva la referencia</strong><small>Fuentes y periodos acompañan cada observación.</small></span></li>
          </ul>
        </section>

        <section className="access-card" aria-labelledby="access-status">
          <div className="access-card-logo"><Logo /></div>
          <div className="status-seal"><span /> {textoEstado}</div>
          <h2 id="access-status">Iniciar sesión</h2>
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
          <a className="button button-outline access-return" href="#/catalogo">
            Revisar catálogo <ArrowRight size={18} aria-hidden="true" />
          </a>
          <a className="access-secondary" href="#/admin">Ir a administración (el servidor decide el acceso)</a>
          <div className="access-card-foot"><LockKeyhole size={15} aria-hidden="true" /> Identidad Firebase · roles en servidor</div>
        </section>
      </div>
    </main>
  );
}
