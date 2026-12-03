import React from "react";
import { createRoot } from "react-dom/client";
import "@fontsource/manrope/latin-400.css";
import "@fontsource/manrope/latin-500.css";
import "@fontsource/manrope/latin-600.css";
import "@fontsource/manrope/latin-700.css";
import "@fontsource/manrope/latin-800.css";
import App from "./App";
import { AuthProvider } from "./context/AuthContext";
import "./styles/base.css";
import "./styles/atlas.css";
import "./styles/app.css";
import "./styles/marca.css";

// ErrorBoundary: estructura tomada de ATLAS frontend/src/main.jsx @9047da8.
class ErrorBoundary extends React.Component {
  state = { failed: false };
  static getDerivedStateFromError() {
    return { failed: true };
  }
  render() {
    if (this.state.failed)
      return (
        <main className="container page" role="alert">
          <h1>No pudimos mostrar esta vista</h1>
          <p>Ocurrió un error de interfaz.</p>
          <button className="button button-primary" onClick={() => { window.location.hash = "/"; window.location.reload(); }}>
            Volver al inicio
          </button>
        </main>
      );
    return this.props.children;
  }
}

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <ErrorBoundary>
      <AuthProvider>
        <App />
      </AuthProvider>
    </ErrorBoundary>
  </React.StrictMode>,
);
