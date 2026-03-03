import { defineConfig, loadEnv } from 'vite';
import react from '@vitejs/plugin-react';
import { resolve } from 'path';

const localApiProxyConfig = {
  // Device ingestion endpoints → health-service (must come before /api catch-all)
  '/api/device': {
    target: 'http://localhost:8002',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/api/, ''),
    timeout: 300000, // 5 min for sync operations
  },
  // User registration & profile endpoints → user-service (must come before /api catch-all)
  '/api/users': {
    target: 'http://localhost:8001',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/api/, ''),
  },
  // Coaching endpoints → coaching-service (must come before /api catch-all)
  '/api/coaching': {
    target: 'http://localhost:8003',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/api/, ''),
    timeout: 120000,
  },
  // Chat endpoints → chat-service (must come before /api catch-all)
  '/api/chat': {
    target: 'http://localhost:8004',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/api/, ''),
    timeout: 120000, // LLM responses can take time
  },
  // Voice endpoints → voice-service (must come before /api catch-all)
  '/api/voice': {
    target: 'http://localhost:8005',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/api/, ''),
    timeout: 60000,
  },
  '/api': {
    target: 'http://localhost:8007',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/api/, ''),
  },
};

const svcProxyConfig = {
  '/svc/user-service': {
    target: 'http://localhost:8001',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/svc\/user-service/, ''),
  },
  '/svc/health-service': {
    target: 'http://localhost:8002',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/svc\/health-service/, ''),
  },
  '/svc/coaching-service': {
    target: 'http://localhost:8003',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/svc\/coaching-service/, ''),
  },
  '/svc/chat-service': {
    target: 'http://localhost:8004',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/svc\/chat-service/, ''),
  },
  '/svc/voice-service': {
    target: 'http://localhost:8005',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/svc\/voice-service/, ''),
  },
  '/svc/ml-prediction': {
    target: 'http://localhost:8006',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/svc\/ml-prediction/, ''),
  },
  '/svc/admin-service': {
    target: 'http://localhost:8007',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/svc\/admin-service/, ''),
  },
  '/svc/knowledge-service': {
    target: 'http://localhost:8008',
    changeOrigin: true,
    rewrite: (path: string) => path.replace(/^\/svc\/knowledge-service/, ''),
  },
};

// https://vitejs.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '');
  const proxyMode = (env.LOCAL_PROXY_MODE || 'local').toLowerCase();
  const cloudApiGatewayUrl =
    env.CLOUD_API_GATEWAY_URL || 'https://api-gateway-yjrdr7yzwa-uc.a.run.app';

  const apiProxyConfig = proxyMode === 'cloud'
    ? {
        '/api': {
          target: cloudApiGatewayUrl,
          changeOrigin: true,
          secure: true,
        },
      }
    : localApiProxyConfig;

  const proxyConfig = {
    ...apiProxyConfig,
    ...svcProxyConfig,
  };

  return {
    plugins: [react()],
    resolve: {
      alias: {
        '@': resolve(__dirname, './src'),
        '@components': resolve(__dirname, './src/components'),
        '@pages': resolve(__dirname, './src/pages'),
        '@hooks': resolve(__dirname, './src/hooks'),
        '@services': resolve(__dirname, './src/services'),
        '@utils': resolve(__dirname, './src/utils'),
        '@types': resolve(__dirname, './src/types'),
      },
    },
    server: {
      port: 3001,
      strictPort: false,
      host: true,
      proxy: proxyConfig,
    },
    preview: {
      port: 3001,
      strictPort: false,
      host: true,
      proxy: proxyConfig,
    },
    build: {
      outDir: 'dist',
      sourcemap: true,
      rollupOptions: {
        output: {
          manualChunks: {
            vendor: ['react', 'react-dom', 'react-router-dom'],
            query: ['@tanstack/react-query'],
            firebase: ['firebase/app', 'firebase/auth'],
            charts: ['recharts'],
          },
        },
      },
    },
  };
});
