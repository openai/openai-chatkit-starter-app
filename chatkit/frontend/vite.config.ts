import { fileURLToPath } from "node:url";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const port = process.env.CHATKIT_PORT || "8000";

export default defineConfig({
  envDir: fileURLToPath(new URL("..", import.meta.url)),
  plugins: [react()],
  server: {
    host: "127.0.0.1",
    port: 3000,
    proxy: {
      "/chatkit": {
        target: process.env.CHATKIT_API_BASE ?? `http://127.0.0.1:${port}`,
        changeOrigin: true,
      },
    },
  },
});
