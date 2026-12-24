import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The dashboard always runs on port 5173, because the backend's CORS
// setting (ALLOWED_ORIGINS in .env) only allows that address.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, strictPort: true },
  preview: { port: 5173, strictPort: true },
});
