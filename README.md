# Pipes

Навайбил два небольших приложения на Go и Python (FastAPI) для экспериментов с OpenAPI и CI/CD.
Analytics обращается к Engine через сгенерированный HTTP-клиент.

Проект делал в первую очередь для себя, чтобы нормально разобраться с GitHub Actions и в дальнейшем переиспользовать конфигурации в своих проектах, а то надоело тыкать иишку со словами: "сделай мне лучший пайплайн в мире" (оно очевидно не работает). Буду рад замечаниям и рекомендациям по организации пайплайнов.

## Запуск

```sh
docker compose up --build --wait
curl -fsS http://127.0.0.1:8000/api/v1/multiply -H 'Content-Type: application/json' -d '{"a":6,"b":7}'
docker compose down
```

Ожидаемый ответ - `{"value":42}`.

Swagger UI - http://127.0.0.1:8000/docs.

### Локальная разработка

У каждого приложения собственное окружение, конфигурации инструментов и lock-файлы.
Для управления версиями инструментов и задачами используется [mise](https://mise.jdx.dev/).

Из корня репозитория:

```sh
mise -C apps/engine trust
mise -C apps/analytics trust

mise -C apps/engine run setup
mise -C apps/analytics run setup
```

Запуск в разных терминалах:

```sh
mise -C apps/engine run start
```

```sh
mise -C apps/analytics run start
```

Из каталога соответствующего приложения доступны следующие команды:

| Команда | Назначение |
|---|---|
| `mise run setup` | Установка зависимостей |
| `mise run lint` | Статический анализ и проверка форматирования |
| `mise run format` | Форматирование кода |
| `mise run test` | Запуск тестов |
| `mise run build` | Сборка приложения |
| `mise run check` | Последовательный запуск lint, test и build |
| `mise run audit` | Проверка зависимостей на наличие известных уязвимостей |
| `mise run generate` | Генерация кода из OpenAPI |

Переменные окружения задаются через `.env` внутри соответствующего приложения.
Примеры приведены в `.env.example`.

### OpenAPI

Межсервисный контракт описан в [contracts/openapi.yaml](contracts/openapi.yaml).

- [Engine](apps/engine) - генерация моделей и серверного интерфейса через oapi-codegen.
- [Analytics](apps/analytics) - генерация клиента через openapi-python-client.

После изменения контракта:

```sh
mise -C apps/engine run generate
mise -C apps/analytics run generate
```

Сгенерированный код хранится в репозитории. Генерация выполняется локально.

## CI/CD

### Структура

| Workflow | Назначение |
|---|---|
| [ci.yml](.github/workflows/ci.yml) | Определение изменённых компонентов, запуск проверок, Gitleaks и smoke-тест |
| [engine.yml](.github/workflows/engine.yml) | Проверка Go-модулей, golangci-lint, тесты с race detector, сборка бинарного файла |
| [analytics.yml](.github/workflows/analytics.yml) | Ruff, ty, pytest, сборка wheel и sdist |
| [infra.yml](.github/workflows/infra.yml) | actionlint, ShellCheck, zizmor, проверка Docker Compose и Trivy config |
| [security.yml](.github/workflows/security.yml) | Аудит зависимостей, Docker-образов и GitHub Actions |
| [release.yml](.github/workflows/release.yml) | Сборка по тегу, публикация Docker-образа и создание GitHub Release |

Для приложений используются reusable workflows (`workflow_call`), которые вызываются как из CI, так и при создании релизов.

Для кеширования зависимостей используются встроенные возможности setup-go и setup-uv. Кеши Docker-сборок в Security разделены по приложениям.

### Правила запуска

CI запускается при создании и обновлении PR, push в `main`, вручную и ежедневно в 00:00 UTC.

Для определения изменений используется [dorny/paths-filter](https://github.com/dorny/paths-filter).

| Изменения | Запускаемые проверки |
|---|---|
| `apps/engine/**` | Engine, smoke |
| `apps/analytics/**` | Analytics, smoke |
| `contracts/**` | Engine, Analytics, smoke |
| `compose.yaml` | Infrastructure, smoke |
| `.github/**` | Infrastructure |
| Dockerfile приложения | Дополнительно Infrastructure |
| README.md | Только общие проверки |

Правила суммируются. Изменения workflow приложения дополнительно запускают его проверки, изменения `ci.yml` - все проверки.

Gitleaks выполняется независимо от изменённых файлов. Итоговый job `required` используется для проверки результатов выбранных jobs. Его можно указать в правилах защиты ветки.

При ручном запуске и запуске по расписанию проверяются все приложения.

### Проверки и сборка

Линтеры, тесты и сборка вынесены в отдельные шаги. Для отображения замечаний в интерфейсе GitHub используются problem matchers и GitHub-формат вывода инструментов.

Дополнительно выполняется smoke-тест:

1. Сборка и запуск приложений через Docker Compose
2. Ожидание готовности контейнеров по HEALTHCHECK
3. HTTP-запрос к Analytics, который обращается к Engine
4. Проверка результата вычисления
5. Вывод логов при ошибке и остановка контейнеров

Результаты сборки сохраняются в GitHub Actions Artifacts на 7 дней.

- Engine - архив с бинарным файлом
- Analytics - wheel и sdist

Примеры выполнения:

- [Первоначальный PR](https://github.com/nikallow/pipes/pull/1)
- [CI на PR](https://github.com/nikallow/pipes/actions/runs/53008230874)
- [CI на main](https://github.com/nikallow/pipes/actions/runs/53009182352)
- [Smoke-тест](https://github.com/nikallow/pipes/actions/runs/53009182352/job/164134467729)

### Безопасность

| Инструмент | Назначение |
|---|---|
| gosec | Статический анализ Go-кода в составе golangci-lint |
| Ruff (S) | Проверки безопасности Python-кода |
| Gitleaks | Поиск секретов в истории изменений |
| govulncheck | Проверка Go-кода и зависимостей |
| uv audit | Аудит Python-зависимостей |
| Trivy | Проверка конфигураций и Docker-образов |
| zizmor | Статический анализ GitHub Actions |

[Security](.github/workflows/security.yml) запускается ежедневно в 00:00 UTC и вручную.
Для проверки Docker-образов используется матрица приложений.

[Dependabot](.github/dependabot.yml) проверяет обновления Go-модулей, Python-зависимостей, Docker-образов и GitHub Actions по средам в 04:00 UTC.

В процессе разработки Trivy обнаружил уязвимости в BusyBox и срабатывание на setuptools из состава SBOM pip. Обновил пакеты BusyBox и убрал ненужный в runtime pip.

- [Первоначальное сканирование](https://github.com/nikallow/pipes/actions/runs/53004657986)
- [PR с исправлениями](https://github.com/nikallow/pipes/pull/2)
- [Повторное сканирование](https://github.com/nikallow/pipes/actions/runs/53008497481)
- [Обсуждение срабатывания на setuptools в репозитории Trivy](https://github.com/aquasecurity/trivy/discussions/11031)

После исправлений в образе Analytics остались уязвимости системных пакетов Debian, для которых на момент проверки отсутствовали исправления.

Ночной аудит выявляет все HIGH и CRITICAL уязвимости. При публикации релиза блокирующими являются только те, для которых доступны исправления (`--ignore-unfixed`).

### Релизы

Приложения версионируются независимо. Для создания релиза используется тег вида `<app>/v<major>.<minor>.<patch>`.

```sh
git tag -a engine/v0.1.0 -m "Engine v0.1.0"
git push origin engine/v0.1.0
```

Коммит должен входить в историю `main`. Для Analytics дополнительно проверяется соответствие версии тега версии в `pyproject.toml`.

При создании тега:

1. Определяется приложение
2. Вызывается соответствующий reusable workflow
3. Артефакты сборки передаются в job `publish`
4. Собирается Docker-образ и проверяется через Trivy
5. Образ публикуется в GitHub Container Registry
6. Создаётся GitHub Release с автоматически сгенерированными Release Notes и файлами сборки

| Приложение | Workflow | Release |
|---|---|---|
| Engine | [Запуск](https://github.com/nikallow/pipes/actions/runs/53009332611) | [v0.1.0](https://github.com/nikallow/pipes/releases/tag/engine/v0.1.0) |
| Analytics | [Запуск](https://github.com/nikallow/pipes/actions/runs/53009332695) | [v0.1.0](https://github.com/nikallow/pipes/releases/tag/analytics/v0.1.0) |

Опубликованные образы:

```sh
docker pull ghcr.io/nikallow/pipes/engine:v0.1.0
docker pull ghcr.io/nikallow/pipes/analytics:v0.1.0
```

CD ограничен публикацией релизов и Docker-образов. Деплой на сервер в будущем будет через Dokploy.

## Переиспользование

- Для отдельного приложения достаточно скопировать соответствующий каталог из `apps/`. Контекст сборки Dockerfile - каталог приложения.
- Для переноса проверок приложения - соответствующий workflow и его вызов из `ci.yml`.
- Для подключения нового приложения - добавить фильтр изменений, output, вызов workflow и зависимость в `required`.
- Для инфраструктурных проверок - [infra.yml](.github/workflows/infra.yml) и [.github/ci](.github/ci).
- Для аудита и релизов - добавить приложение в соответствующие jobs, матрицу образов и правила обработки тегов.
