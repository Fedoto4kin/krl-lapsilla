# Правила языкового контента

## Диалект

Только **тверской** диалект карельского языка (не литературный карельский / ливвиковский произвольно).

## Источники истины

1. Серия книжек-раскладушек **«Карельский язык – детям»** (П.Д. Егорова / Т.П. Жильцова) — **идея вдохновлена** серией; лексическая база для тем (не визуальный эталон приложения; картинки — [`ART_GUIDE.md`](ART_GUIDE.md)).
2. Лексика и игровые реплики — согласование с д. фил. н. **Новак И. П.** (КарНЦ РАН), носитель тверского диалекта: **pending** (строка канона в `services/attributions.py`, в UI киоска пока скрыта).
3. Аудио — см. раздел **«Откуда озвучка»** ниже.

## Откуда озвучка

Единственный источник речи в приложении — записи курса  
**«Miun harpaukšet karielan kieleh»** (сайт [karielankieleh.ru](https://karielankieleh.ru/)); диктор **Ирина Комиссарова** — носитель тверского диалекта карельского языка.

| Что | Где |
|-----|-----|
| Курс / контент | «Miun harpaukšet karielan kieleh» |
| Техническая копия лексикона и mp3 | репозиторий **MHKK** `miun-harpaukset` (типичный путь на машине разработки: `/home/tolli/Projects/KRL/karielankieleh/miun-harpaukset`) |
| Fixture слов + привязка к speech | `miun-harpaukset/app/lexicon/fixtures/lexicon.json` (`word_clean` ↔ файл речи) |
| Сырые клипы | `miun-harpaukset/app/media/…` (часто `.mp3`) |
| Импорт в игру | `tools/import_audio_from_mhkk.py` — точное совпадение `krl` / phrase id с `word_clean`, перекодировка **mp3→ogg** |
| Клипы в сборке | `app/assets/audio/{animals,food,phrases}/<id>.ogg` |
| Playback | `AudioService` (paplay/ffplay + ogg), не TTS |

Правила импорта:

- Берём только слово с **точным** `word_clean` из MHKK; ничего не синтезируем и не подменяем «похожим» клипом.
- Если в MHKK нет речи для `krl` сущности — файл не появляется; UI: mute / исключение из match (см. ниже).
- Фразы обратной связи (`hyvin`, `ka`, `da`, `verno`, `oigie`, `toži`, `moločča`, `ei`, `valehuš`, `hairahuš`, …) — те же правила, список в таблице ниже.

## Запреты для LLM и разработчиков

- **Не выдумывать** карельские словоформы (`krl`), транскрипции и произношение.
- **Не подставлять** слова из других диалектов или финского «на слух».
- **Не генерировать** аудио TTS вместо согласованных материалов курса (если нет отдельного решения владельцев контента).
- **Не подставлять** близкие лексемы вместо отсутствующего клипа (напр. `sliiva` вместо `liiva`) без явного согласования.
- При отсутствии слова в данных — оставить `null` / stub / не добавлять сущность, а не импровизировать.

## Как добавлять лексику

1. Взять форму из согласованного списка / у контент-ответственного.
2. Записать в `entities_*.json`: `krl`, `ru`, `image`.
3. Связать в `relation.json`.
4. Озвучка: только импорт из MHKK в `assets/audio/<folder>/<entity_id>.ogg` (folders: animals, food, home, baby, phrases). Не класть произвольные записи и не генерировать TTS.

Темы **home / baby**: утверждённый черновик пар и gaps — [`LEXICON_HOME_BABY.md`](LEXICON_HOME_BABY.md). Не подставлять голый `poiga` как карточку детёныша; сложения `*poiga` — только при точном `word_clean` в MHKK.

## Аудио-фразы обратной связи

| Файл | Источник | Примечание |
|------|----------|------------|
| `phrases/hyvin.ogg` | MHKK `hyvin` | Пул верного ответа (random) |
| `phrases/ka.ogg` | MHKK `ka` | Пул верного |
| `phrases/da.ogg` | MHKK `da` | Пул верного |
| `phrases/verno.ogg` | MHKK `verno` | Пул верного |
| `phrases/oigie.ogg` | MHKK `oigie` | Пул верного |
| `phrases/toži.ogg` | MHKK `toži` | Пул верного («правда») |
| `phrases/ei.ogg` | MHKK `ei` | Пул неверного (random) |
| `phrases/valehuš.ogg` | MHKK `valehuš` | Пул неверного |
| `phrases/hairahuš.ogg` | MHKK `hairahuš` | Пул неверного («ошибка, промах») |
| `phrases/molocca.ogg` | MHKK `moločča` | Пул верного («молодец»); **не** для ошибки |

Проверка наличия клипа в рантайме: `app.audio.has(folder, entity_id)`.  
Пары без полного аудио временно исключаются из match; в explore показываются с бейджем `muted` и не считаются в прогресс.

## Обязательные тексты «Об приложении» (0.9)

Канон строк — `app/services/attributions.py`.

**Киоск (`KRL_KIOSK`)** — сделано:

- **intro** (приветствие): название + «Коснитесь экрана» + атрибуции (идея серии Егорова/Жильцова; аудио MHKK, диктор Ирина Комиссарова; QR на `https://karielankieleh.ru/`) + бейдж **3+**;
- на главном меню атрибуций и бейджа **3+** нет;
- строка Новака заложена (`NOVAK_LINE`), флаг `SHOW_NOVAK_LINE=False` до согласования.

**Web / Android** — отдельная страница «Об приложении» (ещё todo).

## UI-язык

- Подписи на игровых карточках — **карельские** (`krl`).
- В главном меню — карельский заголовок + русский подзаголовок (markup).
- Сообщения stub могут быть на карельском (как сейчас).

## UI-иконки да/нет (match)

- `assets/images/ui/yes.png` — check-mark by Delapouite, [game-icons.net](https://game-icons.net/), CC BY 3.0  
- `assets/images/ui/no.png` — cross-mark by Lorc, [game-icons.net](https://game-icons.net/), CC BY 3.0  
- `assets/images/ui/back.png` / `next.png` — doodle-стрелки (детский sketch-стиль; реф. pngwing painted arrows)  
- Атрибуция также в `assets/images/ui/ATTRIBUTION_game_icons.txt`
