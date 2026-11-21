# STATUS — состояние проекта

Обновлено: ноябрь 2026. Сверять с кодом в `app/` перед началом задачи.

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
| Kivy desktop запуск | done | `cd app && python main.py` |
| NavigationStack + go_to/go_back | done | |
| BaseScreen + Back/Next | done | |
| Config-driven главное меню | done | карусель тем + `icon_big`/`icon_small` в `menus/main_menu.json` |
| Config-driven меню (карта) | done | три карты; фон — плитки `background_tiles`, тропа сбоку от мотива; узлы — doodle `ui/map_nodes/` без текста |
| Config-driven match (+ reverse) | done | `food_match.json`, `food_match_reverse.json` |
| Entity registry + RELATION_MAP | done | `registry.py`; fail-fast если пул не загружен |
| Paths / asset_path | done | `paths.py` — не от cwd |
| Фабрика `get_service` | done | direction из entity_type/option_type |
| Android mobile / buildozer | todo | план после пилота: [`PLAN_APK.md`](PLAN_APK.md); сборку не начинать |
| Kiosk mode (Android/Linux) | todo | idle timeout, Lock Task, immersive; тот же план |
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

| Механика | Статус | Где |
|----------|--------|-----|
| Свободное исследование (tap / flip) | done | enlarge+name → pause → flip → track → shrink |
| Найди пару (match) | done | pulse + ✓/✕; wrong → flip = пара к выбранному |
| Обратная игра (еда→животное) | done | 3-й узел карты еды; `food_match_reverse.json` |
| Drag and drop (накорми) | done | еда/жилище/детёныш: `food_drag` / `home_drag` / `baby_drag`; одна механика `DragFeedScreen`; похвала без слова ответа; тесты `tests/test_drag_feed_*.py` |
| Игра-завершение категории | done | узел `finish`: еда — drag «собери страницу», жилище — drag жильца в дом, детёныш — «найди своих»; пара звучит целиком; `tests/test_pair_review_service.py` |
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
| Audio playback | done | eats+home+baby из MHKK (0 missing); match: ei/valehuš / hyvin… → слово ответа |
| Прогресс карты (цвета узлов) | done | `ProgressService` → серый/жёлтый/зелёный; пульсация следующего шага; файл `map_progress.json` |
| Автовозврат при бездействии | todo | киоск |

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
- Верно: random `hyvin`/`ka`/`da`/`verno`/`oigie`/`toži`; ошибка: random `ei`/`valehuš`

- В ТЗ упоминаются `mobile.json` / kiosk configs — в репозитории их нет
