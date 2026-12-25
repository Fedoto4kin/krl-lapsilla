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

Объём: как у `eats` желательны ~10 пар, но **не раздуваем** за счёт дыр. Home — 14 (`nora` снята; плюс `merluuga`, `mua`, `piha`, `meččä`, `peldo`); baby — **5** (сколько есть с озвучкой).

---

## HOME — 10 пар (`Ken missä eläy?`)

| id | animal krl | related krl | ru (смысл) | источник | статус |
|----|------------|-------------|------------|----------|--------|
| home_hukka | `hukka` | `nora` | волк — нора | книга | снято: нора слишком похожа на берлогу и кротовую кучку |
| home_kukko | `kukko` | `koda` | петух — курятник | книга | ok |
| home_lehma | `lehmä` | `tanhuo` | корова — скотный двор | книга | ok |
| home_cola | `čola` | `čolapačaš` | пчела — улей | книга | ok |
| home_orava | `orava` | `liukku` | белка — дупло | книга→alt | alt: вместо `dupl’a` (нет в MHKK) |
| home_broni | `broni` | `pežo` | ворона — гнездо | книга | ok |
| home_haugi | `haugi` | `jogi` | щука — река | книга | ok |
| home_kazi | `kazi` | `talo` | кошка — дом | книга | ok |
| home_ciba | `čiba` | `liävä` | коза — хлев (мелкий скот) | MHKK | fill |
| home_sorza | `šorža` | `järvi` | утка — озеро | MHKK | fill |
| home_kondie | `kondie` | `merluuga` | медведь — берлога | MHKK | fill |
| home_muakondie | `muakondie` | `mua` | крот — земля (рыхлая кучка без входа, немного растений) | MHKK | fill |
| home_koira | `koira` | `piha` | собака — двор (у дома, не скотный) | MHKK | fill |
| home_hirvi | `hirvi` | `meččä` | лось — лес | MHKK | fill |
| home_hiiri | `hiiri` | `peldo` | мышь — поле (пашня) | MHKK | fill |

### Выкинуто (home)

| книга | причина |
|-------|---------|
| `muurahane` — `muurahikko` | `muurahikko` нет в MHKK; замены «муравейник» нет |
| `koira` — `koirakoda` | `koirakoda` нет; `koda` уже у петуха |
| `hukka` — `nora` | карточка норы снята: визуально совпадает с берлогой и землёй |

Пересечение с текущим `entities_animals.json`: `lehmä`, `orava`, `kazi`, `šorža` (+ новые животные для темы).

Неоднозначные карточки не показываются в выборе. Список пар — `app/assets/data/match_hide.json`, одна строка `[животное, related]` на оба направления. Канон в `relation.json` и explore не меняются. Сейчас там и прежние пары (щука—озеро, курица—курятник, курица—зерно и жук, птица—гнездо, собака—дом, лошадь и овца—двор и хлев), и спорные: утка—река и гнездо, корова—хлев, коза—двор, птица—дупло и червь, медведь—гриб, крот—червь, петух—червь, мышь—дом и орех, собака—двор, лошадь, овца и коза—трава, утка—зерно, белка—зерно и гриб, петух—цыплёнок. Карточка `nora` из пула убрана. Для новых жилищ скрыты: с `piha` — корова, коза, лошадь, овца, курица и петух; с `meččä` — волк, медведь, белка, птица, ворона и мышь; с `peldo` — птица, ворона, кошка и крот. Остальной скот на поле остаётся неверным ответом.

---

## BABY — 5 пар (`Kenen poiga on?`)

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
| home | rooster→coop, cow→yard, bee→hive, squirrel→hollow, crow→nest, pike→river, cat→house, goat→shed, duck→lake, bear→den, mole→earth, dog→courtyard, moose→forest, mouse→field |
| baby | cow→calf, horse→foal, sheep→lamb, goat→kid, hen→chick |
