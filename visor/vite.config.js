import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
// base './' para publicar en cualquier hosting estatico (GitHub Pages, S3, nginx)
export default defineConfig({ plugins: [react()], base: './', build: { chunkSizeWarningLimit: 3000 } });
