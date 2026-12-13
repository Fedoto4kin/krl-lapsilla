"""Canonical attribution copy for kiosk intro / future about page.

Novak line is laid out but hidden until linguistic sign-off
(`SHOW_NOVAK_LINE`).
"""

from __future__ import annotations

# Flip after Новак И. П. signs off lexicon + feedback phrases.
SHOW_NOVAK_LINE = False

COURSE_URL = "https://karielankieleh.ru/"
COURSE_QR_ASSET = "assets/images/ui/karielankieleh_qr.png"
COURSE_DOMAIN = "karielankieleh.ru"

INSPIRED_BY = (
    "Идея вдохновлена серией «Карельский язык – детям» "
    "П.Д. Егорова / Т.П. Жильцова"
)

AUDIO_LINE = (
    "Аудио: курс «Miun harpaukšet karielan kieleh» "
    "(диктор — Ирина Комиссарова, носитель тверского диалекта "
    "карельского языка)"
)

# Full form; use when SHOW_NOVAK_LINE becomes True.
NOVAK_LINE = (
    "Лексика и игровые реплики проверены и согласованы с "
    "д. фил. н. Новак И. П. (КарНЦ РАН), носителем тверского диалекта."
)

AGE_BADGE = "4+"


def attribution_lines() -> list[str]:
    """Visible attribution lines on kiosk intro (age is a separate badge)."""
    lines = [INSPIRED_BY, AUDIO_LINE]
    if SHOW_NOVAK_LINE:
        lines.append(NOVAK_LINE)
    return lines
