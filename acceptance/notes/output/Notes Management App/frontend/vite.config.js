import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The Django API runs on port 8000 during local development. Proxying keeps
// the browser on one origin, so the generated backend needs no CORS package.
// VITE_API_PROXY_TARGET lets tooling proxy to a backend on another port.
const apiTarget = process.env.VITE_API_PROXY_TARGET ?? "http://127.0.0.1:8000";
const proxy = {
  "/api": {
    target: apiTarget,
    changeOrigin: true,
  },
};

export default defineConfig({
  plugins: [react()],
  server: { proxy },
  preview: { proxy },
});
