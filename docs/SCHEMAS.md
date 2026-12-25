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
  "id": "food",
  "title": "Ken midä šyöy?",
  "background_tiles": ["sun", "hill_water", "pines_hill"],
  "layout": {
    "map_height_factor": 1.9,
    "trail_color": [0.6, 0.85, 0.7, 1]
  },
  "buttons": [ /* узлы на тропе */ ]
}
```

| Поле карты | Тип | Обяз. | Описание |
|------------|-----|-------|----------|
| `id` | string | да* | Ключ прогресса (`food` / `home` / `baby`); нужен для invite и персиста статуса |
| `title` | string | да | Заголовок темы |
| `background_tiles` | array | нет | Плитки фона |
| `layout` | object | нет | Тропа / высота / цвет |
| `buttons` | array | да | Узлы на тропе |

\* для прогресса и пульсации «следующего» шага.

`background_tiles` — плитки фона (id из `assets/data/map_tiles.json`).

Строка id — автоматическая колонка: солнце сверху, птица под ним, рыба у водоёма, олень и следы у леса (`near` / `group` в каталоге плиток). Хвост без солнца повторяется на высокой карте, тропа сбоку от мотива. Объект `{id, x, y, w, h}` — ручное место: доли карты, `x`/`y` левый верх; генерация его не двигает. Высота `h` задаёт размер, ширина на экране считается из неё и пропорции картинки, чтобы рисунок не растягивался. Так карта «кто что ест» повторяет лист. Если задан `layout.positions`, тропа берётся из него, а не считается заново.

Без `background_tiles` — одно изображение `background` и зигзаг из `positions`. Цельный лист в репозитории только как референс `docs/art_refs/ui_map_select_game.png`; рабочие карты собираются из плиток.

### `layout` (все поля опциональны)

| Поле | Default | Описание |
|------|---------|----------|
| `positions` | встроенный зигзаг из 5 точек | Относительные `[rx, ry]` узлов тропы. Для плиток-объектов — явный манифест дороги |
| `map_height_factor` | `1.9` | Множитель `Window.height` (растёт, если `ry` > 1) |
| `trail_color` | зелёный | Цвет тропы RGBA 0..1 |

Если узлов больше, чем позиций, зигзаг **продлевается** автоматически (только режим без плиток).

### Поля узла (`buttons[]`)

| Поле | Тип | Обяз. | Описание |
|------|-----|-------|----------|
| `id` | string | да* | Стабильный id узла в прогрессе (`explore`, `match`, `reverse`, `drag`, `finish`, …) |
| `icon` | string | нет | Акварельная иконка узла; путь от `assets/images/` (напр. `ui/map_nodes/food_explore.png`). При наличии рисуется вместо текста |
| `text` | string | да* | Подпись для авторов / a11y (обычно карельский); на карте не рисуется, если задан `icon` |
| `subtext` | string | нет | Русская подпись (в UI карты не рисуется) |
| `color` | `[r,g,b,a]` 0..1 | нет | Тематическая заливка узла (wash); без поля — нейтральный серый |
| `enabled` | bool | нет | default `true`; `false` → замок, без клика, не приглашается пульсацией |
| `action` | string | да | `match` \| `game` \| `explore` \| `drag_feed` \| `pair_review` \| `stub` |

\* `id` нужен для прогресса; `text` желателен даже при `icon`.

Доменные имена узлов тропы (**карточки**, **3-к-1**, **3-к-2**, **3-к-3**, **карточки-память**) ↔ `id` / `action`: [`PRODUCT_BRIEF.md`](PRODUCT_BRIEF.md) § «Доменный язык игр».

### Прогресс узлов (рантайм)

`ProgressService` (`user_data_dir/map_progress.json`): статусы `not_started` / `in_progress` / `done` (для invite и будущего progress-bar). Сброс: `reset_all()` / `reset_map(map_id)`.  
Заливка узла — **тематический `color` из JSON** (как раньше). Узел `done` — ободок цвета `yes.svg` (`#2db848`) и та же галочка в правом нижнем крае кружка.  
Первый catalog-enabled узел по тропе, ещё не `done`, — **invite**: цветная волна от центра к краям (цвет узла). На свежей карте invite = `explore`.

**Unlock (M2):** `profile.map_unlock_free()` (киоск) и режим `overview` (Открытая карта) — все catalog-enabled. В Путешествии — только `done` и текущий invite; остальные `enabled=False` (ч/б иконка + замок). JSON `enabled: false` — stub, всегда закрыт. Оба web/android-режима пишут прогресс раздельно: Путешествие — `map_progress.json`, Открытая карта — `map_progress_overview.json` (киоск всегда использует `map_progress.json`).

Скролл карты: вход с главного меню → `scroll_to` на invite; возврат Back — тот же `scroll_y` (карта не пересобирается, обновляются done/invite/lock). После Next/автовыхода (`mark_progress_done`): киоск — без сдвига; app/web — центр на следующем invite. Resize → пересборка с тем же `scroll_y`.

### По action

**`action: "match"`** (предпочтительно; alias `"game"` устаревший)

| Поле | Описание |
|------|----------|
| `config` | Путь к game config, напр. `"games/food_match.json"` |

**`action: "drag_feed"`**

| Поле | Описание |
|------|----------|
| `config` | Путь к drag config, напр. `"games/food_drag.json"` |

**`action: "pair_review"`**

| Поле | Описание |
|------|----------|
| `config` | Путь к finish-конфигу, напр. `"games/food_finish.json"` |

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

### Match — `MatchGameScreen`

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

Направление match:

- `(entity_type, option_type) == RELATION_MAP[relation_key]` → **forward**
- наоборот → **reverse**
- иначе → ошибка

Эталоны: `food_match.json`, `food_match_reverse.json` (и аналоги home/baby).

Поведение UI (не JSON), все темы:
- верный: ✓ → enlarge рисунка в карточке **до** озвучки слова → слово → похвала; enlarge не сбрасываем; **без** park/перелёта к subject;
- неверный: ✕ → сразу `ei` / `valehuš` / `hairahuš` → flip к паре выбранного (`counterpart_for_wrong`).

Сводка: [`PRODUCT_BRIEF.md`](PRODUCT_BRIEF.md) § «Принятые решения после альфа-теста».

### Drag-feed — `DragFeedScreen`

```json
{
  "id": "food_drag",
  "title": "Vedä ja pudota",
  "relation_key": "eats",
  "entity_type": "animal",
  "option_type": "food",
  "targets_count": 2,
  "draggables_count": 3,
  "direction": "related_onto_subject"
}
```

| Поле | Описание |
|------|----------|
| `entity_type` | Тип сущностей **мишеней** (низ) |
| `option_type` | Тип **перетаскиваемых** (верх) |
| `targets_count` | Число мишеней |
| `draggables_count` | Число кусков |
| `direction` | `related_onto_subject` (default: еда/детёныш — 2 животных снизу, 3 опции сверху) \| `subject_onto_related` (жилище: 2 животных сверху, 3 дома снизу) |

`mapping` в раунде всегда `target_id → expected_piece_id`.  
Эталоны: `food_drag.json` / `baby_drag.json` — related→animal; `home_drag.json` — animal→home (`subject_onto_related`, counts 3/2).

Поведение UI (не JSON):
- куски сверху, мишени снизу (жест сверху вниз); tray — `drag_feed_layout.home_rects_in_band`;
- высота полос: `len(ряд)` больше → `UIStyle.DRAG_BAND_MINOR`, меньше → `DRAG_BAND_MAJOR` (не `size_hint_y=1` spacer — нормализация BoxLayout сжимает полосы);
- хитбокс цели — весь виджет цели (картинка + подпись), сравнение в координатах playfield;
- верный дроп: парковка у цели; озвучка — только похвала (`hyvin`…), **без** слова ответа (в отличие от match); см. `VOICE_CORRECT_OPTION_WORD` / `correct_drop_audio_steps`.

Сводная таблица правил: [`PRODUCT_BRIEF.md`](PRODUCT_BRIEF.md) § «Принятые решения» / layout drag и финалы.

### Финал секции — `PairReviewScreen`

Один экран, три игры. Общее: раунд ровно из `batch_size` канонических пар; короткий хвост (меньше `batch_size`) отрезается, не переносится; без дистракторов; пары из `match_hide.json` не стоят на одной странице, если канон одного животного читается как ответ другого; верное соединение — слово животного, затем слово пары, без похвалы между ними; на время своего слова увеличивается та сторона, которую называют; ошибка — только `ei` / `valehuš` / `hairahuš`. Когда страница собрана, перед перелистыванием звучит то же подтверждение, что в match при верном выборе: одна фраза из `hyvin` / `ka` / `da` / `verno` / `oigie` / `toži` / `moločča`.

Assemble/settle UI: куски сверху, цели снизу; обе полосы `UIStyle.FINISH_BAND_Y`; и куски, и цели позиционируются через `home_rects_in_band` с одним card-chrome (одинаковый размер верх/низ).

```json
{
  "id": "food_finish",
  "title": "Ken midä šyöy?",
  "relation_key": "eats",
  "entity_type": "animal",
  "option_type": "food",
  "batch_size": 3,
  "mode": "assemble"
}
```

| `mode` | Тема | Жест |
|--------|------|------|
| `assemble` | еда | перетащить еду на животное |
| `settle` | жилище | жильца перетаскивают в дом; в начале раунда ни один дом не выбран |
| `memory` | детёныш | карточки рубашкой вверх; первая говорит своё слово; верная пара — слово второй (только что открытой), затем снова первой; ошибка — только `ei`/`valehuš`/`hairahuš` |

`entity_type` / `option_type` только вперёд по `RELATION_MAP` (животное → вторая сторона). Эталоны: `food_finish.json`, `home_finish.json`, `baby_finish.json`.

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
  "pike": {
    "eats": null,
    "home": "river",
    "baby": null
  }
}
```

- `eats` / `home` / `baby` — id сущности в соответствующем `entities_*.json`, либо `null`. Это единственный верный ответ.
- `MatchService` пропускает записи, где `relation_key` is `None`
- Значения `eats` должны существовать в `entities_food.json`

Спорные пары, которые нельзя показывать рядом, лежат отдельно в `assets/data/match_hide.json`.

### 4a. Match hide — `assets/data/match_hide.json`

Ключ — `eats` / `home` / `baby`. Значение — список пар `[животное, другая сторона]`. Каноническую пару сюда не пишут.

```json
{
  "eats": [
    ["bird", "earthworm"]
  ],
  "home": [
    ["pike", "lake"]
  ]
}
```

Одна пара действует в обе стороны. `["pike", "lake"]`: у щуки среди жилищ нет озера, у озера среди животных нет щуки. `["bird", "earthworm"]`: у птицы нет червя, у червя нет птицы. `["hen", "grain"]`: курица не получает зерно в выборе, и на странице финала курица не стоит рядом с мышью, чей канон — зерно. Знакомство этот файл не читает.

---

## 5. Контракты сервисов

### MatchService.new_round(options_count=3)

Успех (forward — вопрос animal, ответ food; reverse — наоборот):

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
