import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Em desenvolvimento (npm run dev) as chamadas vão para o servidor Python na 8768.
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/eventos": "http://127.0.0.1:8768",
      "/estado": "http://127.0.0.1:8768",
      "/arquivo": "http://127.0.0.1:8768",
    },
  },
});
