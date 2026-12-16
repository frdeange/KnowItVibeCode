import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import { resolve } from "node:path";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, resolve(import.meta.dirname, "../.."), "");
  const config = {
    tenantId: process.env.AZURE_TENANT_ID ?? env.AZURE_TENANT_ID,
    clientId: process.env.ENTRA_PORTAL_CLIENT_ID ?? env.ENTRA_PORTAL_CLIENT_ID,
    apiClientId: process.env.ENTRA_API_CLIENT_ID ?? env.ENTRA_API_CLIENT_ID,
  };
  if (Object.values(config).some((value) => !value)) {
    throw new Error("Missing Entra configuration in the environment or repository root .env.");
  }
  return {
    plugins: [react()],
    define: {
      __ENTRA_CONFIG__: JSON.stringify(config),
      __SYNTHETIC_INTAKE_ENABLED__: JSON.stringify(
        (process.env.VIBEFORGE_SYNTHETIC_INTAKE_UI ?? env.VIBEFORGE_SYNTHETIC_INTAKE_UI) === "true",
      ),
    },
    server: { proxy: { "/api": "http://127.0.0.1:8000" } },
  };
});
