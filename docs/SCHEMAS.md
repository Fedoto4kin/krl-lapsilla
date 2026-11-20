# JSON-схемы (контракты)

Все пути конфигов относительно `app/configs/`. Загрузка: `paths.load_config(rel_path)`.

---

## 0. Main menu — `configs/menus/main_menu.json`

```json
{
  "items": [ /* кнопки сверху вниз */ ]
}
```

Опционально: `"background"` — путь к фону (по умолчанию без фона).

| Поле item | Тип | Обяз. | Описание |
|-----------|-----|-------|----------|
| `title` | string | да | Заголовок (карельский) |
| `subtitle` | string | нет | Подпись (русский) |
| `ink` | `[r,g,b,a]` | нет | Цвет букв / акварельного свечения |
| `icon_big` | string | нет | Крупная иконка темы; путь от `assets/images/` (напр. `animals/cow.png`) |
| `icon_small` | string | нет | Маленькая иконка справа-снизу; путь от `assets/images/` |
| `action` | string | да | `menu` \| `stub` |
| `config` | string | для `menu` | Путь к menu map |
| `target` | string | для `stub` | Имя экрана в ScreenManager |

UI: карусель-вертушка (карточки по эллипсу, передняя крупнее). Тап по центру открывает тему; swipe / тап по боковой — поворот.

---

## 1. Menu map — `configs/menus/*.json`

Описывает карту игр для `GameSelectScreen`.

```json
{
  "title": "Ken midä šyöy?",
  "background": "assets/images/common/select_game_background.png",
  "layout": {
    "map_height_factor": 1.9,
    "positions": [[0.47, 0.10], [0.63, 0.35]],
    "trail_color": [0.6, 0.85, 0.7, 1]
  },
  "buttons": [ /* узлы на тропе */ ]
}
```

### `layout` (все поля опциональны)

| Поле | Default | Описание |
|------|---------|----------|
| `positions` | встроенный зигзаг из 5 точек | Относительные `[rx, ry]` |
| `map_height_factor` | `1.9` | Множитель `Window.height` (растёт, если `ry` > 1) |
| `trail_color` | зелёный | Цвет тропы RGBA 0..1 |

Если узлов больше, чем позиций, зигзаг **продлевается** автоматически.

### Поля узла (`buttons[]`)

| Поле | Тип | Обяз. | Описание |
|------|-----|-------|----------|
| `text` | string | да | Подпись на узле (обычно карельский) |
| `subtext` | string | нет | Русская подпись (в UI карты сейчас не рисуется) |
| `color` | `[r,g,b,a]` 0..1 | нет | Цвет узла; default серый |
| `enabled` | bool | нет | default `true`; `false` → замок, без клика |
| `action` | string | да | `match` \| `game` \| `explore` \| `stub` |

### По action

**`action: "match"`** (предпочтительно; alias `"game"` устаревший)

| Поле | Описание |
|------|----------|
| `config` | Путь к game config, напр. `"games/food_match.json"` |

**`action: "explore"`**

| Поле | Описание |
|------|----------|
| `relation_key` | Ключ в `relation.json`, напр. `"eats"` |
| `entity_type` | Тип левой стороны пары, напр. `"animal"` |

**`action: "stub"`**

| Поле | Описание |
|------|----------|
| `target` | Имя экрана в ScreenManager, напр. `"stub_home"` |

**Generic:** любое другое `action` при наличии поля `screen` — `go_to(screen)`; если есть `config` и у экрана есть `start_with_config`, конфиг загружается.

### Эталон

См. `app/configs/menus/food_games_map.json`, `main_menu.json`.

---

## 2. Game config — `configs/games/*.json`

Для `MatchGameScreen`.

```json
{
  "id": "food_match",
  "title": "Ken midä šyöy?",
  "relation_key": "eats",
  "entity_type": "animal",
  "option_type": "food",
  "options_count": 3
}
```

| Поле | Описание |
|------|----------|
| `id` | Уникальный идентификатор |
| `title` | Отображаемое имя (сейчас почти не используется в UI) |
| `relation_key` | Ключ в `relation.json` и в `RELATION_MAP` |
| `entity_type` | Вопрос: ключ для `get_entities` |
| `option_type` | Варианты ответа: ключ для `get_entities` |
| `options_count` | Число кнопок-ответов (обычно 3) |
| `alternatives` | Необязательно. Объект «id вопроса → список id ответов, которые тоже верны». Каноническая пара в `relation.json` не дублируется. Пример: в `home_match_reverse.json` у `coop` альтернатива `hen` — курица в выборе засчитывается, прямая игра по-прежнему спрашивает только петуха |

Направление match:

- `(entity_type, option_type) == RELATION_MAP[relation_key]` → **forward**
- наоборот → **reverse**
- иначе → ошибка

Эталоны: `food_match.json`, `food_match_reverse.json`.

---

## 3. Entities — `assets/data/entities_*.json`

Объект: ключ сущности → метаданные.

```json
{
  "cat": {
    "krl": "kazi",
    "ru": "кошка",
    "category": "animal",
    "image": "assets/images/animals/cat.png"
  }
}
```

| Поле | Описание |
|------|----------|
| `krl` | Слово на тверском карельском (показывается в UI) |
| `ru` | Русский перевод (для авторов; в match/explore как label не используется) |
| `category` | Логическая категория |
| `image` | Путь относительно `app/` (резолв через `paths.asset_path`) |

Файлы сейчас: `entities_animals.json`, `entities_food.json`.  
Ключи в `ENTITY_FILES` готовы для `home` / `baby` — файл грузится, если существует.

---

## 4. Relations — `assets/data/relation.json`

Ключ = id животного → объект отношений.

```json
{
  "cat": {
    "eats": "milk",
    "home": null,
    "baby": null
  }
}
```

- Значение — id сущности в соответствующем `entities_*.json`, либо `null`
- `MatchService` пропускает записи, где `relation_key` is `None`
- Значения `eats` должны существовать в `entities_food.json`

---

## 5. Контракты сервисов

### MatchService.new_round(options_count=3)

Успех (forward — вопрос animal, ответ food; reverse — наоборот):

```json
{
  "entity": "cat",
  "correct": "milk",
  "accepted": ["milk"],
  "options": ["milk", "fish", "grass"],
  "progress": "3/10"
}
```

Конец последовательности: `None` (экран делает `go_back()`).

### ExploreService.get_pairs()

```json
[
  {
    "key": "cat",
    "data": { "krl": "kazi", "image": "...", "...": "..." },
    "related_key": "milk",
    "related_data": { "krl": "maido", "image": "...", "...": "..." }
  }
]
```

Пары без `related_key` или без записи в related entities пропускаются.
