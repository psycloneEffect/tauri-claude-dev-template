import { defineConfig } from 'vitest/config';

export default defineConfig({
  // Rust のエラーを Vite の画面クリアで消さない
  clearScreen: false,
  server: {
    // src-tauri/tauri.conf.json の devUrl と合わせる
    port: 1420,
    strictPort: true,
    watch: { ignored: ['**/src-tauri/**', '**/python/**'] },
  },
  build: {
    // WebView2（Chromium）と、macOS / Linux の WebKit で動く構文にする
    target: ['chrome111', 'safari16.4'],
  },
  test: {
    environment: 'jsdom',
    include: ['test/**/*.test.ts'],
  },
});
