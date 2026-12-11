import { fileURLToPath, URL } from 'node:url'
import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  // mocks import fixtures and sample files from the repo root
  server: {
    port: 5173, strictPort: true, fs: { allow: [fileURLToPath(new URL('..', import.meta.url))] },
    // links in emails point at the web app followed by /api (as behind nginx in Docker)
    proxy: { '/api': process.env.VITE_API_URL || 'http://localhost:8000' },
  },
})
