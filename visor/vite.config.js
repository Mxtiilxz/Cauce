import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
// base './' para publicar en cualquier hosting estatico (GitHub Pages, S3, nginx)
// envDir '..': lee CeroTaco/.env (VITE_CARTO_KEY); Vite sólo expone al navegador las variables VITE_*
export default defineConfig({ plugins: [react()], base: './', envDir: '..', build: { chunkSizeWarningLimit: 3000 } });
