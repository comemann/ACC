// Vite 설정 — 개발 시 API 프록시 (docker 없이 로컬 개발용)
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      '/api': 'http://localhost:8000',
      '/download': 'http://localhost:8000',
    },
  },
})
