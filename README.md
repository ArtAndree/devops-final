# DevOps Final Project — КТ4

Node.js 20 + Express + prom-client, Docker Compose, GitHub Actions и Ansible.

## Приложение

```bash
npm ci
npm run lint
npm test
npm start
```

- `GET /` → `DevOps Final Project`
- `GET /health` → `{"status":"ok"}`
- `GET /metrics` → Prometheus exposition: collectDefaultMetrics и
  http_requests_total с method, route, status_code. Неизвестные URL имеют
  единый label unmatched, чтобы ограничить количество временных рядов.

## Стек одной командой

```bash
docker compose up -d
```

Если образ ещё не опубликован, Compose соберёт его из Dockerfile.
Для принудительной локальной сборки: `docker compose up -d --build`.

Приложение: http://localhost:3000, Prometheus: http://localhost:9090/targets,
Grafana: http://localhost:3001. Учебный вход Grafana: admin / final-local-admin.
Порты привязаны к localhost. Для другого пароля задайте
GRAFANA_ADMIN_PASSWORD перед первым запуском с новым volume.

Prometheus опрашивает app:3000/metrics каждые 5 секунд. Grafana автоматически
получает источник Prometheus с URL http://prometheus:9090.
Данные сохраняются в именованных volumes.

Примеры PromQL:
`sum(rate(http_requests_total[5m]))`,
`process_resident_memory_bytes / 1024 / 1024`,
`time() - process_start_time_seconds` (время работы в секундах).

## CI/CD

Ровно три jobs: lint → test → build-and-push.
Push и PR в main/develop запускают lint и test с PostgreSQL 16 alpine.
Публикация выполняется только при push в main, после успешного test.
GHCR получает latest и полный SHA. main защищена required checks lint/test.

Job публикации также реально запускает Compose на Ubuntu runner,
затем останавливает стек и разворачивает его через Ansible на localhost.
Второй запуск Ansible должен показать changed=0, failed=0.
Скрипт проверяет HTTP, Prometheus UP и здоровье datasource Grafana.
Артефакт final-evidence содержит оригинальные логи, JSON и скриншоты.
Runner временный: это проверка развёртывания, а не постоянно работающий сервер.

## Ansible на Ubuntu 24.04

```bash
sudo apt update
sudo apt install -y ansible
ansible-playbook -i inventory.ini deploy.yml --ask-become-pass
ansible-playbook -i inventory.ini deploy.yml --ask-become-pass
```

Playbook проверяет Docker и Compose v2 и устанавливает отсутствующие пакеты,
запускает Docker, создаёт /opt/devops-final, копирует Compose, Prometheus,
provisioning Grafana и исходники, выполняет docker compose up -d.
Исходники нужны, чтобы директория /opt/devops-final была самодостаточной
для сборки, если GHCR недоступен. Для приватного GHCR предварительно
авторизуйте root в реестре либо соберите образ локально.

Идемпотентность: apt state=present, service state=started, copy сравнивает
содержимое; задача Compose сообщает changed только при реальном lifecycle
изменении. Верификация в CI дополнительно требует changed=0 во втором recap.

## Критерии — 35 баллов

| Критерий | Баллы | Доказательство |
|---|---:|---|
| Три маршрута и метрики | 5 | Jest + metrics.txt + скриншоты |
| Dockerfile и кэширование | 3 | package/lock до COPY src, build log |
| Три сервиса Compose | 4 | compose-ps.log |
| Prometheus UP, Grafana datasource | 4 | JSON и скриншоты мониторинга |
| Три jobs и зависимости | 6 | ci-cd.yml и Actions |
| GHCR latest + SHA | 3 | лог build-and-push |
| Ansible выполняется | 5 | ansible-first.log |
| Повторный запуск идемпотентен | 3 | ansible-second.log, changed=0 |
| Скриншоты | 2 | артефакт final-evidence |

Таблица задаёт доказательства; фактический итог определяется успешными
запусками, а не наличием конфигурационных файлов.

Документация: [Grafana provisioning](https://grafana.com/docs/grafana/latest/administration/provisioning/),
[prom-client](https://github.com/siimon/prom-client),
[Docker Compose](https://docs.docker.com/compose/).
