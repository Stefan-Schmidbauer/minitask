"""Zoom the whole UI with Qt's QT_SCALE_FACTOR.

Qt reads the factor once, when the QApplication is created. It then scales
everything consistently (fonts, style sheet pixel values, fixed sizes, icons),
but a changed value only takes effect after MiniTask restarts.
"""

import os
from contextlib import contextmanager

UI_SCALING_DEFAULT = 1.0
UI_SCALING_MIN = 0.5
UI_SCALING_MAX = 1.8
UI_SCALING_STEP = 0.1


def clamp_ui_scaling(value) -> float:
    try:
        scaling = round(float(value), 1)
    except (TypeError, ValueError):
        return UI_SCALING_DEFAULT
    return max(UI_SCALING_MIN, min(UI_SCALING_MAX, scaling))


def format_ui_scaling(scaling: float) -> str:
    return f"{round(scaling * 100)}%"


@contextmanager
def qt_scale_factor(scaling: float):
    """Set QT_SCALE_FACTOR while the QApplication is created.

    The factor multiplies a QT_SCALE_FACTOR the user may have set already.
    Afterwards the original value is restored, so processes started from
    MiniTask (browser, a restarted MiniTask) don't inherit MiniTask's zoom.
    """
    if scaling == UI_SCALING_DEFAULT:
        yield
        return
    original = os.environ.get("QT_SCALE_FACTOR")
    try:
        base = float(original) if original else 1.0
    except ValueError:
        base = 1.0
    os.environ["QT_SCALE_FACTOR"] = f"{base * scaling:g}"
    try:
        yield
    finally:
        if original is None:
            os.environ.pop("QT_SCALE_FACTOR", None)
        else:
            os.environ["QT_SCALE_FACTOR"] = original
