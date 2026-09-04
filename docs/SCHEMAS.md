# JSON-схемы (контракты)

Все пути конфигов относительно `app/configs/`. Загрузка: `os.path.join(CONFIGS_DIR, path)`.

---

## 1. Menu map — `configs/menus/*.json`

Описывает карту игр для `GameSelectScreen`.

```json
{
  "title": "Ken midä šyöy?",
  "buttons": [ /* узлы на тропе, порядок = порядок на зигзаге */ ]
}
```

### Поля узла (`buttons[]`)

| Поле | Тип | Обяз. | Описание |
|------|-----|-------|----------|
| `text` | string | да | Подпись на узле (обычно карельский) |
| `subtext` | string | нет | Русская подпись (в UI карты сейчас не рисуется, поле для будущего) |
| `color` | `[r,g,b,a]` 0..1 | нет | Цвет узла; default серый |
| `enabled` | bool | нет | default `true`; `false` → замок, без клика |
| `action` | string | да | `game` \| `explore` \| `stub` |

### По action

**`action: "game"`**

| Поле | Описание |
|------|----------|
| `config` | Путь к game config, напр. `"games/food_match.json"` |

**`action: "explore"`**

| Поле | Описание |
|------|----------|
| `relation_key` | Ключ в `relation.json`, напр. `"eats"` |
| `entity_type` | Тип левой стороны пары, напр. `"animal"` (используется сервисом через RELATION_MAP) |

**`action: "stub"`**

| Поле | Описание |
|------|----------|
| `target` | Имя экрана в ScreenManager, напр. `"stub_home"` |

### Ограничение UI

На карте зашито до **5** позиций (`ZIGZAG` в `game_select_screen.py`). Лишние кнопки не отображаются. При >5 узлах нужно расширить `ZIGZAG` / высоту карты.

### Эталон

См. `app/configs/menus/food_games_map.json`.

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
| `entity_type` | Вопрос: ключ для `get_entities` (`animal`, …) |
| `option_type` | Варианты ответа: ключ для `get_entities` (`food`, …) |
| `options_count` | Число кнопок-ответов (обычно 3) |

Эталон: `app/configs/games/food_match.json`.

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
| `image` | Путь относительно cwd (`app/`) |

Файлы сейчас: `entities_animals.json`, `entities_food.json`.  
Планируются: `entities_home.json`, `entities_baby.json`.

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

Успех:

```json
{
  "entity": "cat",
  "correct": "milk",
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
