# Karielan Lapšilla — Architecture Spec

Версия 4.0 — ноябрь 2026. Отражает текущий код в `app/`.

## 1. Обзор

Модульная образовательная платформа на **Kivy**. Четыре опоры:

- **Menus** — экраны навигации; главное меню и карта игр — из JSON
- **Games** — переиспользуемые движки (`match`, `explore`, `drag_feed`, `pair_review`). Продуктовые имена узлов тропы: **карточки**, **3-к-1**, **3-к-2**, **3-к-3**, **карточки-память** — см. [`PRODUCT_BRIEF.md`](PRODUCT_BRIEF.md) § «Доменный язык игр»
- **Configs** — декларативные JSON для меню и игр
- **Navigation** — стек истории, отдельный от Kivy `ScreenManager`

Цель: новые игры/темы по возможности без копирования Python-логики.

## 2. Структура каталогов

```
app/
├── main.py                      # GameApp: registry load, сервисы, навигация, ScreenManager
├── paths.py                     # BASE_DIR, load_data/load_config, asset_path
├── registry.py                  # ENTITY_FILES, RELATION_MAP
├── navigation/
│   └── stack.py                 # NavigationStack
├── screens/
│   ├── base/base_screen.py      # BaseScreen + Back/Next
│   ├── menu/
│   │   ├── main_menu_screen.py  # Главное меню из JSON
│   │   ├── game_select_screen.py# Карта игр из JSON
│   │   └── stub_screen.py       # Заглушка
│   └── game/
│       ├── match_game_screen.py # «Найди пару» (forward/reverse)
│       ├── explore_screen.py    # Свободное исследование (flip-карточки)
│       └── pair_review_screen.py # финал секции: assemble / settle / memory
├── services/
│   ├── match_service.py
│   ├── explore_service.py
│   ├── drag_feed_service.py
│   ├── pair_review_service.py   # батчи пар и контракт озвучки финала
│   ├── progress_service.py      # персист прогресса узлов карты (+ reset)
│   ├── demo_controller.py       # attract: скрипт тропы «еда»
│   └── audio_service.py         # playback + phrases
├── widgets/
│   ├── back_button.py / next_button.py / nav_button.py
│   ├── menu_button.py / map_node.py / flip_card.py / match_option_card.py
│   ├── labeled_image.py / hover_behavior.py / ui_style.py
│   ├── memory_card.py           # рубашка карточки финала «детёныш»
│   ├── demo_badge.py            # уголок-робот в demo-режиме
│   ├── pilot_tool_button.py     # временные ↻ / demo на главном меню
├── configs/
│   ├── menus/main_menu.json
│   ├── menus/food_games_map.json
│   └── games/food_match.json, food_match_reverse.json
└── assets/
    ├── data/                    # entities_*.json, relation.json
    ├── images/{animals,food,home,baby,common,ui}/
    └── audio/{animals,food,home,baby}/   # AudioService каркас; файлы по id
```

## 3. Навигация

### NavigationStack (`navigation/stack.py`)

```
push(name) → вперёд
pop()      → предыдущий экран или None на корне
reset(root)→ старт приложения
```

### GameApp

```python
app.go_to("screen_name")  # push + sm.current
app.go_back()             # pop + sm.current
app.go_home()              # nav.reset("main_menu") + sm.current (demo / сброс стека)
```

**Правило:** вся навигация только через эти методы (не `manager.current` / `root.current`).

Корень `App` — `FloatLayout` (ScreenManager + `DemoBadge`). Экраны брать через `app.sm.get_screen(...)`, не `app.root.get_screen`.

### Поток

```
main_menu                    # configs/menus/main_menu.json
  └─ action "menu" → game_select + start_with_config(map)
       ├─ action "explore" → go_to("explore")
       ├─ action "match"|"game" → match_game.start_with_config(cfg) → go_to("match_game")
       ├─ action "stub"    → go_to(target)
       └─ иначе + "screen" → generic start_with_config / go_to
  └─ action "stub" → stub_home | stub_baby
```

### BackButton / NextButton

- `BackButton` → всегда `go_back()`
- `NextButton` на `BaseScreen`: по умолчанию скрыт; `show_next(callback)` / `hide_next()`
- Explore показывает Next после просмотра всех карточек

## 4. Экраны

### BaseScreen

- Корень: `FloatLayout`
- Автоматически держит Back (всегда) и Next (обычно скрыт) поверх контента
- `add_widget` / `clear_widgets` не снимают Back/Next

### MainMenuScreen

Кнопки из `configs/menus/main_menu.json`:

| action | Поведение |
|--------|-----------|
| `menu` | `game_select.start_with_config(config)` → `go_to("game_select")` |
| `stub` | `go_to(target)` |

### GameSelectScreen

Карта (ScrollView + узлы `MapNode`). Конфиг: `start_with_config("menus/….json")`.

Фон — плитки из `background_tiles` (каталог `assets/data/map_tiles.json`). Объекты `{id,x,y,w,h}` стоят вручную: высоту задаёт `h`, ширина на экране берётся из пропорции PNG. Строка id — автоматическая колонка. Тропа: `layout.positions`, если они заданы (карта еды — прежний зигзаг), иначе сбоку от мотива. `map_height_factor`, `trail_color` — в `layout`.

Прогресс: `map.id` + `button.id` → `ProgressService` (`not_started` / `in_progress` / `done`). Заливка узла — тематический `color` из JSON; следующий незавершённый enabled-узел — invite-волна. При входе в игру `app.set_progress_context` + `mark_progress_started`; полный проход → `mark_progress_done`. Карта пересобирается в `on_enter`.

Actions в `_handle_action`:

| action | Поведение |
|--------|-----------|
| `stub` | `go_to(btn_cfg["target"])` |
| `match` (alias `game`) | load game config → `MatchGameScreen.start_with_config` → `go_to("match_game")` |
| `drag_feed` | load config → `DragFeedScreen.start_with_config` → `go_to("drag_feed")` |
| `pair_review` | load config → `PairReviewScreen.start_with_config` → `go_to("pair_review")` |
| `explore` | `ExploreScreen.start_with_config(btn_cfg)` → `go_to("explore")` |
| + поле `screen` | generic: optional `start_with_config` → `go_to(screen)` |

Узлы с `enabled: false` не кликабельны (иконка замка).

### MatchGameScreen

Движок «вопрос → N вариантов». Берёт сервис с направлением из JSON:

```python
self.service = app.get_service(
    config["relation_key"], "match",
    entity_type=config["entity_type"],
    option_type=config["option_type"],
)
```

При `new_round() is None` → `go_back()`. Верный ответ → ✓ → похвала → park иконки у subject (как в drag-feed) → слово ответа → следующий раунд. Неверный → ✕ → реакция → flip к паре выбранного варианта (`counterpart_for_wrong`).

### ExploreScreen

Пары из `ExploreService.get_pairs()`, UI — `FlipCard`. Related type для audio — из `RELATION_MAP`. После всех уникальных флипов — `show_next(go_back)`.

### PairReviewScreen

Финал секции, `get_service(relation_key, "pair_review")`. Режим из JSON:

- `assemble` (еда) — drag еды на животное;
- `settle` (жилище) — жильца перетаскивают в дом, в начале ничего не выделено;
- `memory` (детёныш) — пара карт рубашкой вверх.

Assemble/settle: верное соединение — животное, затем пара, без `hyvin` между ними. Memory: по клику — вторая открытая, затем снова первая. Чужое соединение — только `ei` / `valehuš`. Собранная страница говорит ту же похвалу, что match (`hyvin`… / `moločča`); memory после этого ждёт стрелку Next (как explore), остальные режимы перелистывают сами. Back раньше — узел остаётся `in_progress`.

### StubScreen

Текст: «Tämä kiza ei ole vielä valmiš».

## 5. Сервисы и фабрика

### Registry (`registry.py`)

```python
ENTITY_FILES = {
    "animal": "entities_animals.json",
    "food": "entities_food.json",
    "home": "entities_home.json",   # грузится, если файл есть
    "baby": "entities_baby.json",
}

RELATION_MAP = {
    "eats": ("animal", "food"),
    "home": ("animal", "home"),
    "baby": ("animal", "baby"),
}
```

`GameApp.build()` заполняет `self.entities[type]` только для существующих файлов.

### get_service(relation_key, service_type, entity_type=None, option_type=None)

- `"match"` → `MatchService(subject, related, relations, relation_key, direction)`  
  direction: `forward` если `(entity_type, option_type) == RELATION_MAP[key]`, иначе `reverse`
- `"explore"` → `ExploreService(subject, relations, relation_key, related)`
- `"drag_feed"` → `DragFeedService(...)`
- `"pair_review"` → `PairReviewService(subject, related, relations, relation_key)`
- Незагруженный пул → явный `ValueError`

### MatchService

- **forward**: sequence = subject ids с ненулевым relation; options = related pool минус пары `match_hide.json` этого животного
- **reverse**: sequence = уникальные related ids; options = весь пул субъектов минус животные, для которых этот id записан в `match_hide.json`
- `new_round(options_count)` → `{entity, correct, options, progress}` или `None`. Верный ответ всегда один — каноническая пара
- `partner_of(related_id)` / `counterpart_for_wrong(chosen)` — для wrong-flip
- `reset()` — перемешать и с начала

### ExploreService

- `get_pairs()` → список `{key, data, related_key, related_data}`

### get_entities(entity_type)

Только из `self.entities`. Неизвестный / незагруженный тип → `ValueError`.

### Paths (`paths.py`)

- `load_data`, `load_config` — от `BASE_DIR`, не от cwd
- `asset_path(rel)` — абсолютный путь к ассету; JSON хранит относительные `assets/...`

### AudioService

- Playback через `paplay` / `ffplay` (PulseAudio); не Kivy SoundLoader — на desktop SDL2 часто «играет» без звука
- `resolve` / `has` / `play_entity` / `play_phrase`; папки через `audio_folder(entity_type)`
- Источник озвучки: курс «Miun harpaukšet karielan kieleh» → копия в MHKK `miun-harpaukset` → `tools/import_audio_from_mhkk.py` → `assets/audio/{animals,food,phrases}/{id}.ogg` (подробности: `docs/CONTENT_RULES.md`)

## 6. Данные

### Entities (`assets/data/entities_*.json`)

```json
"cat": {
  "krl": "kazi",
  "ru": "кошка",
  "category": "animal",
  "image": "assets/images/animals/cat.png"
}
```

Путь `image` относительный; UI резолвит через `asset_path`.

### Relations (`assets/data/relation.json`)

```json
"pike": { "eats": null, "home": "river", "baby": null }
```

Ключи отношений: `eats`, `home`, `baby`. `null` = пара ещё не задана.

Спорные пары, которые match не показывает ни в одну сторону, — `assets/data/match_hide.json`: списки `[животное, related]` по ключу отношения. Канон туда не входит. Explore файл не читает.

## 7. Виджеты (кратко)

| Виджет | Назначение |
|--------|------------|
| `MenuButton` | Кнопки главного меню (markup, hover) |
| `MapNode` | Узел на карте игр |
| `LabeledImage` | Картинка + подпись, кликабельна |
| `FlipCard` | Двусторонняя карточка explore |
| `UIStyle` | Цвета, шрифты, `fit` / `node_radius` / `nav_side` (без сырых px) |

## 8. Известные ограничения

См. актуальный список в [`STATUS.md`](STATUS.md). Важное для агентов:

- `home` / `baby` в `RELATION_MAP` / `ENTITY_FILES`, но JSON-файлов ещё нет (fail-fast при `get_service`)
- `AudioService`: paplay/ogg; клипы из MHKK (курс «Miun harpaukšet karielan kieleh») — см. CONTENT_RULES
- Прогресс узлов карты: `maps[map_id][node_id]` в `map_progress.json` (еда/дом/детёныши раздельно); `reset_all` / `reset_map`
- Demo attract: `DemoController` + `DemoBadge` (тропа food); вход — временные кнопки главного меню
- Киоск / PIN / buildozer — не начаты
