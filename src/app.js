const express = require('express');
const { Registry, Counter, collectDefaultMetrics } = require('prom-client');

const app = express();
app.disable('x-powered-by');
const register = new Registry();
collectDefaultMetrics({ register });
const requests = new Counter({
  name: 'http_requests_total',
  help: 'Total completed HTTP requests',
  labelNames: ['method', 'route', 'status_code'],
  registers: [register],
});

app.use((req, res, next) => {
  res.on('finish', () => {
    requests.inc({
      method: req.method,
      // Route patterns prevent arbitrary URLs from creating unbounded labels.
      route: req.route ? req.route.path : 'unmatched',
      status_code: String(res.statusCode),
    });
  });
  next();
});
app.get('/', (_req, res) => res.type('text/plain').send('DevOps Final Project'));
app.get('/health', (_req, res) => res.json({ status: 'ok' }));
app.get('/metrics', async (_req, res, next) => {
  try {
    res.set('Content-Type', register.contentType);
    res.end(await register.metrics());
  } catch (error) {
    next(error);
  }
});
module.exports = app;
