import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { readFileSync } from 'node:fs';

// The frontend build version comes straight from package.json (the same
// number the release tags and the backend APP_VERSION carry) and is
// injected as a compile-time constant — shown in Settings → About.
const pkg = JSON.parse(
  readFileSync(new URL('./package.json', import.meta.url), 'utf-8'),
) as { version: string };

// https://vite.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  define: {
    __APP_VERSION__: JSON.stringify(pkg.version),
  },
  build: {
    rollupOptions: {
      output: {
        // ── Stable vendor chunks ────────────────
        // Vite's default chunking mixes vendor libraries into shared
        // chunks that also import from app chunks — so every app
        // release changes those import URLs, rewrites the whole chunk
        // and busts the browser cache for hundreds of KB of unchanged
        // library code (the recharts chunk alone is ~360 KB).
        //
        // These two buckets import NOTHING from app chunks, so their
        // content — and therefore their content-hashed URL — stays
        // stable across releases: with the nginx `immutable` cache
        // policy, repeat visitors re-download only the small app
        // chunks that actually changed.
        //
        // Deliberately NOT assigned: `xlsx` (~365 KB) — it must stay in
        // the lazy ExcelImportModal chunk so pages that never import
        // Excel files never download it.
        manualChunks(id: string) {
          if (!id.includes('node_modules')) return undefined;
          if (
            /[\\/]node_modules[\\/](recharts|victory-vendor|d3-[a-z-]+|internmap|redux|react-redux|@reduxjs[\\/]reduxjs-toolkit|reselect|immer|es-toolkit|decimal\.js-light|eventemitter3|tiny-invariant|use-sync-external-store|clsx)[\\/]/.test(
              id,
            )
          ) {
            return 'vendor-recharts';
          }
          if (
            /[\\/]node_modules[\\/](react|react-dom|react-router|react-router-dom|scheduler|@remix-run)[\\/]/.test(
              id,
            )
          ) {
            return 'vendor-react';
          }
          return undefined;
        },
      },
    },
  },
});
