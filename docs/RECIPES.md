# Рецепты расширения

Перед работой: [`STATUS.md`](STATUS.md), [`SCHEMAS.md`](SCHEMAS.md), [`ARCHITECTURE.md`](ARCHITECTURE.md).

---

## R1. Новый match-конфиг в существующей теме (еда)

Нужен только JSON (если `relation_key` уже `eats` и сущности есть).

1. Создать `app/configs/games/<id>.json` по схеме game config.
2. В `app/configs/menus/food_games_map.json` добавить узел:
   ```json
   {
     "text": "…",
     "subtext": "…",
     "color": [0.22, 0.54, 0.87, 1],
     "enabled": true,
     "action": "game",
     "config": "games/<id>.json"
   }
   ```
3. Убедиться, что число узлов ≤ 5 или расширить `ZIGZAG`.
4. Запустить приложение, проверить раунды и `go_back`.

Обратная игра (еда → животное): тот же `relation_key`, но `entity_type: "food"`, `option_type: "animal"` — **после** того как `MatchService` и `get_entities` корректно поддерживают такой режим (сейчас match берёт варианты из *related* entities через RELATION_MAP; для инверсии может понадобиться доработка сервиса/фабрики).

---

## R2. Новая сущность в теме «еда»

1. Согласовать `krl` по [`CONTENT_RULES.md`](CONTENT_RULES.md).
2. Добавить PNG в `assets/images/animals/` или `food/`.
3. Запись в `entities_animals.json` или `entities_food.json`.
4. Связь в `relation.json` (`eats`: id еды).
5. Проверить match и explore.

---

## R3. Подключить тему «жилище» или «детёныш»

Сейчас MainMenu ведёт на stub; `RELATION_MAP` уже знает `home`/`baby`, но данные не загружены.

1. Создать `assets/data/entities_home.json` или `entities_baby.json` (схема entities).
2. Положить картинки в `assets/images/home/` или `baby/`.
3. Заполнить `home` / `baby` в `relation.json` (не `null`).
4. В `main.py` → `build()`:
   ```python
   self.entities_home = load_json("entities_home.json")  # или baby
   ```
5. В `get_entities` добавить `"home"` / `"baby"`.
6. Создать `configs/menus/home_games_map.json` (или baby) по образцу food map.
7. Создать `configs/games/home_match.json` с `"relation_key": "home"`, `"option_type": "home"`.
8. В `MainMenuScreen` заменить stub на:
   ```python
   self._open_menu("menus/home_games_map.json")
   ```
9. Зарегистрировать stub-экраны только если ещё нужны отдельные заглушки для нереализованных мини-игр.

---

## R4. Новый узел explore / stub на карте

**Explore** — в menu JSON:

```json
{
  "text": "Vapaha tutkiččendu",
  "enabled": true,
  "action": "explore",
  "entity_type": "animal",
  "relation_key": "eats",
  "color": [0.11, 0.62, 0.46, 1]
}
```

Экран `explore` уже в ScreenManager.

**Stub** — нужен экран с именем `target` в `main.py` (`StubScreen(name="…")`), затем:

```json
{
  "text": "…",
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
6. В `GameSelectScreen._handle_action` — новый `action` (например `"sort"`).
7. Документировать action и конфиг в `SCHEMAS.md` + строка в `STATUS.md`.
8. Узел на карте с новым `action`.

Не копировать `MatchGameScreen` целиком «под другое имя» без выноса общей логики.

---

## R6. Правка UI / стилей

- Токены: `widgets/ui_style.py`
- Крупные зоны касания и киоск-UX — из ТЗ (≥60×60 px, минимум текста)
- Фоновые картинки: `assets/images/background.png`, `common/select_game_background.png`
- Навигационные иконки: `assets/images/ui/back.png`, `next.png`

---

## R7. Чеклист перед сдачей изменения

- [ ] Навигация только через `go_to` / `go_back`
- [ ] Конфиги валидный JSON (без trailing comma)
- [ ] Все id в `relation.json` существуют в entities
- [ ] Картинки по путям из JSON на месте
- [ ] Карельские формы не выдуманы
- [ ] `STATUS.md` обновлён, если менялся scope фичи
- [ ] Не закоммичены venv / секреты
