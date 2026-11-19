import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Puerto y destino del proxy configurables; por defecto el contrato fijo
// del proyecto (Vite 127.0.0.1:5188, API FastAPI 127.0.0.1:8018).
const port = Number(process.env.VITE_DEV_PORT || 5188);
const apiTarget = process.env.VITE_API_TARGET || "http://127.0.0.1:8018";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port,
    strictPort: true,
    proxy: { "/api": { target: apiTarget, changeOrigin: true } },
  },
});
