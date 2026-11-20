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
| Config-driven главное меню | done | `menus/main_menu.json` |
| Config-driven меню (карта) | done | `food_games_map.json` + `layout` |
| Config-driven match (+ reverse) | done | `food_match.json`, `food_match_reverse.json` |
| Entity registry + RELATION_MAP | done | `registry.py`; fail-fast если пул не загружен |
| Paths / asset_path | done | `paths.py` — не от cwd |
| Фабрика `get_service` | done | direction из entity_type/option_type |
| Android mobile / buildozer | todo | |
| Kiosk mode (Android/Linux) | todo | idle timeout, Lock Task, immersive |
| Parental / admin PIN | todo | |
| Офлайн-проверка целостности ассетов | todo | |

## Темы контента

| Тема | Меню | Данные | Explore | Match |
|------|-------|--------|---------|-------|
| Животное — еда (`eats`) | done | done | done | done (+ reverse конфиг, узел disabled) |
| Животное — жилище (`home`) | stub | todo | todo | todo |
| Животное — детёныш (`baby`) | stub | todo | todo | todo |

`RELATION_MAP` / `ENTITY_FILES` содержат `home`/`baby`; файлов entities нет → `get_service` бросает `ValueError`. В `relation.json` поля `null`.

## Механики (ТЗ)

| Механика | Статус | Где |
|----------|--------|-----|
| Свободное исследование (tap / flip) | done | enlarge+name → pause → flip → track → shrink |
| Найди пару (match) | done | pulse + ✓/✕; wrong → flip = пара к выбранному |
| Обратная игра (еда→животное) | partial | сервис+JSON готовы; узел на карте `enabled: false` |
| Drag and drop | stub | узел на карте еды, `enabled: false` |
| Игра-завершение категории | stub | узел disabled |
| Найди по звуку | todo | нужен audio playback |
| Сортировка по категориям | todo | |
| Что лишнее? | todo | |
| 2–3 доп. игры на категорию | todo | |

## Данные и медиа

| Область | Статус | Заметки |
|---------|--------|---------|
| entities_animals / food | done | 10 животных, 10 видов еды |
| relation.json (eats) | done | home/baby = null |
| Images animals/food | done | |
| Images home/baby | todo | каталоги пустые |
| Audio playback | done | paplay + ogg; все 10 пар eats озвучены; bone=`luu`; match: ошибка→только ei/valehuš; верно→hyvin/ka/da/verno/oigie/toži → затем слово ответа |
| Прогресс карты (цвета узлов) | todo | цвет задаётся в JSON статически |
| Автовозврат при бездействии | todo | киоск |

## Документация LLM

| Файл | Назначение |
|------|------------|
| `AGENTS.md` | Вход для агентов |
| `docs/STATUS.md` | Что уже в сборке |
| `docs/BACKLOG.md` | Порядок реализации P0→P3 |
| `docs/ARCHITECTURE.md` | Актуальная архитектура |
| `docs/SCHEMAS.md` | JSON-контракты |
| `docs/RECIPES.md` | How-to |
| `docs/PRODUCT_BRIEF.md` | Продукт кратко |
| `docs/CONTENT_RULES.md` | Лингвистика |
| `Техническое задание.md` | Полное ТЗ |
| `app/tech-doc.MD` | Указатель → ARCHITECTURE |

## Известные баги / долги кода

- Контент home/baby ещё не создан (лексика + картинки + relation)
- Озвучка: курс «Miun harpaukšet karielan kieleh» → MHKK `miun-harpaukset` → `tools/import_audio_from_mhkk.py` → `assets/audio/` (см. CONTENT_RULES)
- Пары eats: утка→`veziheinä`; курица→`šättä` (вместо бабочки/`kukkapölyne`)
- Верно: random `hyvin`/`ka`/`da`/`verno`/`oigie`/`toži`; ошибка: random `ei`/`valehuš`

- В ТЗ упоминаются `mobile.json` / kiosk configs — в репозитории их нет
