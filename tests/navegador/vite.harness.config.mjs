// Vite de inspección: sustituye el SDK de Firebase por el simulado (stub-firebase.mjs). NO se usa en producción.
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

// Se ejecuta copiada en frontend/ (ver ejecutar.sh); el stub vive en tests/navegador/.
const aqui = join(dirname(fileURLToPath(import.meta.url)), "../tests/navegador");
const salida = process.env.TOPWEB_AUDIT_OUT;
const leer = (f) => JSON.stringify(readFileSync(join(salida, f), "utf8").trim());
const stub = join(aqui, "stub-firebase.mjs");
export default defineConfig({
  root: join(aqui, "../../frontend"),
  plugins: [react(), {
    name: "stub-firebase", enforce: "pre",
    resolveId(id, imp) { if (id.endsWith("services/firebase.mjs") || (id === "./firebase.mjs" && imp?.includes("services"))) return stub; },
    transform(code, id) { if (id === stub) return code.replace("__TA__", leer("token_a.txt")).replace("__TC__", leer("token_c.txt")); },
  }],
  server: { host: "127.0.0.1", port: 5189, strictPort: true, fs: { allow: ["/"] }, proxy: { "/api": { target: `http://127.0.0.1:${process.env.TOPWEB_AUDIT_PORT ?? 8019}`, changeOrigin: true } } },
});
