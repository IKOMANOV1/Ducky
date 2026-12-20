import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// Żądania /api są przekazywane do backendu FastAPI.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': process.env.API_URL || 'http://localhost:8000',
    },
  },
})
