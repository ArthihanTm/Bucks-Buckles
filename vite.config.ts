import { defineConfig } from 'vite';
export default defineConfig({ base: './', build: { target: 'es2022', chunkSizeWarningLimit: 4000 }, server: { port: 5173, proxy: { '/ws': { target: 'ws://localhost:8787', ws: true } } } });
