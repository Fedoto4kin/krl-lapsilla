# Лексика home / baby — черновик пар (озвучка MHKK)

Обновлено: ноябрь 2026.  
Источники пар: книжки `sources/kto_gde_zhivet.pdf`, `sources/rebenki.pdf` (пары по цвету рамок раскладушки) + озвученный словарь MHKK (`miun-harpaukset` / `lexicon.json`).  
Пары в данных: `entities_home.json`, `entities_baby.json`, расширенный `entities_animals.json`, `relation.json`.  
Картинки и UI-меню темы **ещё не подключены**.

См. также: [`CONTENT_RULES.md`](CONTENT_RULES.md) § «Откуда озвучка», [`RECIPES.md`](RECIPES.md) R3, прецедент `eats` в [`STATUS.md`](STATUS.md).

## Правила отбора

1. Книга + оба слова с `word_clean` **и** speech в MHKK → берём.
2. Оба слова без озвучки → выкидываем.
3. Нет одной стороны → ищем озвученную семантическую альтернативу; нет → выкидываем.
4. Набор книжки **желателен**, не обязателен: дырки можно закрывать ясными парами из MHKK (дети 3+, без путаницы match).
5. `bir’a` и MHKK `bira` — одна лексема (палатализация в записи); в данных игры использовать **`bira`**.
6. Голый **`poiga` не использовать** как отдельную карточку детёныша.
7. Сложения `*poiga`: только если есть **точное** `word_clean` в MHKK со speech (не конструировать).

Проверка сложений `*poiga` в MHKK (нояб. 2026): есть `čibanpoiga` (уже в пуле), `ristipoiga` (крестник — не животное), голый `poiga` (запрещён). Других `животное+poiga` **нет** → добрать +2 пары через `poiga` сейчас нельзя.

Объём: как у `eats` желательны ~10 пар, но **не раздуваем** за счёт дыр. Home — 10; baby — **5** (сколько есть с озвучкой).

---

## HOME — 10 пар (`Ken missä eläy?`)

| id | animal krl | related krl | ru (смысл) | источник | статус |
|----|------------|-------------|------------|----------|--------|
| home_hukka | `hukka` | `nora` | волк — нора | книга | ok |
| home_kukko | `kukko` | `koda` | петух — курятник | книга | ok |
| home_lehma | `lehmä` | `tanhuo` | корова — скотный двор | книга | ok |
| home_cola | `čola` | `čolapačaš` | пчела — улей | книга | ok |
| home_orava | `orava` | `liukku` | белка — дупло | книга→alt | alt: вместо `dupl’a` (нет в MHKK) |
| home_broni | `broni` | `pežo` | ворона — гнездо | книга | ok |
| home_haugi | `haugi` | `jogi` | щука — река | книга | ok |
| home_kazi | `kazi` | `talo` | кошка — дом | книга | ok |
| home_ciba | `čiba` | `liävä` | коза — хлев (мелкий скот) | MHKK | fill |
| home_sorza | `šorža` | `järvi` | утка — озеро | MHKK | fill |

### Выкинуто (home)

| книга | причина |
|-------|---------|
| `muurahane` — `muurahikko` | `muurahikko` нет в MHKK; замены «муравейник» нет |
| `koira` — `koirakoda` | `koirakoda` нет; `koda` уже у петуха |

Пересечение с текущим `entities_animals.json`: `lehmä`, `orava`, `kazi`, `šorža` (+ новые животные для темы).

Обратный match (`home_match_reverse.json`, поле `alternatives`) оставляет в выборе всех животных. Кроме канонической пары засчитываются: `coop` — ещё `hen`; `nest` — `bird`; `burrow` — `mouse`; `house` — `dog`; `yard` и `shed` — `horse`, `sheep`; `lake` — `pike` (канонический дом щуки — река). В прямой игре (`home_match.json`) у `pike` тоже принимается `lake`: показали щуку, ребёнок нажал озеро — верно. В `relation.json` эти связи не пишутся, explore их не спрашивает. Корова и коза остаются разными парами. Утка для реки не принимается.

---

## BABY — 5 пар (`Zvierit da poigazet`)

| id | animal krl | related krl | ru (смысл) | источник | статус |
|----|------------|-------------|------------|----------|--------|
| baby_lehma | `lehmä` | `važa` | корова — телёнок | книга | ok |
| baby_hebone | `hebone` | `varža` | лошадь — жеребёнок | книга | ok |
| baby_lammash | `lammaš` | `bira` | овца — ягнёнок | книга | ok |
| baby_ciba | `čiba` | `čibanpoiga` | коза — козлёнок | MHKK | ok |
| baby_kana | `kana` | `tipa` | курица — цыплёнок | MHKK | fill (`tipane` — синоним, не дублировать) |

### Выкинуто (baby)

| книга | причина |
|-------|---------|
| `koira` — `pendu` | нет озвучки / лексемы щенок |
| `pedra` — `pedranvaža` | сложение нет; `važa` занят коровой |
| `härgä` — `härgävaža` | сложение нет |
| `čiili` — `čiilyt` | нет озвучки ежат |
| `kazi` — `kazinpoiga` | сложения нет; голый `poiga` нельзя |
| `löttö` — `pavarčapiä` | нет; `pavarča` = поварёшка (не подмена) |
| `rebo` — `rebone` | нет |

Не брать как детёныша: `poiga`, `vuonna` (дубль к `bira`), `pikki` (дубль к `varža`), `lähtömä` (тёлка/нетель — слабо для темы «чей детёныш»).

Пересечение с `entities_animals.json`: `lehmä`, `kana`.

---

## На согласование / запись (Новак)

Чтобы расширить baby ближе к 10, нужны **новые** согласованные лексемы + речь в MHKK (или иное утверждённое аудио того же курса), например: щенок, котёнок, лисёнок, ежата, головастик, оленёнок — либо другие пары на выбор контент-ответственного.

Home: alt `liukku` вместо книжного `dupl’a` — считать утверждённым в этом черновике, пока не отменят.

---

## Следующие шаги

1. [x] `entities_home.json` / `entities_baby.json` + `home`/`baby` в `relation.json` + новые animal-id.
2. [x] Картинки по [`ART_GUIDE.md`](ART_GUIDE.md) (`animals/` для новых, `home/`, `baby/`).
3. [x] Импорт аудио: `tools/import_audio_from_mhkk.py` (folders `home`/`baby`).
4. [x] Menu map + match/explore — `home_games_map.json` / `baby_games_map.json` (+ reverse); главное меню ведёт на карты.
5. [x] Картинки новых animals, home и baby.

### id в JSON

| тема | animal id → related id |
|------|------------------------|
| home | wolf→burrow, rooster→coop, cow→yard, bee→hive, squirrel→hollow, crow→nest, pike→river, cat→house, goat→shed, duck→lake |
| baby | cow→calf, horse→foal, sheep→lamb, goat→kid, hen→chick |
