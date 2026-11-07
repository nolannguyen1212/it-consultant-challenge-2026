import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  server: {
    host: process.env['WEB_HOST'] ?? '127.0.0.1',
    allowedHosts: process.env['WEB_ALLOWED_HOSTS']?.split(',') ?? [],
    port: 5173,
    proxy: {
      '/api': process.env['API_TARGET'] ?? 'http://127.0.0.1:8000',
      '/simulator': process.env['SIMULATOR_TARGET'] ?? 'http://127.0.0.1:8100',
    },
  },
})
