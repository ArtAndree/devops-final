const request = require('supertest');
const app = require('../src/app');

test('GET / returns the project title', async () => {
  const res = await request(app).get('/');
  expect(res.status).toBe(200);
  expect(res.text).toBe('DevOps Final Project');
});
test('GET /health returns healthy JSON', async () => {
  const res = await request(app).get('/health');
  expect(res.status).toBe(200);
  expect(res.body).toEqual({ status: 'ok' });
});
test('GET /metrics exposes default metrics and an incrementing counter', async () => {
  const before = await request(app).get('/metrics');
  await request(app).get('/health');
  const after = await request(app).get('/metrics');
  expect(after.status).toBe(200);
  expect(after.headers['content-type']).toMatch(/text\/plain/);
  expect(after.text).toContain('# TYPE http_requests_total counter');
  expect(after.text).toContain('process_resident_memory_bytes');
  const pattern = /http_requests_total\{method="GET",route="\/health",status_code="200"\} (\d+)/;
  expect(Number(after.text.match(pattern)[1])).toBe(Number(before.text.match(pattern)[1]) + 1);
});
test('unknown URLs use a bounded metric label', async () => {
  await request(app).get('/missing-123');
  const res = await request(app).get('/metrics');
  expect(res.text).toContain('route="unmatched"');
  expect(res.text).not.toContain('route="/missing-123"');
});
