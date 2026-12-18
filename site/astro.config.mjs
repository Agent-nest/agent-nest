import { defineConfig } from 'astro/config';

// Served from GitHub Pages at https://agent-nest.github.io/agent-nest/
export default defineConfig({
  site: process.env.SITE_URL ?? 'https://agent-nest.github.io',
  base: process.env.SITE_BASE ?? '/agent-nest',
  trailingSlash: 'always',
});
