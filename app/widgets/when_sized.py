"""Run a callback once widgets leave the unset 0×0 default, plus one frame."""

from kivy.clock import Clock


def has_real_size(width: float, height: float) -> bool:
    return float(width) > 1.0 and float(height) > 1.0


def call_when_sized(widgets, callback):
    """Bind size/pos, fire one frame after every widget is larger than 1px, unbind."""
    watched = [widget for widget in widgets if widget is not None]
    state = {"done": False}

    def _drop():
        for widget in watched:
            widget.unbind(size=_on_geom, pos=_on_geom)

    def _arm(*_):
        if state["done"]:
            return
        if not watched or not all(
            has_real_size(widget.width, widget.height) for widget in watched
        ):
            return
        state["done"] = True
        _drop()
        Clock.schedule_once(lambda *_dt: callback(), 0)

    def _on_geom(*_):
        _arm()

    for widget in watched:
        widget.bind(size=_on_geom, pos=_on_geom)
    _arm()
