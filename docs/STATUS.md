# STATUS — состояние проекта

Обновлено: сентябрь 2026. Сверять с кодом в `app/` перед началом задачи.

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
| Config-driven меню (карта) | done | `food_games_map.json` |
| Config-driven match | done | `food_match.json` |
| Фабрика `get_service` | done | |
| Android mobile / buildozer | todo | |
| Kiosk mode (Android/Linux) | todo | idle timeout, Lock Task, immersive |
| Parental / admin PIN | todo | |
| Офлайн-проверка целостности ассетов | todo | |

## Темы контента

| Тема | Меню | Данные | Explore | Match |
|------|-------|--------|---------|-------|
| Животное — еда (`eats`) | done | done | done | done |
| Животное — жилище (`home`) | stub | todo | todo | todo |
| Животное — детёныш (`baby`) | stub | todo | todo | todo |

`RELATION_MAP` уже содержит `home`/`baby`, но `entities_home` / `entities_baby` не загружаются; в `relation.json` поля `null`.

## Механики (ТЗ)

| Механика | Статус | Где |
|----------|--------|-----|
| Свободное исследование (tap / flip) | done | enlarge+name → pause → flip → track → shrink |
| Найди пару (match) | done | pulse + ✓/✕; wrong → flip = пара к выбранному (не к заданию) |
| Drag and drop | stub | узел на карте еды, `enabled: false` |
| Обратная игра (еда→животное) | stub | узел disabled |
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
| Audio playback | partial | `AudioService` каркас (no-op); что озвучивать — TBD; файлы подключать в `assets/audio/` |
| Прогресс карты (цвета узлов) | todo | цвет задаётся в JSON статически |
| Автовозврат при бездействии | todo | киоск |

## Документация LLM

| Файл | Назначение |
|------|------------|
| `AGENTS.md` | Вход для агентов |
| `docs/ARCHITECTURE.md` | Актуальная архитектура |
| `docs/SCHEMAS.md` | JSON-контракты |
| `docs/RECIPES.md` | How-to |
| `docs/PRODUCT_BRIEF.md` | Продукт кратко |
| `docs/CONTENT_RULES.md` | Лингвистика |
| `Техническое задание.md` | Полное ТЗ |
| `app/tech-doc.MD` | Указатель → ARCHITECTURE |

## Известные баги / долги кода

- `get_entities` не знает `home`/`baby` — упадёт при match с такими типами
- Match для инверсии (food→animal) не проверен / может требовать доработки фабрики
- В ТЗ упоминаются `mobile.json` / kiosk configs — в репозитории их нет
