"""Verify live services and capture real browser screenshots on the Linux host."""
import html
import json
import time
import urllib.request
import base64
from pathlib import Path
from playwright.sync_api import sync_playwright

out = Path('evidence')
out.mkdir(exist_ok=True)


def get(url, auth=False):
    req = urllib.request.Request(url)
    if auth:
        token = base64.b64encode(b'admin:final-local-admin').decode()
        req.add_header('Authorization', 'Basic ' + token)
    with urllib.request.urlopen(req, timeout=10) as response:
        return response.read().decode()


def eventually(check):
    error = None
    for _ in range(60):
        try:
            return check()
        except Exception as exc:
            error = exc
            time.sleep(2)
    raise error


def target_up():
    result = json.loads(get('http://localhost:9090/api/v1/targets'))
    target = next(t for t in result['data']['activeTargets'] if t['labels']['job'] == 'app')
    assert target['health'] == 'up', target
    return result


assert eventually(lambda: get('http://localhost:3000/')) == 'DevOps Final Project'
assert json.loads(get('http://localhost:3000/health')) == {'status': 'ok'}
metrics = get('http://localhost:3000/metrics')
assert '# TYPE http_requests_total counter' in metrics
assert 'process_resident_memory_bytes' in metrics
(out / 'metrics.txt').write_text(metrics)
targets = eventually(target_up)
(out / 'prometheus-targets.json').write_text(json.dumps(targets, indent=2))
eventually(lambda: get('http://localhost:3001/api/health'))
datasource = json.loads(eventually(lambda: get('http://localhost:3001/api/datasources/uid/prometheus', True)))
assert datasource['url'] == 'http://prometheus:9090'
health = json.loads(eventually(lambda: get('http://localhost:3001/api/datasources/uid/prometheus/health', True)))
assert health['status'] == 'OK', health
(out / 'grafana-datasource.json').write_text(json.dumps({'datasource': datasource, 'health': health}, indent=2))

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={'width': 1440, 'height': 1000})
    for name, url in [('app', 'http://localhost:3000/'), ('health', 'http://localhost:3000/health'),
                      ('metrics', 'http://localhost:3000/metrics')]:
        page.goto(url)
        page.screenshot(path=str(out / (name + '.png')), full_page=False)
    page.goto('http://localhost:9090/targets')
    page.get_by_text('app:3000', exact=False).first.wait_for(timeout=30000)
    page.screenshot(path=str(out / 'prometheus-up.png'), full_page=True)
    page.goto('http://localhost:3001/login')
    page.get_by_label('Email or username').fill('admin')
    page.get_by_label('Password', exact=True).fill('final-local-admin')
    page.get_by_role('button', name='Log in', exact=True).click()
    page.wait_for_url(lambda url: '/login' not in url, timeout=30000)
    page.goto('http://localhost:3001/connections/datasources/edit/prometheus')
    page.wait_for_function("Array.from(document.querySelectorAll('input')).some(input => input.value === 'http://prometheus:9090')", timeout=30000)
    page.screenshot(path=str(out / 'grafana-prometheus.png'), full_page=True)
    for name in ['ansible-first', 'ansible-second', 'compose-ps']:
        log = (out / (name + '.log')).read_text()
        viewer = out / (name + '.html')
        viewer.write_text('<meta charset="utf-8"><title>Original captured log</title>'
                          '<style>body{background:#101820;color:#e5f4ed;font:17px monospace;padding:24px}pre{white-space:pre-wrap}</style>'
                          '<h2>Original captured Linux output: ' + name + '</h2><pre>' + html.escape(log) + '</pre>')
        page.goto(viewer.resolve().as_uri())
        page.screenshot(path=str(out / (name + '.png')), full_page=True)
    browser.close()
print('VERIFIED: 3 routes, default metrics, counter, Prometheus UP, Grafana datasource health OK')
