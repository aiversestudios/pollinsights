import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Relative base so the build works at a root GitHub Pages site (pollinsights.github.io)
// or under any sub-path. Routing uses HashRouter, so no server rewrites are needed.
export default defineConfig({
  base: './',
  plugins: [react()],
})
