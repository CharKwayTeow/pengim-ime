import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

export default defineConfig(({ isSsrBuild }) => ({
  plugins: [react()],
  // Relative base ensures seamless deployment on both
  // https://charkwayteow.github.io/pengim-ime/ and custom domains
  base: './',
  build: {
    outDir: 'dist',
    sourcemap: false,
    rollupOptions: isSsrBuild
      ? {}
      : {
          output: {
            manualChunks: {
              vendor: ['react', 'react-dom', 'lucide-react'],
            },
          },
        },
  },
}));
