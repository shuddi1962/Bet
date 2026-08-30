// Serve static files + proxy to API
const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = 3000;
const API_PORT = 3002;

const mimeTypes = {
  '.html': 'text/html',
  '.js': 'application/javascript',
  '.css': 'text/css',
  '.json': 'application/json',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
};

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://localhost:${PORT}`);
  
  // CORS
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
  res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
  
  if (req.method === 'OPTIONS') { res.end(); return; }
  
  // Proxy API requests
  if (url.pathname.startsWith('/api/')) {
    try {
      const apiRes = await new Promise((resolve, reject) => {
        const proxyReq = http.request({
          hostname: 'localhost',
          port: API_PORT,
          path: url.pathname + url.search,
          method: req.method,
          headers: { 'Content-Type': 'application/json', ...req.headers },
        }, resolve);
        proxyReq.on('error', reject);
        req.pipe(proxyReq);
      });
      
      const chunks = [];
      apiRes.on('data', chunk => chunks.push(chunk));
      apiRes.on('end', () => {
        res.statusCode = apiRes.statusCode;
        res.setHeader('Content-Type', 'application/json');
        res.end(Buffer.concat(chunks));
      });
    } catch (e) {
      res.statusCode = 502;
      res.end(JSON.stringify({ error: e.message }));
    }
    return;
  }
  
  // Static files
  let filePath = url.pathname === '/' ? '/index.html' : url.pathname;
  filePath = path.join(__dirname, filePath);
  
  const ext = path.extname(filePath);
  const contentType = mimeTypes[ext] || 'text/plain';
  
  fs.readFile(filePath, (err, data) => {
    if (err) {
      res.statusCode = 404;
      res.end('Not found: ' + url.pathname);
      return;
    }
    res.setHeader('Content-Type', contentType);
    res.end(data);
  });
});

server.listen(PORT, () => {
  console.log('\n⚽ Football Intelligence Platform');
  console.log('='.repeat(40));
  console.log(`Frontend: http://localhost:${PORT}`);
  console.log(`API:      http://localhost:${API_PORT}`);
  console.log('='.repeat(40));
  console.log('\nOpen your browser to start using the platform!\n');
});
