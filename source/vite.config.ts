import { defineConfig, type Plugin } from 'vite';

/** Russian typography: short prepositions and conjunctions never hang at the end of a line. */
const typography = (): Plugin => ({
  name: 'typography',
  transformIndexHtml: {
    order: 'pre',
    handler: (html) => html.replace(/>([^<>]*[а-яё][^<>]*)</gi, (_m, text: string) =>
      `>${text.replace(/(^|[\s(«])([а-яё]{1,2}|для|без|под|над|при|что|как|где|его|все|или)\s+(?=\S)/giu, '$1$2\u00a0')}<`),
  },
});

// relative base: the same build works on a domain root and on GitHub Pages /repo/
export default defineConfig({
  base: './',
  plugins: [typography()],
  build: {
    target: 'es2022',
    assetsInlineLimit: 2048,
    cssCodeSplit: false,
    // stable names: the site is published as plain files, a new version replaces the old one in place
    rollupOptions: { output: { entryFileNames: 'assets/[name].js', chunkFileNames: 'assets/[name].js', assetFileNames: 'assets/[name][extname]' } },
  },
});
