import { defineConfig } from 'vitest/config';
export default defineConfig({ base: './', build: { target: 'es2022', chunkSizeWarningLimit: 4000 }, server: { port: 5173, proxy: { '/ws': { target: 'ws://localhost:8787', ws: true } } }, test: { testTimeout: 30000 } }); // ganze Fluchten in echter Physik brauchen unter Last mehr als fünf Sekunden
