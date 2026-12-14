import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Em desenvolvimento, o front (porta 5173) fala com a API local (porta 8769).
const API = "http://127.0.0.1:8769";

export default defineConfig({
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    proxy: {
      "/api": API,
      "/eventos": API,
    },
  },
});
