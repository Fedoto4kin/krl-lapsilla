# STATUS — состояние проекта

Обновлено: декабрь 2026. Сверять с кодом в `app/` перед началом задачи.  
Порядок работ: [`BACKLOG.md`](BACKLOG.md). Три сборки: там же § «Три сборки» и [`PRODUCT_BRIEF.md`](PRODUCT_BRIEF.md); слои ядро/UI — [`ARCHITECTURE.md`](ARCHITECTURE.md).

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
| BuildProfile (`kiosk` / `web` / `android`) | todo | BACKLOG 2.1; пока env `runtime_settings` (`KRL_KIOSK` и др.) |
| Android (`android` profile) / buildozer | todo | план после пилота: [`PLAN_APK.md`](PLAN_APK.md); сборку не начинать |
| Kiosk (`kiosk` profile, Linux/Android) | partial | idle (0.8); `KRL_KIOSK` → fullscreen + hide cursor; intro с атрибуциями+QR + бейдж 3+ (0.9); exclusive только с `KRL_FULLSCREEN_EXCLUSIVE=1`; Linux multi-app — sibling [`krl-kiosk-shell`](../../krl-kiosk-shell/) |
| Web (`web` profile) / VK / Яндекс | partial | локальный MVP: Vue + FastAPI, три темы и все механики тропы; выкладка на свой сервер и площадки — BACKLOG 3.13 / 3.11–3.12 |
| Parental PIN (web/android) | todo | BACKLOG 2.7 / M3: туда же сброс прогресса и смена режима. Сейчас смена — временная кнопка на главном меню. Киоск: admin PIN **не делаем** — лаунчер `krl-kiosk-shell` (2.6 rejected) |
| Intro (приветствие) | partial | холодный старт → `intro` у всех; футер+QR+3+ и CTA «Коснитесь экрана» только `KRL_KIOSK`; иначе без футера, CTA «Нажмите, чтобы начать» (до `KRL_BUILD`); android-фраза — в docs |
| «Об приложении» / атрибуции в UI | partial | kiosk 0.9: атрибуции+QR на `intro` + бейдж 3+ (`KRL_KIOSK`); канон в `attributions.py`; web/android about — todo; Новак — `SHOW_NOVAK_LINE` pending |
| Офлайн-проверка целостности ассетов | todo | |

## Три сборки (продукт принят; код ещё общий)

Сейчас desktop без `KRL_KIOSK`: после intro выбор «Путешествие» / «Открытая карта»; оба режима пишут прогресс; Путешествие держит темы и узлы по цепочке; Открытая карта открывает всё и подсвечивает следующий рекомендованный узел; idle выкл., курсор видим; холодный старт — intro; робот только при киоске.  
Целевое — [`BACKLOG.md`](BACKLOG.md) § «Три сборки» + M3; next app/web: about + U3 hints → свой сервер → площадки.

| Поведение | Сейчас в коде | **kiosk** | **web** | **android** |
|-----------|---------------|-----------|---------|-------------|
| Холодный старт | всегда `intro` | intro | intro | intro |
| Мышь | разрешена (desktop) | **заблокирована** (hide cursor / touch-first) | **разрешена** (+ touch) | нет (touch) |
| Порядок узлов | киоск свободен; web/android — выбор | свободный | Путешествие: цепочка узлов и тем `food` → `home` → `baby`; Открытая карта: всё catalog-enabled открыто, прогресс пишется, invite на следующем рекомендованном | как web |
| Demo / робот | только при `KRL_KIOSK` (кнопка + controller + badge) | только kiosk (→ скрытый жест) | нет | нет |
| Idle → заставка | только `KRL_KIOSK`: 15 мин → intro + сброс; иначе выкл. | вкл. | нет | нет |
| `go_home` | `attract_home_screen`: kiosk → intro; иначе `main_menu` | intro | `main_menu` | `main_menu` |
| Атрибуции | футер на intro при `KRL_KIOSK` | на intro: текст+QR + 3+ | страница «Об приложении» | страница «Об приложении» |
| Intro CTA | `KRL_KIOSK` → «Коснитесь…»; иначе «Нажмите…» | «Коснитесь экрана» | «Нажмите, чтобы начать» | «Коснитесь, чтобы начать» |
| Прогресс web | local файл | local + idle reset | отдельно на площадке (`yandex:` / `vk:`) | local на устройстве |
| Родительский / админ | нет | нет PIN — лаунчер shell | родительский раздел: сброс прогресса и смена режима | родительский раздел: сброс прогресса и смена режима |
| UI | Kivy | Kivy | Vue локально (Vite + FastAPI) | Kivy |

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
| Найди по звуку | todo | audio playback уже есть (0.1–0.2); механика экрана — BACKLOG 1.6 |
| Сортировка по категориям | todo | BACKLOG 1.7 |
| Что лишнее? | todo | BACKLOG 1.8 |
| 2–3 доп. игры на категорию | todo | BACKLOG 1.9 |

UX после альфы: U1/U1a done; U2 иконки карты (`*_reverse.png` locked: food/home/baby) / U3 hint / U4 визуал — todo ([`BACKLOG.md`](BACKLOG.md)).

## Данные и медиа

| Область | Статус | Заметки |
|---------|--------|---------|
| entities_animals / food | done | eats: 10 животных; всего animals 19 (+ home/baby) |
| entities_home / baby | done | 14 home + 5 baby; [`LEXICON_HOME_BABY.md`](LEXICON_HOME_BABY.md) |
| relation.json | done | eats + home×10 + baby×5; прочие `null` |
| Images animals/food | done | eats-набор и новые animals (wolf…sheep) |
| Images home/baby | done | 14 home + 5 baby |
| Audio playback | done | eats+home+baby из MHKK (0 missing); match: верный — enlarge → слово → похвала; ошибка — сразу ei/valehuš/hairahuš |
| Прогресс карты | done | `ProgressService` по `map.id`; заливка — `color` из JSON; `done` — зелёный rim + ✓; invite-волна; скролл; `map_progress.json`. Progress-bar (ТЗ) — не в UI (BACKLOG 0.6). Киоск — свободная карта. Web/android: Путешествие — цепочка узлов и тем, прогресс пишется; Открытая карта (`overview`) — все узлы открыты, прогресс пишется в отдельный файл `map_progress_overview.json` (`mark_started` / `mark_done`), invite на следующем рекомендованном; переключение режимов и сброс прогресса не затрагивают соседний режим. Выбор в `play_mode.json` рядом с прогрессом; сброс ↻ / «Начать заново» его не трогает. Переключение сейчас — временная кнопка на главном меню; целевое — родительский раздел (2.7) |
| Сброс прогресса | done | `reset_all` / `reset_map`; временная кнопка ↻ на главном меню Kivy. Web: кнопка «Начать заново» на главном меню в обоих режимах; режим не сбрасывается. Киоск не трогаем |
| Demo attract (тема еда) | done | только `KRL_KIOSK`: `DemoController` food-тропа; выход — touch/key; бейдж; кнопка на главном (M1). Без киоска — нет controller/кнопки/бейджа |
| Автовозврат при бездействии | done | киоск: 15 мин тишины → intro и сброс прогресса (`KRL_IDLE_SEC`); робот по таймеру не стартует; web/android — выкл. |

## Документация LLM

| Файл | Назначение |
|------|------------|
| `AGENTS.md` | Вход для агентов |
| `docs/STATUS.md` | Что уже в сборке |
| `docs/BACKLOG.md` | Порядок реализации P0→P3 + три сборки |
| `docs/PLAN_APK.md` | APK после пилота; сборку не начинать |
| `docs/ARCHITECTURE.md` | Актуальная архитектура |
| `docs/SCHEMAS.md` | JSON-контракты |
| `docs/RECIPES.md` | How-to |
| `docs/PRODUCT_BRIEF.md` | Продукт кратко + принятые UX / сборки |
| `docs/CONTENT_RULES.md` | Лингвистика + тексты атрибуций |
| `docs/LEXICON_HOME_BABY.md` | Черновик пар home/baby + gaps MHKK |
| `Техническое задание.md` | Полное ТЗ |
| `app/tech-doc.MD` | Указатель → ARCHITECTURE |

## Известные баги / долги кода

- Озвучка: курс «Miun harpaukšet karielan kieleh» (диктор Ирина Комиссарова) → MHKK `miun-harpaukset` → `tools/import_audio_from_mhkk.py` → `assets/audio/` (см. CONTENT_RULES). Intro: холодный старт у всех; атрибуции на intro только при `KRL_KIOSK`
- Пары eats: утка→`veziheinä`; курица→`šättä` (вместо бабочки/`kukkapölyne`)
- Верно: random `hyvin`/`ka`/`da`/`verno`/`oigie`/`toži`/`moločča`; ошибка: random `ei`/`valehuš`/`hairahuš`
- Продуктовые правила сборок — `app/builds/profile.py` (`KRL_BUILD` или `KRL_KIOSK`). JSON-конфиги сборок ещё нет. Next: about + U3 hints; web — выкладка локальной страницы на свой сервер, потом площадки
