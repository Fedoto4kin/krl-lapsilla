# Karielan Lapšilla — Architecture Spec

Версия 4.2 — декабрь 2026. Отражает текущий код в `app/` + целевые слои ядро / UI (§1.1). Linux touch — §8.

## 1. Обзор

Модульная образовательная платформа. Четыре опоры (ядро в `core/`, Kivy в `app/`, веб-оболочка в `web/` + `server/`):

- **Menus** — экраны навигации; главное меню и карта игр — из JSON
- **Games** — переиспользуемые движки (`match`, `explore`, `drag_feed`, `pair_review`). Продуктовые имена узлов тропы: **карточки**, **3-к-1**, **3-к-2**, **3-к-3**, **карточки-память** — см. [`PRODUCT_BRIEF.md`](PRODUCT_BRIEF.md) § «Доменный язык игр»
- **Configs** — декларативные JSON для меню и игр
- **Navigation** — стек истории, отдельный от Kivy `ScreenManager`

Цель: новые игры/темы по возможности без копирования Python-логики; три сборки делят **ядро**, различаются **BuildProfile** и UI-оболочкой.

### 1.1 Сборки и слои (целевое)

Продуктовый канон: **kiosk** / **web** / **android** — [`BACKLOG.md`](BACKLOG.md) § «Три сборки», [`PRODUCT_BRIEF.md`](PRODUCT_BRIEF.md).  
Пакет `core/` уже вынесен (BACKLOG 3.14): сервисы игр и прогресс без Kivy/DOM. Локальный web-MVP: Vue рисует экраны, FastAPI на `:8090` проверяет ходы.

```mermaid
flowchart TB
  subgraph core [Core_platform_agnostic]
    configs[JSON_configs_entities]
    services[Game_and_Progress_services]
    profile[BuildProfile_flags]
    nav_rules[Navigation_and_unlock_policy]
  end
  subgraph uiKivy [UI_Kivy]
    screens[screens_widgets]
    kivyApp[GameApp_bootstrap]
  end
  subgraph uiWeb [UI_Web]
    webShell[Vue_shell_local]
  end
  profile --> services
  profile --> nav_rules
  configs --> services
  services --> screens
  services --> webShell
  kivyApp --> screens
  kivyApp -->|"build_kiosk_or_android"| profile
  webShell -->|"build_web"| profile
```

| Слой | Содержимое | Сборки |
|------|------------|--------|
| **Ядро** | `registry`, JSON configs/entities, сервисы match/explore/drag/pair_review/progress/audio (контракты), политика разблокировки карты, чтение BuildProfile | все три |
| **UI Kivy** | `screens/`, `widgets/`, `main.py` bootstrap | **kiosk**, **android** (разный профиль, один движок) |
| **UI Web** | Vue 3 + Vite (`web/`), API в `server/` | **web** (локальная страница; VK / Яндекс / выкладка — позже) |

**Граница:** сервисы не импортируют виджеты. Продуктовые отличия сборок — методы `app.profile` ([`app/builds/profile.py`](../app/builds/profile.py)), не `if KRL_KIOSK`. Новое отличие = метод на `BuildProfile`. Окно и ввод (fullscreen, cursor, `map_margin_left`) остаются в `runtime_settings`.

**BuildProfile** (`KRL_BUILD=kiosk|web|android`; без него `KRL_KIOSK=1` → kiosk, иначе web). JSON `configs/builds/` — ещё не:

| Флаг | kiosk | web | android |
|------|-------|-----|---------|
| `input.mouse` | `blocked` (hide cursor / touch-first) | `allowed` | `none` (touch) |
| `map.unlock` | `free` | `sequential` | `sequential` |
| `demo` | true | false | false |
| `idle` | true | false | false |
| `attributions` | на `intro` (текст+QR, бейдж 3+) | `about_page` | `about_page` |
| admin / parental | нет (лаунчер shell) | parental | parental |

До JSON те же правила живут в классах `KioskProfile` / `AppProfile` / `AndroidProfile` (`AndroidProfile` переопределяет только CTA).

## 2. Структура каталогов

```
app/
├── main.py                      # GameApp: registry load, сервисы, навигация, ScreenManager
├── bootstrap_input.py           # Linux touch Config до Window (см. § «Linux touch»)
├── builds/profile.py            # BuildProfile: kiosk / web / android (полиморфизм правил)
├── runtime_settings.py          # env окна: KRL_KIOSK / fullscreen / cursor; KRL_BUILD читает profile
├── paths.py                     # BASE_DIR, load_data/load_config, asset_path
├── registry.py                  # ENTITY_FILES, RELATION_MAP
├── navigation/
│   └── stack.py                 # NavigationStack
├── screens/
│   ├── base/base_screen.py      # BaseScreen + Back/Next
│   ├── menu/
│   │   ├── intro_screen.py      # Приветствие всех сборок; футер атрибуций только kiosk
│   │   ├── main_menu_screen.py  # Главное меню из JSON
│   │   ├── game_select_screen.py# Карта игр из JSON
│   │   └── stub_screen.py       # Заглушка
│   └── game/
│       ├── match_game_screen.py # «Найди пару» (forward/reverse)
│       ├── explore_screen.py    # Свободное исследование (flip-карточки)
│       ├── drag_feed_screen.py  # drag and drop (еда / жилище / детёныш)
│       └── pair_review_screen.py # финал секции: assemble / settle / memory
├── services/
│   ├── match_service.py
│   ├── explore_service.py
│   ├── drag_feed_service.py
│   ├── pair_review_service.py   # батчи пар и контракт озвучки финала
│   ├── progress_service.py      # персист прогресса узлов карты (+ reset)
│   ├── idle_service.py          # бездействие 15 мин → заставка + сброс прогресса
│   ├── demo_controller.py       # attract: скрипт тропы «еда»
│   ├── attributions.py          # тексты intro / about; SHOW_NOVAK_LINE
│   └── audio_service.py         # playback + phrases
├── widgets/
│   ├── back_button.py / next_button.py / nav_button.py
│   ├── menu_button.py / map_node.py / flip_card.py / match_option_card.py
│   ├── labeled_image.py / hover_behavior.py / ui_style.py
│   ├── memory_card.py           # рубашка карточки финала «детёныш»
│   ├── demo_badge.py            # уголок-робот в demo-режиме
│   ├── pilot_tool_button.py     # временные ↻ / demo на главном меню
│   ├── attribution_panel.py / age_badge.py  # рамка атрибуций и 3+ на intro
│   ├── intro_motifs.py / pulse_dot.py       # мотивы заставки и точка CTA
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
app.go_home()              # киоск → intro; иначе main_menu. Сброс стека
app.enter_main_menu()      # intro → карусель; web/android без режима — экран выбора
```

Холодный старт всегда `intro` (пустой nav). `attract_home_screen()` / `go_home` / idle → `profile.home_screen()` (киоск: intro; web/android: `main_menu`).

`app.profile` выбирается в `GameApp.build()` (`current_profile()`). Экраны зовут `app_profile()`, не сравнивают env. Киоск: свободная карта, без рецентра после Next, demo, футер intro, idle по умолчанию. Web/android (`theme_gates`): после intro режим `journey` или `overview` в `play_mode.json`; оба режима пишут прогресс в отдельные хранилища (`map_progress.json` для Путешествия и `map_progress_overview.json` для Открытой карты, `mark_started` / `mark_done`); Путешествие держит узлы по цепочке и открывает следующую тему только после `theme_done` предыдущей; Открытая карта (`overview`) открывает все catalog-enabled узлы и темы, отмечает пройденные и подсвечивает следующий рекомендованный invite-волной. Переключение сейчас — временная кнопка на главном меню; целевое место — родительский раздел (BACKLOG 2.7) вместе со сбросом прогресса. Рецентр на invite после Next; галочка на полностью пройденной теме и пульс Back только на её карте. Без demo и без футера. `KRL_IDLE=0` гасит заставку на киоске; на web/android idle не включается. `map_margin_left()` / `KIOSK_SHELL_TAB_PX` — левый inset карты под EdgeTab (только `KRL_KIOSK`, это хром окна). `IdleService`: touch/key и навигация сбрасывают таймер; робот сам не стартует.

**Web-площадки (канон, SDK позже):** свой сервер → затем Яндекс/VK. Прогресс **по площадкам отдельно** (один человек в Яндексе и VK = два клиента). Киоск/Android — один локальный прогресс. Площадка даёт iframe + user id; игровой прогресс ведёт наше ядро. Контракт на потом: `PlayerIdentity` + `ProgressStore` (BACKLOG 3.15).

**Правило:** вся навигация только через эти методы (не `manager.current` / `root.current`).

Корень `App` — `FloatLayout` (ScreenManager + `DemoBadge`). Экраны брать через `app.sm.get_screen(...)`, не `app.root.get_screen`.

### Поток

```
intro → mode_select (web/android, если режим ещё не выбран) → main_menu
main_menu                    # configs/menus/main_menu.json; locked-тема не открывается
                             # web: «Начать заново» сбрасывает прогресс, режим остаётся
  └─ action "menu" → game_select + start_with_config(map)
       ├─ action "explore" → go_to("explore")
       ├─ action "match"|"game" → match_game.start_with_config(cfg) → go_to("match_game")
       ├─ action "stub"    → go_to(target)
       └─ иначе + "screen" → generic start_with_config / go_to
  └─ action "stub" → stub_home | stub_baby
```

### BackButton / NextButton

- `BackButton` → всегда `go_back()`; `NextButton` скрыт по умолчанию (`show_next` / `hide_next`)
- Позиция: **верхние углы** (`UIStyle.nav_y`); `nav_left_x()` — только край, без inset EdgeTab (язычок по центру слева). Карта узлов по-прежнему с `map_margin_left()`
- Ассет: doodle-шеврон на акварельной нашивке (`ui/back.png` / `next.png`; runtime-слои `*_arrow` / `*_wash`, пульс только wash); hit шире картинки (`nav_hit_pad`)
- Explore показывает Next после просмотра всех карточек

## 4. Экраны

### BaseScreen

- Корень: `FloatLayout` (`_root_layout`)
- Автоматически держит Back (всегда) и Next (обычно скрыт) поверх контента
- `add_widget` / `clear_widgets` не снимают Back/Next
- **`_root_layout.pos = (0, 0)`** всегда. `Screen` — `RelativeLayout`; привязка к `self.pos` (координаты в ScreenManager) ломает hit-test в оконном режиме

### MainMenuScreen

Кнопки из `configs/menus/main_menu.json`:

| action | Поведение |
|--------|-----------|
| `menu` | `game_select.start_with_config(config)` → `go_to("game_select")` |
| `stub` | `go_to(target)` |

### GameSelectScreen

Карта (ScrollView + узлы `MapNode`). Конфиг: `start_with_config("menus/….json")`.

Фон — плитки из `background_tiles` (каталог `assets/data/map_tiles.json`). Объекты `{id,x,y,w,h}` стоят вручную: высоту задаёт `h`, ширина на экране берётся из пропорции PNG. Строка id — автоматическая колонка. Тропа: `layout.positions`, если они заданы (карта еды — прежний зигзаг), иначе сбоку от мотива. `map_height_factor`, `trail_color` — в `layout`.

Прогресс: `map.id` + `button.id` → `ProgressService` (`not_started` / `in_progress` / `done`). Заливка узла — тематический `color` из JSON; `done` — зелёный ободок + галочка снизу-справа; следующий незавершённый catalog-enabled узел — invite-волна. Если свобода карты выключена (web/android в Путешествии) — дальние узлы locked (ч/б + замок); `done` снова доступны. Открытая карта и киоск открывают все catalog-enabled узлы. Скролл: с главного меню — `scroll_to(invite)`. После Next флаг `map_return_focus_invite`; рецентр на invite только если `profile.focus_invite_after_complete()`. Back — без сдвига. Resize — пересборка с тем же `scroll_y`. При входе в игру `app.set_progress_context` + `mark_progress_started`; полный проход → `mark_progress_done`.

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

При `new_round() is None` → `go_back()`. Верный ответ → ✓ → enlarge рисунка в карточке → название (увеличение не снимаем) → похвала → следующий раунд. Неверный → ✕ → сразу реакция (`ei` / `valehuš` / `hairahuš`, без названия карточки) → flip к паре выбранного варианта (`counterpart_for_wrong`).

### ExploreScreen

Пары из `ExploreService.get_pairs()`, UI — `FlipCard`. Related type для audio — из `RELATION_MAP`. После всех уникальных флипов — пульсирующая Next, тап или ~3 с, затем `go_back`.

### DragFeedScreen

**3-к-3**: вертикальный column — сверху tray-band кусков, снизу ряд целей; жест сверху вниз. Высота полосы: больше карточек → `DRAG_BAND_MINOR`, меньше → `DRAG_BAND_MAJOR` (еда: мелкий верх из 3; жилище: крупный верх из 2). Геометрия homes/hit — `drag_feed_layout` (playfield-space). Направление — JSON `direction`.

### PairReviewScreen

Финал секции, `get_service(relation_key, "pair_review")`. Режим из JSON:

- `assemble` (еда) — drag еды на животное;
- `settle` (жилище) — жильца перетаскивают в дом, в начале ничего не выделено;
- `memory` (детёныш) — пара карт рубашкой вверх.

Assemble/settle: куски сверху, цели снизу; обе полосы `FINISH_BAND_Y`, слоты через `home_rects_in_band` + тот же card-chrome, что у `DraggableCard` (одинаковый размер карточек). Верное соединение — животное, затем пара, без `hyvin` между ними. Memory: по клику — вторая открытая, затем снова первая. Чужое соединение — только `ei` / `valehuš` / `hairahuš`. Собранная страница говорит ту же похвалу, что match (`hyvin`… / `moločča`); memory после этого ждёт стрелку Next (как explore), остальные режимы перелистывают сами. Back раньше — узел остаётся `in_progress`.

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
- `"pair_review"` → `PairReviewService(..., hides=)`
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

Спорные пары, которые нельзя показывать рядом, — `assets/data/match_hide.json`: списки `[животное, related]` по ключу отношения. Канон туда не входит. Match не кладёт такую пару в варианты. Drag и финал не сажают на одну страницу животных, у которых канон одного спрятан у другого. Explore файл не читает.

## 7. Виджеты (кратко)

| Виджет | Назначение |
|--------|------------|
| `ThemeCarousel` / `ThemeCard` | Главное меню (свайп — см. §8) |
| `MapNode` | Узел на карте игр (AABB + `always_release`) |
| `LabeledImage` | Картинка + подпись, кликабельна |
| `FlipCard` | Двусторонняя карточка explore |
| `UIStyle` | Цвета, шрифты, `fit` / `node_radius` / `nav_side` (без сырых px) |

## 8. Linux touch (не ломать)

Регрессии ноября 2026: «тач уехал в другое окно», свайп меню уводит фокус, карта скроллится тупо — **мышь при этом ок**. Корень не в «больших кнопках» и не в `scroll_timeout`.

### Input bootstrap (`app/bootstrap_input.py`, вызов в `main.py` до `Window`)

| Делать | Не делать |
|--------|-----------|
| `mouse,disable_multitouch` всегда | Возвращать stock `%(name)s = probesysfs` в коде или в советы по `~/.kivy/config.ini` без проверки доступа |
| mtdev **только** если панель `/dev/input/event*` читается (группа `input`) и только по regex панели (не Touchpad) | Форсировать mtdev «для киоска» без прав — Kivy матчит SYNA/тачпад, open падает, тач через SDL ломается |
| Без прав — чистый SDL/X11 | Чинить тач круговым `MapNode.collide_point` или укорачиванием `ScrollView.scroll_timeout` |

Проверка: в логе старта **нет** `ProbeSysfs` / `MTD: Unable to open`, если нет группы `input`. С группой — одна панель, не Touchpad.

На **Cinnamon** жесты DE (`org.cinnamon.gestures`) перехватывают свайпы у **оконного** приложения (workspace / overview). Для проверки на ноутбуке: `gsettings set org.cinnamon.gestures enabled false`. Это не баг ScrollView и не повод резать hit-зоны узлов. Полноэкранный киоск / Android — другой контур.

### Карусель главного меню (`theme_carousel.py` + `ThemeCard`)

- Grab на карусели рядом с `ButtonBehavior` карточки — нужен, иначе свайп по карточке не доходит.
- **`rotate()` только после жеста** (`touch_up` / очередь `_pending_dir`). На `touch_move` — лишь `_mark_swipe`. `rotate()` → `remove_widget`/`add_widget` карточек → grab срывается → WM крадёт ещё зажатый тач (фокус уходит).
- Порог свайпа ≥ `dp(72)`: палец дрожит сильнее мыши; низкий порог даёт ложные свайпы и «клики иногда».
- `ThemeCard.always_release = True`: после grab `Screen` (RelativeLayout) отдаёт `touch_up` в window-coords, local `collide` на up часто промахивается.

### Карта (`MapNode` + ScrollView)

- Hit — **квадратный AABB**; разведение на fullscreen / киоск — `separate_node_positions` в `map_tiles.py`. Круглый `collide_point` снова не вводить (ломает release в ScrollView) — см. ART_GUIDE.
- `MapNode.always_release = True` — палец уезжает вместе со скроллом, tap всё равно должен сработать.
- «Тупой» скролл при живой мыши → сначала input/DE gestures, не размер узлов.
- **Разведение AABB** (`separate_node_positions`): сначала clamp в допустимый прямоугольник, затем пары с пересечением по обеим осям толкать вдоль оси с большим зазором; если эта ось упирается в край карты — вся недостающая щель уходит свободному соседу, иначе fallback на вторую ось. Нельзя `break` сразу после clamp без проверки новых пересечений (иначе верхний узел на fullscreen снова наезжает на следующий — левый зигзаг «крадёт» тапы).
- **Киоск** (`KRL_KIOSK=1`): `game_select_screen` передаёт `margin_left=map_margin_left()` → `KIOSK_SHELL_TAB_PX` (42, как EdgeTab в sibling `krl-kiosk-shell`). AABB узлов не должны заходить под язычок. UI оболочки здесь не дублировать.
- Регрессии: `tests/test_map_node_hit.py` — food/baby/home на оконных и киоск-разрешениях + inset shell.

### Релиз залипших касаний

`release_stuck_touches()` в `go_to` / `go_back` / `go_home` — оставлять: уход с экрана mid-drag не должен замораживать ввод.

## 9. Известные ограничения

См. актуальный список в [`STATUS.md`](STATUS.md). Важное для агентов:

- `AudioService`: paplay/ogg; клипы из MHKK (курс «Miun harpaukšet karielan kieleh») — см. CONTENT_RULES
- Прогресс узлов карты: `maps[map_id][node_id]` в `map_progress.json` (еда/дом/детёныши раздельно); `reset_all` / `reset_map`
- Demo attract: только `KRL_KIOSK` — `DemoController` + `DemoBadge` (тропа food); кнопка на главном; web/android — нет (M1)
- BuildProfile JSON / parental (web/android) / buildozer — не начаты; kiosk admin PIN отклонён (лаунчер) — см. STATUS и BACKLOG. Web-UI локально есть (Vue + FastAPI); выкладка на свой сервер — BACKLOG 3.13
