# AGENTS — инструкции для LLM

Образовательное приложение **Karielan keildä lapšilla**: твёрской диалект карельского языка; приоритет — музейный **киоск**. Три сборки (`kiosk` / `web` / `android`) — [`docs/BACKLOG.md`](docs/BACKLOG.md) § «Три сборки»; ядро vs UI — [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) §1.1.

## Порядок чтения

1. Этот файл (`AGENTS.md`)
2. [`docs/STATUS.md`](docs/STATUS.md) — что уже сделано / stub / не начато
3. [`docs/BACKLOG.md`](docs/BACKLOG.md) — порядок реализации по ТЗ (P0→P3)
4. [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — структура и правила кода
5. [`docs/SCHEMAS.md`](docs/SCHEMAS.md) — JSON-контракты
6. [`docs/RECIPES.md`](docs/RECIPES.md) — пошаговые рецепты расширения
7. При продуктовых/UX вопросах: [`Техническое задание.md`](Техническое%20задание.md), [`docs/PRODUCT_BRIEF.md`](docs/PRODUCT_BRIEF.md) (доменный язык + **принятые решения** после альфа-теста: match enlarge, drag layout), [`docs/CONTENT_RULES.md`](docs/CONTENT_RULES.md)
8. Визуал и генерация ассетов: [`docs/ART_GUIDE.md`](docs/ART_GUIDE.md), рефы [`docs/art_refs/`](docs/art_refs/)
9. Черновик пар home/baby (озвучка MHKK): [`docs/LEXICON_HOME_BABY.md`](docs/LEXICON_HOME_BABY.md)

Корень приложения: `app/`. Запуск: `cd app && python main.py`.

## Жёсткие правила

1. **Навигация** — только `App.get_running_app().go_to(name)` и `go_back()`.  
   Запрещено: `self.manager.current = …`, `app.root.current = …` — ломает `NavigationStack`.
2. **Контент игр и подменю** — через JSON в `app/configs/`. Не дублировать логику match/explore в новых экранах-копиях.
3. **Сервисы** — через `app.get_service(relation_key, "match"|"explore", …)`. Не хардкодить `eats_service`.
4. **Сущности** — через `app.get_entities(entity_type)`. Новые типы — ключ в `ENTITY_FILES` (`registry.py`) + JSON-файл.
5. **Экраны** наследуют `BaseScreen`. Кнопки Back/Next уже на базовом экране.
6. **Лингвистика** — не выдумывать карельские слова/аудио. Озвучка только из курса «Miun harpaukšet karielan kieleh» через MHKK (`tools/import_audio_from_mhkk.py`). См. `docs/CONTENT_RULES.md` § «Откуда озвучка».
7. **Не коммитить** `venv/`, `.venv/`, `app/venv/`, IDE-мусор.
8. Менять только то, что нужно для задачи. Не рефакторить «заодно».
9. **Размеры UI** — без сырых пикселей (`96`, `192`…). Только `dp`/`sp`, `size_hint` / доли родителя, или `UIStyle.fit` / `node_radius` / `nav_side` (растут с окном, как плитки карты). Drag/финалы: правила полос и `direction` — [`docs/PRODUCT_BRIEF.md`](docs/PRODUCT_BRIEF.md) § «Правила layout»; не ставить flex-spacer `size_hint_y=1` рядом с `DRAG_BAND_*` / `FINISH_BAND_Y`.
10. **Linux touch / windowed** — см. [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) § «Linux touch (не ломать)». Кратко:
    - Не включать blanket `%(name)s = probesysfs` / mtdev без читаемого `/dev/input` (группа `input`). Иначе тач «умирает» или уезжает в другое окно. Политика только в `app/bootstrap_input.py`.
    - Карусель главного меню: **не** вызывать `rotate()` на `on_touch_move` (перестройка карточек срывает grab → DE крадёт жест/фокус). Поворот — на `touch_up` / после жеста.
    - `BaseScreen._root_layout.pos` всегда `(0, 0)` (Screen = RelativeLayout). Не ставить `self.pos`.
    - «Тупой» скролл карты в окне на Cinnamon — сначала жесты DE (`org.cinnamon.gestures`), **не** «чинить» через `scroll_timeout` / обвинение больших `MapNode`.
    - Круглый `MapNode.collide_point` не возвращать: ломает release внутри ScrollView; AABB + `separate_node_positions`.
    - `separate_node_positions`: после clamp продолжать разведение; узел у края отдаёт щель соседу (не «half-nudge», который съедает clamp). Под `KRL_KIOSK` — `margin_left=map_margin_left()` / `KIOSK_SHELL_TAB_PX` (42), чтобы AABB не уходили под EdgeTab shell. Тесты: `tests/test_map_node_hit.py` (в т.ч. киоск-разрешения).
11. **Линтер** — после правок Python: `ruff check app tests tools` из корня (конфиг `pyproject.toml`, пакет в `requirements-dev.txt`). `E402` в `app/main.py` не «чинить»: `apply_input_config()` обязан выполниться до импорта `Window`.
12. **Web-картинки (правило двух экземпляров)** — при добавлении, замене или удалении любого PNG в `app/assets/images/` обязательно синхронизировать зеркало `app/assets_web/images/**/*.webp` командой `.venv/bin/python tools/build_web_assets.py --clean` (проверка: `--check` и `tests/test_web_assets.py`). См. [`docs/ART_GUIDE.md`](docs/ART_GUIDE.md).

## Что можно без нового Python

| Задача | Действие |
|--------|----------|
| Новый match в теме «еда» | JSON в `configs/games/` + кнопка в menu map (`action: "match"`) |
| Новый узел на карте (stub/match/explore) | Правка `configs/menus/*.json` |
| Подключить тему home/baby (данные готовы) | entities JSON + menu map + правка `main_menu.json` |
| Новые животные/еда (если лексика согласована) | `assets/data/*.json` + PNG в `assets/images/` + `tools/build_web_assets.py --clean` |

## Что требует Python

| Задача | Где |
|--------|-----|
| Новый тип сущностей вне `ENTITY_FILES` | `registry.py` (+ при необходимости `RELATION_MAP`) |
| Новая механика (не match/explore) | screen + service + action/`screen` + регистрация в `ScreenManager` |
| Аудио / киоск / родительский (web/android) | новые модули; см. ТЗ и STATUS; kiosk PIN не делаем (лаунчер) |

## Стек

- Python 3.10+, Kivy (UI для **kiosk** и **android**)
- Данные / игровая логика: JSON + сервисы (целевое **ядро**, общее с будущим **web**)
- UI: Python без KV-файлов в текущей версии; web-оболочка — позже (BACKLOG 3.10)
- Целевые сборки (ещё не разведены в коде): `kiosk` (мышь blocked, свободная карта), `android` (touch, цепочка), `web` (мышь ok, цепочка). APK — [`docs/PLAN_APK.md`](docs/PLAN_APK.md); не начинать, пока работа явно не взята в ход
- Linux multi-app музейный киоск — sibling [`krl-kiosk-shell`](../krl-kiosk-shell/) (язычок/сайд-панель). Здесь только `KRL_KIOSK` / `KRL_IDLE` и игровая логика; не дублировать UI переключателя приложений
