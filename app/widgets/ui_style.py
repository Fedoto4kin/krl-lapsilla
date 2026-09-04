from kivy.animation import Animation
from kivy.metrics import dp, sp


class UIStyle:
    TEXT_COLOR = (0, 0, 0, 1)

    BUTTON_BG = (1, 1, 1, 0.25)
    BUTTON_BG_HOVER = (1, 1, 1, 0.35)
    BUTTON_BG_DOWN = (1, 1, 1, 0.15)

    BORDER_COLOR = (1, 1, 1, 1)
    BORDER_COLOR_HOVER = (1, 1, 1, 1)
    BORDER_COLOR_DOWN = (0.9, 0.9, 0.9, 1)

    RADIUS = dp(25)
    BORDER_WIDTH = dp(3)

    # текст
    FONT_XL = sp(36)    # заголовки кнопок главного меню
    FONT_LG = sp(28)    # подписи кнопок, текст игры
    FONT_MD = sp(20)    # варианты ответов
    FONT_SM = sp(14)    # мелкий текст, подписи на карте

    # отступы
    PADDING_LG = dp(40)
    PADDING_MD = dp(20)
    SPACING_LG = dp(20)
    SPACING_MD = dp(10)

    # карточки
    CARD_HEIGHT = dp(360)
    CARD_RADIUS = dp(12)
    CARD_PADDING = dp(8)
    CARD_TOP_PADDING = dp(32)
    CARD_BOTTOM_PADDING = dp(20)
    CARD_LABEL_HEIGHT = dp(52)
    CARD_LABEL_FONT = sp(22)  # FONT_MD +10%
    CARD_LABEL_GAP = dp(10)   # отступ между картинкой и словом

    # карта игр
    NODE_RADIUS = dp(48)
    PATH_WIDTH = dp(10)
    PATH_DOT_SIZE = dp(10)
    PATH_DOT_OFFSET = dp(5)

    # замок на заблокированных узлах
    LOCK_W = dp(20)
    LOCK_H = dp(14)
    LOCK_RADIUS = dp(3)
    LOCK_ARCH_H = dp(7)
    LOCK_ARCH_W = dp(6)

    # отступы экранов
    GRID_SPACING = dp(12)
    GRID_PADDING_TOP = dp(120)
    GRID_PADDING_SIDE = dp(16)

    # match feedback
    MATCH_PULSE_SCALE = 1.12
    MATCH_CORRECT_HOLD = 0.85
    # hold after wrong reveal before reverse flip (proxy until audio duration)
    MATCH_WRONG_HOLD = 0.9

    # explore / audio placeholders (until real SoundLoader duration)
    EXPLORE_ENLARGE_SCALE = 1.2
    EXPLORE_FLIP_PAUSE = 0.35
    AUDIO_PLACEHOLDER_DURATION = 0.85

    @staticmethod
    def animate_hover(widget):
        Animation(background_color=UIStyle.BUTTON_BG_HOVER, border_color=UIStyle.BORDER_COLOR_HOVER, d=0.15).start(widget)

    @staticmethod
    def animate_normal(widget):
        Animation(background_color=UIStyle.BUTTON_BG, border_color=UIStyle.BORDER_COLOR, d=0.15).start(widget)

    @staticmethod
    def animate_press(widget):
        Animation(background_color=UIStyle.BUTTON_BG_DOWN, border_color=UIStyle.BORDER_COLOR_DOWN, d=0.1).start(widget)
