import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "DRILLPATH_");
  const target = env.DRILLPATH_API_URL || "http://127.0.0.1:8000";
  return {
    plugins: [react()],
    server: {
      host: "0.0.0.0",
      allowedHosts: (env.DRILLPATH_ALLOWED_HOSTS || "")
        .split(",")
        .map((host) => host.trim())
        .filter(Boolean),
      proxy: { "/api": target, "/docs": target, "/openapi.json": target },
    },
  };
});
