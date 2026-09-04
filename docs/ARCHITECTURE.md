# Karielan Lapšilla — Architecture Spec

Версия 3.0 — сентябрь 2026. Отражает текущий код в `app/`.

## 1. Обзор

Модульная образовательная платформа на **Kivy**. Четыре опоры:

- **Menus** — экраны навигации; подменю (карта игр) — из JSON
- **Games** — переиспользуемые движки (`match`, `explore`)
- **Configs** — декларативные JSON для меню и игр
- **Navigation** — стек истории, отдельный от Kivy `ScreenManager`

Цель: новые игры/темы по возможности без копирования Python-логики.

## 2. Структура каталогов

```
app/
├── main.py                      # GameApp: данные, сервисы, навигация, ScreenManager
├── navigation/
│   └── stack.py                 # NavigationStack
├── screens/
│   ├── base/base_screen.py      # BaseScreen + Back/Next
│   ├── menu/
│   │   ├── main_menu_screen.py  # Фиксированное главное меню
│   │   ├── game_select_screen.py# Карта игр из JSON
│   │   └── stub_screen.py       # Заглушка
│   └── game/
│       ├── match_game_screen.py # «Найди пару»
│       └── explore_screen.py    # Свободное исследование (flip-карточки)
├── services/
│   ├── match_service.py
│   ├── explore_service.py
│   └── audio_service.py         # каркас playback (no-op / resolve path)
├── widgets/
│   ├── back_button.py / next_button.py / nav_button.py
│   ├── menu_button.py / map_node.py / flip_card.py / match_option_card.py
│   ├── labeled_image.py / hover_behavior.py / ui_style.py
├── configs/
│   ├── menus/food_games_map.json
│   └── games/food_match.json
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
```

**Правило:** вся навигация только через эти методы.

### Поток

```
main_menu
  └─ go_to("game_select")     # start_with_config("menus/food_games_map.json")
       ├─ action "explore" → go_to("explore")
       ├─ action "game"    → match_game.start_with_config(cfg) → go_to("match_game")
       └─ action "stub"    → go_to(target)
  └─ go_to("stub_home" | "stub_baby")   # темы жилище / детёныши пока заглушки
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
- `set_previous()` — legacy, навигация идёт через стек

### MainMenuScreen

Фиксированные 3 кнопки. Только «еда» открывает карту:

```python
self._open_menu("menus/food_games_map.json")
```

Home/baby → stub-экраны.

### GameSelectScreen

Карта (ScrollView + зигзаг узлов `MapNode`). Конфиг: `start_with_config("menus/….json")`.

Actions в `_handle_action`:

| action | Поведение |
|--------|-----------|
| `stub` | `go_to(btn_cfg["target"])` |
| `game` | load `btn_cfg["config"]` → `MatchGameScreen.start_with_config` → `go_to("match_game")` |
| `explore` | `ExploreScreen.start_with_config(btn_cfg)` → `go_to("explore")` |

Узлы с `enabled: false` не кликабельны (иконка замка).

### MatchGameScreen

Движок «животное → N вариантов». Берёт сервис:

```python
self.service = app.get_service(config["relation_key"], "match")
self.service.reset()
```

При `new_round() is None` → `go_back()`. Верный ответ → подсветка → следующий раунд.

### ExploreScreen

Пары из `ExploreService.get_pairs()`, UI — `FlipCard`. После всех уникальных флипов — `show_next(go_back)`.

### StubScreen

Текст: «Tämä kiza ei ole vielä valmiš».

## 5. Сервисы и фабрика

### RELATION_MAP (`main.py`)

```python
RELATION_MAP = {
    "eats": ("entities_animals", "entities_food"),
    "home": ("entities_animals", "entities_home"),  # entities не загружены
    "baby": ("entities_animals", "entities_baby"),  # entities не загружены
}
```

### get_service(relation_key, service_type)

- `"match"` → `MatchService(entities=related, relations, relation_key)`  
  (варианты ответов из *связанных* сущностей)
- `"explore"` → `ExploreService(entities, relations, relation_key, related_entities)`

### MatchService

- Фильтрует entities с ненулевым `relation_key` в `relation.json`
- `new_round(options_count)` → `{entity, correct, options, progress}` или `None`
- `reset()` — перемешать и с начала

### ExploreService

- `get_pairs()` → список `{key, data, related_key, related_data}`

### get_entities(entity_type)

Сейчас только `"animal"` и `"food"`. Для home/baby нужно расширить mapping и загрузку в `build()`.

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

### Relations (`assets/data/relation.json`)

```json
"cat": { "eats": "milk", "home": null, "baby": null }
```

Ключи отношений: `eats`, `home`, `baby`. `null` = пара ещё не задана.

## 7. Виджеты (кратко)

| Виджет | Назначение |
|--------|------------|
| `MenuButton` | Кнопки главного меню (markup, hover) |
| `MapNode` | Узел на карте игр |
| `LabeledImage` | Картинка + подпись, кликабельна |
| `FlipCard` | Двусторонняя карточка explore |
| `UIStyle` | Цвета, радиусы, шрифты, анимации hover |

Пути к ассетам — относительно cwd при запуске из `app/`.

## 8. Известные ограничения

См. актуальный список в [`STATUS.md`](STATUS.md). Важное для агентов:

- `home` / `baby` в `RELATION_MAP`, но JSON/load/`get_entities` не готовы
- `AudioService` есть; реальный SoundLoader и состав озвучки — TBD
- Прогресс узлов карты (серый/жёлтый/зелёный) в UI не персистится
- Киоск / PIN / buildozer — не начаты
