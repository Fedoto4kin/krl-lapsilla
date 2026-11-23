# Karielan keildä lapšilla

Образовательное приложение на **Python + Kivy**: лексика тверского диалекта карельского языка через мини-игры. Приоритетная среда — музейный киоск; мобильный Android — вторичный канал.

## Быстрый старт

```bash
cd app
python -m venv ../.venv   # или использовать существующий
source ../.venv/bin/activate
pip install -r ../requirements.txt
python main.py
```

Рабочий каталог при запуске должен быть `app/` (пути к ассетам относительные).

## Документация

| Файл | Для кого |
|------|----------|
| [`AGENTS.md`](AGENTS.md) | LLM / агенты — читать первым |
| [`docs/STATUS.md`](docs/STATUS.md) | Что готово |
| [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Архитектура кода |
| [`docs/SCHEMAS.md`](docs/SCHEMAS.md) | JSON-контракты |
| [`docs/RECIPES.md`](docs/RECIPES.md) | Как расширять |
| [`docs/PRODUCT_BRIEF.md`](docs/PRODUCT_BRIEF.md) | Продукт кратко |
| [`docs/CONTENT_RULES.md`](docs/CONTENT_RULES.md) | Лингвистика |
| [`Техническое задание.md`](Техническое%20задание.md) | Полное ТЗ |

## Структура репозитория

```
app/           # код приложения
docs/          # документация для разработки и LLM
tools/         # утилиты (импорт аудио и т.п.)
```

## Стек

- Python 3.10+
- Kivy 2.3.x
- Ruff (только для разработки, `requirements-dev.txt`)

## Проверка

Из корня репозитория, с активированным `.venv`:

```bash
pip install -r requirements-dev.txt
ruff check app tests tools
```

## Лицензии контента

Лексика и аудио согласованы с носителями / авторами курса — см. `docs/CONTENT_RULES.md` и ТЗ. Не заменять AI-сгенерированными словоформами без экспертизы.
