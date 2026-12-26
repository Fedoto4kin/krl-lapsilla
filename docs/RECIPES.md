# Рецепты расширения

Перед работой: [`STATUS.md`](STATUS.md), [`SCHEMAS.md`](SCHEMAS.md), [`ARCHITECTURE.md`](ARCHITECTURE.md).

---

## R1. Новый match-конфиг в существующей теме (еда)

Нужен только JSON (если `relation_key` уже `eats` и сущности есть).

1. Создать `app/configs/games/<id>.json` по схеме game config.
2. В `app/configs/menus/food_games_map.json` добавить узел (нужен стабильный `id` для прогресса):
   ```json
   {
     "id": "match_extra",
     "text": "…",
     "subtext": "…",
     "icon": "ui/map_nodes/food_….png",
     "color": [0.22, 0.54, 0.87, 1],
     "enabled": true,
     "action": "match",
     "config": "games/<id>.json"
   }
   ```
   `color` — тематическая заливка узла; прогресс только для invite-волны.
3. Тропа: на карте еды она в `layout.positions`. На карте со строковыми `background_tiles` тропа садится сама. Сдвинуть рисунок — поля `x`, `y`, `w`, `h` у объекта плитки (доли карты).
4. Запустить приложение, проверить раунды и `go_back`.

Обратная игра (еда → животное): тот же `relation_key`, но `entity_type: "food"`, `option_type: "animal"` — эталон `games/food_match_reverse.json`.

Drag-and-drop: `action: "drag_feed"`. Тот же экран/сервис; направление — `direction` в JSON.  
Еда/детёныш: `related_onto_subject` (3 опции сверху мельче, 2 животных снизу крупнее). Жилище: `subject_onto_related` + `entity_type: home` / `option_type: animal` (2 животных сверху крупнее, 3 дома снизу мельче) — эталон `home_drag.json`.  
Высоты: `DRAG_BAND_MAJOR` / `DRAG_BAND_MINOR` по числу карточек в ряду. Правила: [`PRODUCT_BRIEF.md`](PRODUCT_BRIEF.md) § layout.  
Геометрия/хит: `services/drag_feed_layout.py`; раунды: `DragFeedService`. Похвала без озвучки слова ответа (не как в match).  
Проверка: `python -m unittest tests.test_drag_feed_layout tests.test_drag_feed_service`.

Финал секции (`action: "pair_review"`): один экран, у каждой темы свой `mode`. Еда — `assemble` (drag еды на животное), жилище — `settle` (жильца перетаскивают в дом, без заранее выбранного дома), детёныш — `memory` (рубашкой вверх). Верная пара звучит целиком, чужая — нет. Эталоны: `games/food_finish.json`, `home_finish.json`, `baby_finish.json`. Проверка: `python -m unittest tests.test_pair_review_service`.

---

## R2. Новая сущность в теме «еда»

1. Согласовать `krl` по [`CONTENT_RULES.md`](CONTENT_RULES.md).
2. Добавить мастер PNG в `app/assets/images/animals/` или `food/` и пересобрать web-копии (`.venv/bin/python tools/build_web_assets.py --clean`).
3. Запись в `entities_animals.json` или `entities_food.json`.
4. Связь в `relation.json` (`eats`: id еды).
5. Проверить match и explore.

---

## R3. Подключить тему «жилище» или «детёныш»

`RELATION_MAP` / `ENTITY_FILES` уже знают `home`/`baby`. MainMenu ведёт на stub.

1. Создать `assets/data/entities_home.json` или `entities_baby.json` (схема entities).
2. Положить мастер PNG в `app/assets/images/home/` или `baby/` и обновить web-копии (`tools/build_web_assets.py --clean`).
3. Заполнить `home` / `baby` в `relation.json` (не `null`).
4. Убедиться, что тип есть в `ENTITY_FILES` в [`app/registry.py`](../app/registry.py) (уже есть) — файл подхватится при старте.
5. Создать `configs/menus/home_games_map.json` (или baby) по образцу food map.
6. Создать `configs/games/home_match.json` с `"relation_key": "home"`, `"option_type": "home"`.
7. В `configs/menus/main_menu.json` заменить stub-item на:
   ```json
   {
     "text": "…",
     "action": "menu",
     "config": "menus/home_games_map.json"
   }
   ```
8. Зарегистрировать stub-экраны в `main.py` только если нужны отдельные заглушки для нереализованных мини-игр.

---

## R4. Новый узел explore / stub на карте

**Explore** — в menu JSON:

```json
{
  "text": "Vapaha tutkiččendu",
  "icon": "ui/map_nodes/food_explore.png",
  "enabled": true,
  "action": "explore",
  "entity_type": "animal",
  "relation_key": "eats",
  "color": [0.11, 0.62, 0.46, 1]
}
```

Экран `explore` уже в ScreenManager. Иконка — doodle в `ui/map_nodes/` (см. ART_GUIDE); `text` на карте не рисуется.

**Stub** — нужен экран с именем `target` в `main.py` (`StubScreen(name="…")`), затем:

```json
{
  "text": "…",
  "icon": "ui/map_nodes/food_drag.png",
  "enabled": false,
  "action": "stub",
  "target": "stub_home",
  "color": [0.7, 0.7, 0.7, 1]
}
```

---

## R5. Новая игровая механика (не match/explore)

1. `services/<name>_service.py` — чистая логика без UI.
2. Экспорт в `services/__init__.py`.
3. `screens/game/<name>_screen.py` на базе `BaseScreen`, инициализация через `start_with_config(...)`.
4. В `main.py`: `add_widget(...(name="…"))`.
5. При необходимости — ветка в `get_service` или отдельная фабрика.
6. В menu JSON: новый `action` **или** `"screen": "<name>"` (+ опционально `config`).
7. Документировать action и конфиг в `SCHEMAS.md` + строка в `STATUS.md`.
8. Узел на карте.

Не копировать `MatchGameScreen` целиком «под другое имя» без выноса общей логики.

---

## R6. Правка UI / стилей

- Токены: `widgets/ui_style.py`
- Крупные зоны касания и киоск-UX — из ТЗ (≥60×60 px, минимум текста)
- Фон карты игр: плитки `common/map_tiles/` + порядок `background_tiles` в menu json (каталог `assets/data/map_tiles.json`). Строки id генерация стягивает: солнце и птица сверху, рыба к водоёму, олень и следы к лесу. Доли `{id,x,y,w,h}` не двигаются; размер задаёт `h`, ширина на экране — из пропорции PNG. Референс листа — `docs/art_refs/ui_map_select_game.png`
- Навигационные иконки: `assets/images/ui/back.png`, `next.png`
- Пути ассетов резолвятся через `paths.asset_path` (не зависят от cwd)
- Карточки сущностей: канон `{id}.png`, заглушка `{id}.stub.png` — см. [`ART_GUIDE.md`](ART_GUIDE.md)

---

## R7. Чеклист перед сдачей изменения

- [ ] Навигация только через `go_to` / `go_back`
- [ ] Конфиги валидный JSON (без trailing comma)
- [ ] Все id в `relation.json` существуют в entities
- [ ] Картинки по путям из JSON на месте, web-копии синхронизированы (`tools/build_web_assets.py --check`)
- [ ] Карельские формы не выдуманы
- [ ] `STATUS.md` обновлён, если менялся scope фичи
- [ ] Не закоммичены venv / секреты
