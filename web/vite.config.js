import { defineConfig } from "vite"
import vue from "@vitejs/plugin-vue"

export default defineConfig({
  plugins: [
    vue({
      template: {
        transformAssetUrls: {
          includeAbsolute: false,
        },
      },
    }),
  ],
  build: {
    // Separate hashed JS/CSS bundle (/static/) from game media (/assets/images, /assets/audio)
    assetsDir: "static",
  },
  server: {
    port: 5173,
    proxy: {
      "/api": "http://127.0.0.1:8090",
      "/assets": "http://127.0.0.1:8090",
    },
  },
})
