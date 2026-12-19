import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import { resolve, extname } from 'node:path';

const port = Number(process.env.PORT || 4173);
const host = process.env.HOST || '127.0.0.1';
const types = {
  '.webp': 'image/webp',
  '.html': 'text/html',
  '.css': 'text/css',
  '.js': 'text/javascript',
  '.svg': 'image/svg+xml',
  '.woff2': 'font/woff2',
  '.json': 'application/json',
  '.txt': 'text/plain',
};
createServer(async (req, res) => {
  const path = new URL(req.url, 'http://localhost').pathname;
  if (path === '/' || path === '/bounce-tracker') {
    return res.writeHead(302, { Location: '/bounce-tracker/' }).end();
  }
  const name = path.slice('/bounce-tracker/'.length) || 'index.html';
  const file = resolve('dist', name);
  if (
    path.startsWith('/bounce-tracker/') &&
    file.startsWith(resolve('dist') + '/') &&
    types[extname(file)]
  ) {
    try {
      const data = await readFile(file);
      return res.writeHead(200, { 'Content-Type': types[extname(file)] }).end(data);
    } catch {
      /* Unknown file */
    }
  }
  res.writeHead(404).end();
}).listen(port, host, () => console.log('Serving /bounce-tracker/ on port', port));
