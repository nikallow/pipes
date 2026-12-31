# Pipes

Go Engine и Python Analytics (FastAPI) для проверки OpenAPI и CI/CD. Analytics вызывает Engine через сгенерированный клиент.

## Запуск

```sh
docker compose up --build --wait
curl -fsS http://127.0.0.1:8000/api/v1/multiply -H 'Content-Type: application/json' -d '{"a":6,"b":7}'
docker compose down
```

Ответ - `{"value":42}`. Swagger UI - http://127.0.0.1:8000/docs.

Для локальной разработки в каждом приложении есть собственный mise.toml. Из корня:

```sh
mise -C apps/engine trust
mise -C apps/analytics trust
mise -C apps/engine run setup
mise -C apps/analytics run setup
```

Запуск в разных терминалах: `mise -C apps/engine run start` и `mise -C apps/analytics run start`. Проверки - `mise run check` из каталога приложения.

Контракт находится в [contracts/openapi.yaml](contracts/openapi.yaml). После его изменения запусти `mise run generate` в каждом приложении и закоммить сгенерированный код. CI не запускает кодогенерацию.

## CI/CD

| Workflow | Назначение |
|---|---|
| [ci.yml](.github/workflows/ci.yml) | Оркестратор: выбор изменённых приложений, Gitleaks, smoke, итоговый required check |
| [engine.yml](.github/workflows/engine.yml) | Проверка Go-модулей, golangci-lint, тесты, сборка |
| [analytics.yml](.github/workflows/analytics.yml) | Ruff, ty, pytest, сборка wheel и sdist |
| [infra.yml](.github/workflows/infra.yml) | actionlint, ShellCheck, zizmor, проверка Compose и Trivy config |
| [security.yml](.github/workflows/security.yml) | govulncheck, uv audit, Trivy для Docker-образов, zizmor |
| [release.yml](.github/workflows/release.yml) | Сборка по тегу, проверка и публикация образа в GHCR, GitHub Release |

CI запускается на PR, push в main, вручную и ежедневно в 00:00 UTC. Изменения приложения запускают его проверки и smoke; изменение контракта - проверки обоих приложений. Security запускается ежедневно в 00:00 UTC и вручную. Dependabot - по средам в 04:00 UTC.

Результаты проверок доступны в отдельных шагах Actions, замечания линтеров - в аннотациях GitHub. В Artifacts сохраняются только сборки (7 дней). Smoke запускает Compose и проверяет один сквозной запрос. В релизе используются те же workflows сборки; публикация выполняется только после успешных проверок.

Теги: `engine/v0.1.0`, `analytics/v0.1.0`. Версия Python должна совпасть с pyproject.toml. Образы публикуются в `ghcr.io/<owner>/<repo>/<app>:vX.Y.Z`, файлы сборки прикрепляются к GitHub Release. Trivy блокирует публикацию при исправимых HIGH/CRITICAL уязвимостях. Деплоя на сервер нет.

## Переиспользование

- Приложение: скопируй нужный каталог apps/ вместе с конфигурацией, lock-файлами и Dockerfile.
- CI: скопируй workflow приложения и добавь его вызов, фильтр и зависимость в ci.yml. В настройках защиты ветки можно требовать check `required`.
- Инфраструктурные утилиты: .github/ci/mise.toml и mise.lock. Корневого mise нет.
- Security и Release: добавь новое приложение в соответствующие jobs, матрицу образов и правила тегов.
- Обновления: .github/dependabot.yml.
