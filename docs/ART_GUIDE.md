# ART_GUIDE — визуальный канон

Единый художественный гайд для **AI-генерации** и пост-обработки ассетов приложения **Karielan keildä lapšilla**.

Аудитория: дети от ~3 лет и взрослые в группе; приоритет — **музейный киоск** (читаемость с 1–2 м).

Книжка-раскладушка серии — **идейный и лексический** источник, не визуальный эталон. Лексика: [`CONTENT_RULES.md`](CONTENT_RULES.md). Референсы: [`art_refs/`](art_refs/).

---

## Два слоя стиля

| Слой | Стиль | Где |
|------|--------|-----|
| **UI / карта** | Детский hand-drawn **line-art** (тонкая чёрная линия, светлый холст) | фон карты игр, nav-иконки, мотивы декора |
| **Карточки сущностей** | Схематичная **акварель** для детей, один объект, прозрачный фон | `animals/`, `food/`, `home/`, `baby/` |

Они сосуществуют: карта остаётся «нарисованной картой», на ней лежат frosted-кнопки и акварельные картинки на карточках игр. Не смешивать фотореализм карточек с line-art UI и наоборот.

Файлы `*.stub.png` — временные заглушки (не канон). Без `.stub` — принятый акварельный канон. Сейчас **все** карточки `animals/` и `food/` — канон `{id}.png` (пилоты также в [`art_refs/card_pilot_*.png`](art_refs/)).

Эталоны стиля серии: `art_refs/card_pilot_cat.png`, `card_pilot_milk_bowl.png`.

---

## UI / карта

### Эталон

- Фон карты: [`art_refs/ui_map_select_game.png`](art_refs/ui_map_select_game.png) (= рантайм `assets/images/common/select_game_background.png`)
- Nav: [`art_refs/ui_nav_back.png`](art_refs/ui_nav_back.png), [`art_refs/ui_nav_next.png`](art_refs/ui_nav_next.png)
- Код: frosted + ink в [`app/widgets/ui_style.py`](../app/widgets/ui_style.py), wobble-рамка `_sketch_round_rect` в `menu_button.py`

### Line-art фон

- Тонкая **равномерная** чёрная линия на белом/очень светлом холсте
- Мотивы **разрежены**, без сплошной сцены: солнце, птица, ёлки на холме, холм+вода, олень, следы, рыба (как на select_game)
- Без заливки, теней, градиентов, текстуры бумаги на самом line-art слое
- Не плотный орнамент / wallpaper — воздух между элементами обязателен

### Frosted-кнопки и текст

- Заливка: белая полупрозрачная (`BUTTON_BG` ≈ rgba 255,255,255,0.82)
- Ободок: тёмный ink (`BORDER_COLOR` ≈ rgba 20,20,26,1), ширина ~3 dp, лёгкий hand-drawn wobble
- Акварельные «чернила» заголовков (`MENU_INK_COLORS`):

| Имя | RGB (0–1) | Ориентир |
|-----|-----------|----------|
| teal wash | `(0.12, 0.52, 0.48)` | бирюзово-зелёный |
| ultramarine | `(0.20, 0.42, 0.78)` | синий |
| warm sienna | `(0.78, 0.38, 0.22)` | тёплый терракот |

### Nav-иконки

- Толстый doodle-контур, центр прозрачный
- Детский sketch, не идеальная геометрия
- PNG RGBA

### Do / Don't (UI)

**Do**

- Простые пиктограммы, крупные hit-зоны (≥60×60)
- Сохранять язык select_game для новых фоновых мотивов
- Новые иконки — в doodle / line-art, согласованном с back/next

**Don't**

- Фотореализм, 3D, глянец, неон, «AI plastic»
- Плотный заполненный фон карты
- Новые иконки в стиле UI-kit game-icons (см. legacy ниже)

### Legacy

`yes.png` / `no.png` — game-icons (CC BY 3.0), атрибуция в `assets/images/ui/ATTRIBUTION_game_icons.txt`. Оставляем до отдельной перерисовки; **новый канон для будущих иконок — doodle/line-art**, не game-icons.

---

## Карточки сущностей

### Цель

Один узнаваемый объект (животное / еда / жилище / детёныш), который ребёнок считывает мгновенно. Стиль: **рисунок → акварель → минимум деталей → схематично → для детей**.

### Обязательно

- **Прозрачный фон** (PNG RGBA, alpha = 0 вне силуэта)
- Чёткая граница целевого предмета (силуэт читается без фона)
- Лёгкий контур + мягкие акварельные заливки; мало внутренних деталей
- Один субъект по центру; поля ~8–12% от края кадра
- Без обрезки лап/рогов/шляпки гриба

### Запрещено

- Фон: чёрный, белый «короб», градиент, бумага, сцена на весь кадр
- Ком земли / грунт / корни-куча под объектом (часто появляется у AI — вырезать)
- Тень-площадка, рамки, бейджи, текст на картинке
- Фотореализм шерсти, ботаническая энциклопедия, «AI plastic»
- Лишние персонажи / окружение «для красоты»

### Допустимые исключения (по приёмке)

| Случай | Как |
|--------|-----|
| `water_grass` | Узкий талом **вертикально** (растёт вверх) + мягкое голубое пятно воды **не до краёв** кадра |
| `honey` | Горшок + соты спереди как одна композиция |
| `grain` | Колосок/метёлка + 3–4 отдельных зерна (зёрна заметно мельче колоса) |
| `mushroom` | Можно взять **форму** из книжки (`sources/images/`), стилизовать под гайд; без грунта и листвы |
| `grass` | **Разнотравье** (наземное), не водоросли; стилизация важнее детализации |
| `bug` | Нейтральный съедобный жук (не божья коровка); вид сверху допустим |

Книжка — референс **формы/вида** объекта при необходимости; визуальный канон всё равно этот гайд.

### Уроки генерации

1. Держать **одинаковую фактуру** акварели в серии (сравнивать с cat/milk).
2. После генерации: **flood-fill альфы с углов** (не порог по белому — иначе пропадает молоко/белое).
3. Убирать комья земли под ногами/стеблями пост-обработкой или перегенерацией.
4. Не путать `grass` (луг) и `water_grass` (водоросль в воде).
5. Для жука не подставлять ladybug; сверять с исходным силуэтом из `sources/`, если есть.
6. Одобренные пилоты копировать в `docs/art_refs/card_pilot_{id}.png`.

### Do / Don't (карточки)

**Do** — 3–5 цветовых пятен, простой профиль / сверху / ¾, дружелюбно, силуэт читается в мелком превью (~200 px на карточке).

**Don't** — микротекстура, сложный свет, коллаж, водяные знаки, JPEG-артефакты на альфе, широкие «ботанические» листья там, где нужны узкие травинки; тонкие 1px-усы и волоски (в мелком превью — лесенка; либо толще/мягче штрих, либо без микродеталей).

---

## Техтребования к файлам

| Параметр | Значение |
|----------|----------|
| Формат | PNG, RGBA |
| Размер | ориентир **~1024 px** по длинной стороне |
| Пути | `assets/images/animals/`, `food/`, `home/`, `baby/`, `common/`, `ui/` |
| Ссылка в JSON | путь относительно `app/` (см. метки ниже) |

### Метки имён (что менять)

| Имя файла | Смысл |
|-----------|--------|
| `{id}.png` | **Канон** по этому гайду — не заменять без новой приёмки |
| `{id}.stub.png` | **Заглушка** — подлежит замене на акварельный канон |

После приёмки: положить файл как `{id}.png`, удалить/не оставлять `.stub.png`, в `entities_*.json` обновить `"image"` на путь без `.stub`.

Сторонние иконки — атрибуция рядом с ассетом (как `ATTRIBUTION_game_icons.txt`).

Рантайм-файлы в `app/assets/` **не переименовывать** без правки JSON. Копии для гайда живут только в `docs/art_refs/`.

---

## Промпты для генерации (EN)

Подставлять `{subject}` (например `a brown bear`, `a milk jug`, `a bird nest`, `a bear cub`). После генерации — вырезать фон до чистой альфы, проверить силуэт.

### Карточка — base

```
Children's book prop illustration of {subject}, simple schematic watercolor,
soft ink outline, minimal details, friendly and clear silhouette,
single object centered, transparent background, no scene, no ground,
no shadow under object, no text, no frame, high readability for toddlers
```

### Negative (карточки)

```
photorealistic, 3d render, glossy, detailed fur, complex texture,
busy background, white background, black background, gradient backdrop,
grass, dirt, foliage scene, drop shadow under object, multiple objects,
frame, border, watermark, logo, text, letters, collage, clutter
```

### Варианты subject-класса

| Класс | Добавка к base |
|-------|----------------|
| animal | `cute animal character, simple body shapes, few facial features` |
| food | `single food item or simple dish, clear shape, no table setting` |
| location / home | `simple dwelling or nest as one object, no landscape panorama` |
| baby | `young animal cub/chick, clearly a baby of the species, one creature` |
| grass (луг) | `terrestrial meadow mixed herbs, stylized, few details, narrow blades, NOT seaweed, NO water wash, NO dirt` |
| water_grass | `upright aquatic algae thallus growing vertically, soft blue water oval behind NOT reaching edges` |
| grain | `one stylized wheat/rye ear plus 3-4 separate grains much smaller than the ear` |
| bug | `neutral edible beetle top-down or side, warm orange-tan, NOT ladybug, NOT red with black spots` |
| honey | `honey pot with honeycomb piece in front as one composition` |
| mushroom | `book-like honey mushrooms cluster stylized, no dirt no leaves` |

### UI line-art мотив / иконка

```
Minimalist children's hand-drawn line icon of {motif}, thin uniform black
ink on white, doodle sketch, schematic, sparse, no fill, no shading,
no color, transparent or pure white background
```

Negative UI: `watercolor wash, photorealistic, thick shading, dense pattern, UI kit glyph, game-icons style`.

---

## Чеклист приёмки

Перед заменой файла в `app/assets/`:

1. [ ] PNG RGBA; снаружи силуэта alpha = 0 (flood-fill с углов)
2. [ ] Целевой объект / согласованная композиция читается в мелком превью
3. [ ] Нет комка земли / полной водной сцены до краёв / тени-площадки / рамки / текста
4. [ ] Стиль и фактура согласованы с cat/milk; схематичная акварель
5. [ ] Поля ~8–12%, объект не обрезан
6. [ ] Длинная сторона ~1024 px
7. [ ] Имя `{id}.png` (без `.stub`) и путь в `entities_*.json`
8. [ ] Старый `{id}.stub.png` убран; копия в `art_refs/card_pilot_{id}.png`
9. [ ] Для исключений (`water_grass`, `grain`, …) — сверка с таблицей выше
10. [ ] При новом стороннем источнике — атрибуция

---

## Связанные документы

- [`PRODUCT_BRIEF.md`](PRODUCT_BRIEF.md) — продукт
- [`CONTENT_RULES.md`](CONTENT_RULES.md) — лексика и аудио
- [`BACKLOG.md`](BACKLOG.md) §3.9 — внедрение стиля в ассеты
- [`RECIPES.md`](RECIPES.md) — куда класть картинки при расширении контента

