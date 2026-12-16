import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";

export default defineConfig(({ mode }) => ({
  server: {
    proxy: mode === "demo" ? undefined : { "/api": "http://127.0.0.1:8001" },
  },
  build: {
    rolldownOptions: {
      input: [
        fileURLToPath(new URL("./index.html", import.meta.url)),
        ...(mode === "demo" || mode === "local-chat" ? [] : [fileURLToPath(new URL("./redirect.html", import.meta.url))]),
      ],
    },
  },
}));
