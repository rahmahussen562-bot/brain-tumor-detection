import { defineConfig } from 'vite';

export default defineConfig({
  base: '/',
  build: {
    outDir: 'dist',
    assetsDir: 'assets',
    // The showcase is a single document; keep the CSS in one request.
    cssCodeSplit: false,
    // Large real assets (MRI corpus grid, paper figures) stay as files, never inlined.
    assetsInlineLimit: 2048,
    target: 'es2019',
    reportCompressedSize: true,
  },
  server: { port: 5173, host: true },
});
