import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';

const backend = 'http://127.0.0.1:8000';

export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: { '/api': backend, '/docs': backend, '/openapi.json': backend },
  },
  build: {
    rollupOptions: {
      input: ['index.html', 'admin.html'],
    },
  },
});
