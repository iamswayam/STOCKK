import preact from "@preact/preset-vite";
import { defineConfig, loadEnv } from "vite";

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, ".", "VITE_");
  const backendTarget = env.VITE_API_PROXY_TARGET || "http://127.0.0.1:8000";
  return {
    plugins: [preact()],
    server: {
      proxy: {
        "/api": {
          target: backendTarget,
          changeOrigin: true,
          configure: (proxy) => {
            proxy.on("proxyRes", (response) => {
              if (response.headers["content-type"]?.includes("text/event-stream")) {
                response.headers["cache-control"] = "no-cache";
                response.headers["x-accel-buffering"] = "no";
              }
            });
          },
        },
        "/health": { target: backendTarget, changeOrigin: true },
      },
    },
    build: {
      target: "es2022",
    },
  };
});
