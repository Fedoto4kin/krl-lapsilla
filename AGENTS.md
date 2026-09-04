# AGENTS — инструкции для LLM

Образовательное приложение **Karielan keildä lapšilla**: твёрской диалект карельского языка, Kivy, приоритет — музейный киоск.

## Порядок чтения

1. Этот файл (`AGENTS.md`)
2. [`docs/STATUS.md`](docs/STATUS.md) — что уже сделано / stub / не начато
3. [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — структура и правила кода
4. [`docs/SCHEMAS.md`](docs/SCHEMAS.md) — JSON-контракты
5. [`docs/RECIPES.md`](docs/RECIPES.md) — пошаговые рецепты расширения
6. При продуктовых/UX вопросах: [`Техническое задание.md`](Техническое%20задание.md), [`docs/PRODUCT_BRIEF.md`](docs/PRODUCT_BRIEF.md), [`docs/CONTENT_RULES.md`](docs/CONTENT_RULES.md)

Корень приложения: `app/`. Запуск: `cd app && python main.py`.

## Жёсткие правила

1. **Навигация** — только `App.get_running_app().go_to(name)` и `go_back()`.  
   Запрещено: `self.manager.current = …`, `app.root.current = …` — ломает `NavigationStack`.
2. **Контент игр и подменю** — через JSON в `app/configs/`. Не дублировать логику match/explore в новых экранах-копиях.
3. **Сервисы** — через `app.get_service(relation_key, "match"|"explore")`. Не хардкодить `eats_service`.
4. **Сущности** — через `app.get_entities(entity_type)`. Новые типы — в `get_entities` + загрузка в `build()`.
5. **Экраны** наследуют `BaseScreen`. Кнопки Back/Next уже на базовом экране.
6. **Лингвистика** — не выдумывать карельские слова/аудио. См. `docs/CONTENT_RULES.md`.
7. **Не коммитить** `venv/`, `.venv/`, `app/venv/`, IDE-мусор.
8. Менять только то, что нужно для задачи. Не рефакторить «заодно».

## Что можно без нового Python

| Задача | Действие |
|--------|----------|
| Новый match в теме «еда» | JSON в `configs/games/` + кнопка в menu map |
| Новый узел на карте (stub/game/explore) | Правка `configs/menus/*.json` |
| Новые животные/еда (если лексика согласована) | `assets/data/*.json` + картинки |

## Что требует Python

| Задача | Где |
|--------|-----|
| Новая тема (home/baby) | данные + `main.py` load/map + menu map + MainMenu |
| Новая механика (не match/explore) | screen + service + action в `GameSelectScreen` + регистрация в `ScreenManager` |
| Аудио / киоск / PIN | новые модули; см. ТЗ и STATUS |

## Стек

- Python 3.10+, Kivy
- Данные: JSON; UI: Python (без KV-файлов в текущей версии)
- Две целевые сборки (ещё не реализованы): Android mobile и Android/Linux kiosk
