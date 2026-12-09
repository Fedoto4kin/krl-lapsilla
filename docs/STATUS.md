# STATUS — состояние проекта

Обновлено: декабрь 2026. Сверять с кодом в `app/` перед началом задачи.

## Легенда

| Статус | Значение |
|--------|----------|
| done | Работает в текущей сборке |
| partial | Есть код/данные, но неполно |
| stub | Заглушка UI / disabled на карте |
| todo | Не начато |

## Платформа и каркас

| Область | Статус | Заметки |
|---------|--------|---------|
| Kivy desktop запуск | done | `cd app && python main.py`; Linux touch: `bootstrap_input.py` — mtdev на панель только если `/dev/input` читаем (группа `input`); иначе SDL. На Cinnamon жесты DE перехватывают свайпы в окне — для проверки: `gsettings set org.cinnamon.gestures enabled false` |
| NavigationStack + go_to/go_back | done | |
| BaseScreen + Back/Next | done | |
| Config-driven главное меню | done | карусель тем + пары entity-иконок `icon_big`/`icon_small` в `menus/main_menu.json` (принято; doodle-темы не планируем) |
| Config-driven меню (карта) | done | три карты; фон — плитки `background_tiles`, тропа сбоку от мотива; узлы — doodle `ui/map_nodes/` без текста |
| Config-driven match (+ reverse) | done | `food_match.json`, `food_match_reverse.json` |
| Entity registry + RELATION_MAP | done | `registry.py`; fail-fast если пул не загружен |
| Paths / asset_path | done | `paths.py` — не от cwd |
| Фабрика `get_service` | done | direction из entity_type/option_type |
| Android mobile / buildozer | todo | план после пилота: [`PLAN_APK.md`](PLAN_APK.md); сборку не начинать |
| Kiosk mode (Android/Linux) | partial | idle (0.8); `KRL_KIOSK` → desktop fullscreen (`auto` / SDL FULLSCREEN_DESKTOP, как Qt showFullScreen в voices) + hide cursor; exclusive только с `KRL_FULLSCREEN_EXCLUSIVE=1`; Linux multi-app UI — sibling [`krl-kiosk-shell`](../../krl-kiosk-shell/); Lock Task / Android immersive — позже; [`PLAN_APK.md`](PLAN_APK.md) |
| Parental / admin PIN | todo | |
| Офлайн-проверка целостности ассетов | todo | |

## Темы контента

| Тема | Меню | Данные | Explore | Match |
|------|-------|--------|---------|-------|
| Животное — еда (`eats`) | done | done | done | done (+ reverse + drag) |
| Животное — жилище (`home`) | done | done | done | done (+ reverse + drag) |
| Животное — детёныш (`baby`) | done | done | done | done (+ reverse + drag; 5 пар) |

Карты: `home_games_map.json`, `baby_games_map.json`. Лексика: [`LEXICON_HOME_BABY.md`](LEXICON_HOME_BABY.md). Картинки новых animals, home и baby — акварельные карточки по ART_GUIDE.

## Механики (ТЗ)

Доменные имена: [`PRODUCT_BRIEF.md`](PRODUCT_BRIEF.md) § «Доменный язык игр».

| Домен | Механика | Статус | Где |
|-------|----------|--------|-----|
| **карточки** | Свободное исследование (tap / flip) | done | enlarge+name → pause → flip → track → shrink |
| **3-к-1** | Найди пару (match, forward) | done | ✓ → enlarge рисунка → слово (enlarge держим) → похвала; без park; wrong → ✕ + flip к паре |
| **3-к-2** | Обратная игра (пара→животное) | done | тот же UX, что 3-к-1; `*_match_reverse.json` |
| **3-к-3** | Drag and drop | done | `DragFeedScreen`; сверху↓вниз; ряд из 3 — `DRAG_BAND_MINOR`, из 2 — `MAJOR`. **еда/детёныш**: `related_onto_subject`. **жилище**: `subject_onto_related`. Похвала без слова ответа; тесты `tests/test_drag_feed_*.py` |
| **карточки-память** | Финал `memory` (детёныш) | done | узел `finish`, `mode: "memory"`; «найди своих»; `tests/test_pair_review_service.py` |
| *(finish)* | Финал `assemble` / `settle` | done | `pair_review`: еда — «собери страницу», жилище — жилец в дом; сверху↓вниз; обе полосы `FINISH_BAND_Y` + одинаковый card size; пара звучит целиком |
| Найди по звуку | todo | нужен audio playback |
| Сортировка по категориям | todo | |
| Что лишнее? | todo | |
| 2–3 доп. игры на категорию | todo | |

## Данные и медиа

| Область | Статус | Заметки |
|---------|--------|---------|
| entities_animals / food | done | eats: 10 животных; всего animals 19 (+ home/baby) |
| entities_home / baby | done | 14 home + 5 baby; [`LEXICON_HOME_BABY.md`](LEXICON_HOME_BABY.md) |
| relation.json | done | eats + home×10 + baby×5; прочие `null` |
| Images animals/food | done | eats-набор и новые animals (wolf…sheep) |
| Images home/baby | done | 14 home + 5 baby |
| Audio playback | done | eats+home+baby из MHKK (0 missing); match: верный — enlarge → слово → похвала; ошибка — сразу ei/valehuš/hairahuš |
| Прогресс карты | done | `ProgressService` по `map.id`; заливка — `color` из JSON; `done` — зелёный rim + ✓ снизу-справа; invite-волна; скролл: с меню → invite, из игры → тот же `scroll_y`; `map_progress.json`. Progress-bar (ТЗ) — не в UI; гипотеза на бету (BACKLOG 0.6) |
| Сброс прогресса | done | `reset_all` / `reset_map`; временная кнопка ↻ на главном меню |
| Demo attract (тема еда) | done | `DemoController` проходит food-тропу; выход — любой touch/key; бейдж робота; кнопка на главном меню (позже → скрытый жест) |
| Автовозврат при бездействии | done | киоск: `KRL_IDLE=1` + опц. `KRL_IDLE_MENU_SEC`/`KRL_IDLE_GAME_SEC` (`runtime_settings`); app/mobile — выкл. по умолчанию; `IdleService` |

## Документация LLM

| Файл | Назначение |
|------|------------|
| `AGENTS.md` | Вход для агентов |
| `docs/STATUS.md` | Что уже в сборке |
| `docs/BACKLOG.md` | Порядок реализации P0→P3 |
| `docs/PLAN_APK.md` | APK после пилота; сборку не начинать |
| `docs/ARCHITECTURE.md` | Актуальная архитектура |
| `docs/SCHEMAS.md` | JSON-контракты |
| `docs/RECIPES.md` | How-to |
| `docs/PRODUCT_BRIEF.md` | Продукт кратко |
| `docs/CONTENT_RULES.md` | Лингвистика |
| `docs/LEXICON_HOME_BABY.md` | Черновик пар home/baby + gaps MHKK |
| `Техническое задание.md` | Полное ТЗ |
| `app/tech-doc.MD` | Указатель → ARCHITECTURE |

## Известные баги / долги кода

- Озвучка: курс «Miun harpaukšet karielan kieleh» → MHKK `miun-harpaukset` → `tools/import_audio_from_mhkk.py` → `assets/audio/` (см. CONTENT_RULES)
- Пары eats: утка→`veziheinä`; курица→`šättä` (вместо бабочки/`kukkapölyne`)
- Верно: random `hyvin`/`ka`/`da`/`verno`/`oigie`/`toži`/`moločča`; ошибка: random `ei`/`valehuš`/`hairahuš`

- В ТЗ упоминаются `mobile.json` / kiosk configs — в репозитории их нет
