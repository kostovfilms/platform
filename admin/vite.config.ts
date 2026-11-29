import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import { brandPlugin } from "../brand/vite-plugin";

export default defineConfig(({ command }) => ({
  // Served from the site root by default. Set ADMIN_BASE (e.g. "/admin/") when
  // the built files are hosted under a path prefix.
  base: command === "build" ? process.env.ADMIN_BASE ?? "/" : "/",
  plugins: [react(), brandPlugin()],
  server: {
    port: 5173,
    proxy: {
      "/admin/v1": "http://127.0.0.1:18110",
      "/partner/v1": "http://127.0.0.1:18110",
      "/v1": "http://127.0.0.1:18110",
    },
  },
}));
