import { build } from 'esbuild';
import { cpSync, copyFileSync, mkdirSync, writeFileSync } from 'node:fs';

mkdirSync('dist', { recursive: true });
cpSync('public', 'dist', { recursive: true });
for (const [from, to] of [
  ['app/index.html', 'index.html'],
  ['app/styles.css', 'styles.css'],
  ['node_modules/@fontsource-variable/inter/files/inter-latin-wght-normal.woff2', 'inter.woff2'],
  ['node_modules/@fontsource-variable/inter/LICENSE', 'Inter-LICENSE.txt'],
  ['node_modules/lucide/LICENSE', 'Lucide-LICENSE.txt'],
])
  copyFileSync(from, 'dist/' + to);
writeFileSync('dist/.nojekyll', '');
await build({
  entryPoints: ['app/main.js'],
  bundle: true,
  minify: true,
  legalComments: 'inline',
  format: 'iife',
  target: 'es2020',
  outfile: 'dist/app.js',
});
