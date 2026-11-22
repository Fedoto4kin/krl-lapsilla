from kivy.animation import Animation
from kivy.metrics import dp, sp


class UIStyle:
    TEXT_COLOR = (0, 0, 0, 1)

    # frosted buttons on map-style line-art background
    BUTTON_BG = (1, 1, 1, 0.82)
    BUTTON_BG_HOVER = (1, 1, 1, 0.92)
    BUTTON_BG_DOWN = (0.96, 0.96, 0.96, 0.9)

    # ink-like rim (not soft pencil gray)
    BORDER_COLOR = (0.08, 0.08, 0.1, 1)
    BORDER_COLOR_HOVER = (0.05, 0.05, 0.07, 1)
    BORDER_COLOR_DOWN = (0.12, 0.12, 0.14, 1)

    RADIUS = dp(25)
    BORDER_WIDTH = dp(3.2)

    # акварельные «чернила» заголовков главного меню
    MENU_INK_COLORS = (
        (0.12, 0.52, 0.48, 1),  # teal wash
        (0.20, 0.42, 0.78, 1),  # ultramarine
        (0.78, 0.38, 0.22, 1),  # warm sienna
    )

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
    NODE_RADIUS = dp(96)
    MAP_EDGE_PAD = dp(48)  # воздух сверху/снизу у scroll-карты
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
    GRID_PADDING_TOP = dp(72)
    GRID_PADDING_SIDE = dp(16)
    # боковой воздух у drag/finale; справа больше — park висит справа от цели
    SAFE_SPACE_SIDE = dp(96)
    SAFE_SPACE_RIGHT = dp(144)
    PARK_SIZE_MIN = dp(56)
    PARK_SIZE_MAX = dp(280)  # потолок на большом fullscreen
    # Доля min-стороны рисунка цели (не фиксированный dp).
    PARK_FRAC = 0.42  # match 3→1 / drag-feed
    PARK_FRAC_FINISH = 0.40  # финал 3×3
    # Совместимость: старый абсолют = потолок, если frac не задан.
    PARK_SIZE = PARK_SIZE_MAX
    # Центр park-иконки: справа у ног (как drag-feed; не mid-body 0.52).
    PARK_FRAC_X = 0.70
    PARK_FRAC_Y = 0.22  # у ног / нижний край корпуса
    PARK_EDGE_MARGIN = dp(40)

    # match feedback
    MATCH_PULSE_SCALE = 1.12
    MATCH_CORRECT_HOLD = 0.85
    # hold after wrong reveal before reverse flip (proxy until audio duration)
    MATCH_WRONG_HOLD = 0.9
    MATCH_SUBJECT_ENLARGE_SCALE = 1.22
    MATCH_SUBJECT_ENLARGE_DURATION = 0.28

    # explore
    EXPLORE_ENLARGE_SCALE = 1.2
    EXPLORE_ENLARGE_DURATION = 0.12
    EXPLORE_FLIP_PAUSE = 0.12

    @staticmethod
    def animate_hover(widget):
        Animation(background_color=UIStyle.BUTTON_BG_HOVER, border_color=UIStyle.BORDER_COLOR_HOVER, d=0.15).start(widget)

    @staticmethod
    def animate_normal(widget):
        Animation(background_color=UIStyle.BUTTON_BG, border_color=UIStyle.BORDER_COLOR, d=0.15).start(widget)

    @staticmethod
    def animate_press(widget):
        Animation(background_color=UIStyle.BUTTON_BG_DOWN, border_color=UIStyle.BORDER_COLOR_DOWN, d=0.1).start(widget)
