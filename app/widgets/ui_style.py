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
    FONT_XL = sp(36)    # крупные заголовки (игры и т.п.)
    FONT_LG = sp(28)    # подписи кнопок, текст игры
    FONT_MD = sp(20)    # варианты ответов
    FONT_SM = sp(14)    # мелкий текст, подписи на карте

    # заголовки карточек главного меню — доля ширины окна (~sp(36)/sp(21) при ~800)
    MENU_TITLE_FRAC = 0.045
    MENU_TITLE_MIN = sp(28)
    MENU_TITLE_MAX = sp(72)
    MENU_SUBTITLE_FRAC = 0.02625  # русский перевод, ×1.5 от прежнего
    MENU_SUBTITLE_MIN = sp(18)
    MENU_SUBTITLE_MAX = sp(42)

    # отступы
    PADDING_LG = dp(40)
    PADDING_MD = dp(20)
    SPACING_LG = dp(20)
    SPACING_MD = dp(10)

    # карточки (explore: ширина:высота = 4:3; высота = f(ширины колонки))
    CARD_ASPECT = 4 / 3
    CARD_HEIGHT = dp(360)  # при ширине CARD_WIDTH_MAX
    CARD_WIDTH_MAX = CARD_HEIGHT * CARD_ASPECT
    # зазоры explore: столбцы — доля ширины карточки (на треть плотнее прежней 1/3);
    # ряды — доля высоты
    CARD_COL_GAP_FRAC = 2 / 9
    CARD_ROW_GAP_FRAC = 0.10
    CARD_RADIUS = dp(12)
    CARD_PADDING = dp(8)
    CARD_TOP_PADDING = dp(32)
    CARD_BOTTOM_PADDING = dp(20)
    CARD_LABEL_HEIGHT = dp(52)
    CARD_LABEL_FONT = sp(22)  # FONT_MD +10%
    CARD_LABEL_GAP = dp(10)   # отступ между картинкой и словом
    # Match 3-к-1: vs full-bleed row; gap stays SPACING_LG. Width tighter than height.
    MATCH_OPTIONS_HEIGHT_SCALE = 0.85
    MATCH_OPTIONS_WIDTH_SCALE = 0.75

    # карта игр — доли окна (см. fit / node_radius); не сырые px
    # ~dp(96) при ширине ~800 (дизайн), растёт на киоске / большом fullscreen
    NODE_RADIUS_FRAC = 0.12
    NODE_RADIUS_MIN = dp(56)
    NODE_RADIUS_MAX = dp(180)
    NAV_SIDE_FRAC = 0.11
    NAV_SIDE_MIN = dp(48)
    NAV_SIDE_MAX = dp(128)
    # Верхние углы: вниз на долю стороны; внутрь от края — 1/4 и ещё 1/3 стороны.
    # Язычок лаунчера — середина левого края, не здесь.
    NAV_DROP_FRAC = 1 / 3
    NAV_INSET_FRAC = 1 / 4 + 1 / 3
    NAV_EDGE_FRAC = 0.015
    NAV_EDGE_MIN = dp(8)
    NAV_EDGE_MAX = dp(28)
    NAV_HIT_PAD_FRAC = 0.50  # невидимый padding вокруг картинки для тача (киоск)

    # замок на заблокированных узлах — доли радиуса узла
    LOCK_W_FRAC = 0.21
    LOCK_H_FRAC = 0.15
    LOCK_RADIUS_FRAC = 0.03
    LOCK_ARCH_H_FRAC = 0.07
    LOCK_ARCH_W_FRAC = 0.06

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
    # Drag-feed (3-к-3): ряд с меньшим числом карточек выше, с большим — ниже.
    # Еда: 3 сверху (minor) + 2 снизу (major); жилище: 2 сверху + 3 снизу.
    # Сумма < 1 → воздух снизу; не смешивать со spacer size_hint_y=1.
    DRAG_BAND_MAJOR = 0.40
    DRAG_BAND_MINOR = 0.28
    # Финал assemble/settle: обе полосы одной высоты.
    FINISH_BAND_Y = 0.4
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
    # После похвалы: пульсирующая Next, тап или автопереход (не между раундами).
    AUTO_LEAVE_HOLD = 3.0

    # explore
    EXPLORE_ENLARGE_SCALE = 1.2
    EXPLORE_ENLARGE_DURATION = 0.12
    EXPLORE_FLIP_PAUSE = 0.12

    # Memory finale: air around the grid; only a little between cards.
    MEMORY_PAD_FRAC = 0.10
    MEMORY_PAD_MIN = dp(48)
    MEMORY_PAD_MAX = dp(160)
    MEMORY_GAP = dp(14)
    MEMORY_SHIFT_Y = 0.05  # доля высоты окна, всё поле ниже

    @staticmethod
    def fit(fraction, *, min_size=None, max_size=None, axis="width"):
        """Длина как доля Window; опциональные clamp в dp/sp.

        Для hit-зон и хрома, которые должны расти вместе с плитками карты /
        полноэкранным киоском. Не подставлять сырые пиксели (`192`, `96`…).
        Допустимы: `dp`/`sp`, `size_hint`, доли родителя, или этот хелпер.
        """
        from kivy.core.window import Window

        if axis == "min":
            base = min(Window.width, Window.height)
        elif axis == "height":
            base = Window.height
        else:
            base = Window.width
        value = base * fraction
        if min_size is not None:
            value = max(value, float(min_size))
        if max_size is not None:
            value = min(value, float(max_size))
        return value

    @classmethod
    def menu_title_font(cls):
        return cls.fit(
            cls.MENU_TITLE_FRAC,
            min_size=cls.MENU_TITLE_MIN,
            max_size=cls.MENU_TITLE_MAX,
        )

    @classmethod
    def menu_subtitle_font(cls):
        return cls.fit(
            cls.MENU_SUBTITLE_FRAC,
            min_size=cls.MENU_SUBTITLE_MIN,
            max_size=cls.MENU_SUBTITLE_MAX,
        )

    @classmethod
    def node_radius(cls):
        return cls.fit(
            cls.NODE_RADIUS_FRAC,
            min_size=cls.NODE_RADIUS_MIN,
            max_size=cls.NODE_RADIUS_MAX,
        )

    @classmethod
    def map_edge_pad(cls):
        return cls.node_radius() * 0.5

    @classmethod
    def path_width(cls):
        return max(dp(6), cls.node_radius() * 0.1)

    @classmethod
    def path_dot_size(cls):
        return max(dp(6), cls.node_radius() * 0.1)

    @classmethod
    def path_dot_offset(cls):
        return cls.path_dot_size() * 0.5

    @classmethod
    def nav_side(cls):
        return cls.fit(
            cls.NAV_SIDE_FRAC,
            min_size=cls.NAV_SIDE_MIN,
            max_size=cls.NAV_SIDE_MAX,
        )

    @classmethod
    def nav_edge_pad(cls):
        return cls.fit(
            cls.NAV_EDGE_FRAC,
            min_size=cls.NAV_EDGE_MIN,
            max_size=cls.NAV_EDGE_MAX,
        )

    @classmethod
    def nav_hit_pad(cls):
        return cls.nav_side() * cls.NAV_HIT_PAD_FRAC

    @classmethod
    def memory_grid_padding(cls):
        """Outer air for the baby memory grid."""
        pad = cls.fit(
            cls.MEMORY_PAD_FRAC,
            min_size=cls.MEMORY_PAD_MIN,
            max_size=cls.MEMORY_PAD_MAX,
        )
        top = max(pad, float(cls.GRID_PADDING_TOP))
        shift = cls.fit(cls.MEMORY_SHIFT_Y, axis="height")
        return [pad, top + shift, pad, max(0.0, pad - shift)]

    @classmethod
    def nav_left_x(cls, parent_width=None):
        """Left Back x. Inset from the edge; no EdgeTab shift (tab is mid-left)."""
        return float(cls.nav_side()) * float(cls.NAV_INSET_FRAC)

    @classmethod
    def nav_right_x(cls, parent_width):
        side = float(cls.nav_side())
        return float(parent_width) - side - side * float(cls.NAV_INSET_FRAC)

    @classmethod
    def nav_y(cls, parent_height):
        """Kivy y of the top-corner arrows (origin is the bottom)."""
        side = float(cls.nav_side())
        return (
            float(parent_height)
            - side
            - float(cls.nav_edge_pad())
            - side * float(cls.NAV_DROP_FRAC)
        )

    @classmethod
    def lock_metrics(cls, radius=None):
        r = float(radius if radius is not None else cls.node_radius())
        return {
            "w": r * cls.LOCK_W_FRAC,
            "h": r * cls.LOCK_H_FRAC,
            "radius": max(dp(2), r * cls.LOCK_RADIUS_FRAC),
            "arch_h": r * cls.LOCK_ARCH_H_FRAC,
            "arch_w": r * cls.LOCK_ARCH_W_FRAC,
        }

    @staticmethod
    def animate_hover(widget):
        Animation(background_color=UIStyle.BUTTON_BG_HOVER, border_color=UIStyle.BORDER_COLOR_HOVER, d=0.15).start(widget)

    @staticmethod
    def animate_normal(widget):
        Animation(background_color=UIStyle.BUTTON_BG, border_color=UIStyle.BORDER_COLOR, d=0.15).start(widget)

    @staticmethod
    def animate_press(widget):
        Animation(background_color=UIStyle.BUTTON_BG_DOWN, border_color=UIStyle.BORDER_COLOR_DOWN, d=0.1).start(widget)
