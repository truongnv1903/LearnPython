import react from '@vitejs/plugin-react';
import {defineConfig, loadEnv} from 'vite';

function normalizeBasePath(value?: string): string {
  const raw = value?.trim() || '/';
  if (!raw.startsWith('/') || raw.startsWith('//') || raw.includes('?') || raw.includes('#')) {
    throw new Error('VITE_APP_BASE_PATH must be an absolute URL path such as /repository-name/.');
  }
  const segments = raw.split('/').filter(Boolean);
  return segments.length ? `/${segments.join('/')}/` : '/';
}

export default defineConfig(({mode}) => {
  const env = loadEnv(mode, '.', 'VITE_');
  return {
    base: normalizeBasePath(env.VITE_APP_BASE_PATH),
    plugins: [react()],
  };
});
