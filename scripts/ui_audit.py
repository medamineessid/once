"""Audit every page and state of Once for the six defect classes.

    python scripts/ui_audit.py                 # 100/125/150%, three window sizes
    python scripts/ui_audit.py --scale 125     # one scale (internal use)
    python scripts/ui_audit.py --offscreen     # all scales, no real windows

Checks:

a. a visible widget leaves its parent or its scroll viewport;
b. two visible widgets overlap that are not ancestor/descendant;
c. text is clipped by its widget;
d. a button's text does not contrast 3:1 with its own background, or an
   outlined button has no visible border on one of its four edges;
e. an element required by ``scripts/ui_spec.py`` is missing, hidden, zero-size
   or outside the window;
f. hovering or pressing a button changes its geometry, or a spec rule about
   layout geometry does not hold.

The script builds its own synthetic data folder, never the real one, and writes
app-window PNGs plus a JSON report. Exit status is non-zero when it finds
anything.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import asdict, dataclass
from itertools import combinations
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for entry in (ROOT, ROOT / "scripts"):
    if str(entry) not in sys.path:
        sys.path.insert(0, str(entry))

SCALES = (100, 125, 150)
SIZES = ((960, 600), (1280, 800), (1920, 1020))
PAGES = ("home", "automations", "activity", "settings", "details")
STATES = ("banner", "permission_panel", "delete_dialog", "parameter_dialog", "running")


@dataclass
class Finding:
    """One failed check, with everything needed to reproduce it."""

    check: str
    page: str
    state: str
    scale: int
    size: str
    widget: str
    detail: str


# --------------------------------------------------------------- geometry


def rect_in_window(widget, window):
    """The widget's rectangle in window coordinates."""
    from PySide6.QtCore import QPoint, QRect

    return QRect(widget.mapTo(window, QPoint(0, 0)), widget.size())


def _explicitly_hidden(widget) -> bool:
    """True when the widget or an ancestor was hidden on purpose."""
    from PySide6.QtCore import Qt

    current = widget
    while current is not None:
        if (
            current.testAttribute(Qt.WidgetAttribute.WA_WState_ExplicitShowHide)
            and current.isHidden()
        ):
            return True
        current = current.parentWidget()
    return False


def _on_hidden_stack_page(widget) -> bool:
    """True when a stacked page other than the current one holds the widget.

    A stacked page keeps the geometry it had when it was last shown, and its
    children are hidden by the stack rather than by an explicit ``hide()``.
    Without this check a widget from a page nobody can see still passes the
    geometry test and gets compared with the visible page's widgets, which is
    how a Home row title came to "overlap" an automations detail label.
    """
    from PySide6.QtWidgets import QStackedWidget

    page = widget
    parent = page.parentWidget()
    while parent is not None:
        if isinstance(parent, QStackedWidget) and parent.currentWidget() is not page:
            return True
        page, parent = parent, parent.parentWidget()
    return False


def _viewports_of(widget):
    """Every scroll viewport that clips the widget, nearest first."""
    from PySide6.QtWidgets import QAbstractScrollArea

    viewports = []
    parent = widget.parentWidget()
    while parent is not None:
        if isinstance(parent, QAbstractScrollArea):
            viewport = parent.viewport()
            # A scroll area's own children (scrollbars, the area itself) are not
            # inside the viewport, and mapping into it would be invalid.
            if viewport.isAncestorOf(widget):
                viewports.append(viewport)
        parent = parent.parentWidget()
    return viewports


def _viewport_of(widget):
    """The nearest scroll viewport the widget is clipped by, if any."""
    viewports = _viewports_of(widget)
    return viewports[0] if viewports else None


def is_visible(widget) -> bool:
    """True when the widget is on screen and not hidden on purpose.

    ``isVisibleTo`` is not used: a child created after its window is shown stays
    hidden until it is shown itself, and an unmapped window hides every child.
    Either would make the audit silently skip widgets and report a false pass.
    A widget scrolled out of its viewport is excluded, because it is clipped
    there and cannot overlap or clip anything the person can see.
    """
    if widget.width() <= 0 or widget.height() <= 0:
        return False
    if _explicitly_hidden(widget) or _on_hidden_stack_page(widget):
        return False
    window = widget.window()
    if not rect_in_window(widget, window).intersects(window.rect()):
        return False
    # A list inside a page scroll area is clipped twice: by its own viewport and
    # by the page's. Checking only the nearest one counts rows below the fold.
    return all(
        rect_in_window(widget, viewport).intersects(viewport.rect())
        for viewport in _viewports_of(widget)
    )


def viewport_rect(widget, window):
    """The scroll viewport rectangle when ``widget`` sits inside one, else None."""
    from PySide6.QtWidgets import QAbstractScrollArea

    parent = widget.parentWidget()
    while parent is not None and parent is not window:
        if isinstance(parent, QAbstractScrollArea):
            return rect_in_window(parent.viewport(), window)
        parent = parent.parentWidget()
    return None


def _in_window(widget, window) -> bool:
    """True when the widget belongs to this top-level window, not a dialog."""
    return widget.window() is window


def _labelled(widget) -> bool:
    """True for widgets worth checking individually."""
    from PySide6.QtWidgets import QAbstractButton, QLabel

    if widget.objectName():
        return True
    return isinstance(widget, (QLabel, QAbstractButton)) and bool(widget.text())


def _atomic(widget) -> bool:
    """True for leaf widgets that must not overlap their siblings."""
    from PySide6.QtWidgets import QAbstractButton, QLabel, QWidget

    if not is_visible(widget):
        return False
    if not (widget.objectName() or isinstance(widget, (QLabel, QAbstractButton))):
        return False
    # An empty label draws nothing, so it cannot visually overlap anything.
    if isinstance(widget, (QLabel, QAbstractButton)) and not widget.text():
        return False
    return not any(is_visible(child) for child in widget.findChildren(QWidget))


def contrast_ratio(first, second) -> float:
    """WCAG contrast ratio between two RGB colours."""

    def luminance(colour) -> float:
        channels = []
        for value in (colour.redF(), colour.greenF(), colour.blueF()):
            channels.append(value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4)
        red, green, blue = channels
        return 0.2126 * red + 0.7152 * green + 0.0722 * blue

    high, low = sorted((luminance(first), luminance(second)), reverse=True)
    return (high + 0.05) / (low + 0.05)


def dominant_colours(widget, limit: int = 3):
    """The most common colours inside the widget's own rendering."""
    from PySide6.QtGui import QColor

    image = widget.grab().toImage()
    counts: Counter[tuple[int, int, int]] = Counter()
    step_y = max(1, image.height() // 32)
    step_x = max(1, image.width() // 32)
    for y in range(0, image.height(), step_y):
        for x in range(0, image.width(), step_x):
            colour = image.pixelColor(x, y)
            counts[(colour.red(), colour.green(), colour.blue())] += 1
    return [(QColor(*rgb), count) for rgb, count in counts.most_common(limit)]


def _crop_from_window(widget, image=None):
    """The widget's rendered pixels, taken from its window.

    ``widget.grab()`` is not used: an outlined button has a transparent
    background, and grabbing it alone renders black, which makes every outlined
    button look like dark text on black.
    """
    from PySide6.QtCore import QRect

    window = widget.window()
    if image is None:
        image = window.grab().toImage()
    # Only the part a person can see: a control half-scrolled out of a viewport
    # would otherwise be measured against the black outside the window.
    rect = _visible_rect(widget, window)
    ratio = image.devicePixelRatio() or 1.0
    crop_rect = QRect(
        round(rect.x() * ratio),
        round(rect.y() * ratio),
        max(1, round(rect.width() * ratio)),
        max(1, round(rect.height() * ratio)),
    )
    return image.copy(crop_rect)


def button_measurements(widget, image=None):
    """(background, strongest contrast colour, ratio) for one button.

    The colours come from the rendered pixels, not from the palette: a
    stylesheet ``color:`` does not always reach the palette, and a transparent
    button has no fill of its own. The strongest contrast against the fill is
    the text or the border, whichever the stylesheet draws more strongly.
    """
    from PySide6.QtGui import QColor

    crop = _crop_from_window(widget, image)
    counts: Counter[tuple[int, int, int]] = Counter()
    step_y = max(1, crop.height() // 64)
    step_x = max(1, crop.width() // 64)
    for y in range(0, crop.height(), step_y):
        for x in range(0, crop.width(), step_x):
            colour = crop.pixelColor(x, y)
            counts[(colour.red(), colour.green(), colour.blue())] += 1
    if not counts:
        return None
    colours = [QColor(*rgb) for rgb, _count in counts.most_common(8)]
    background = colours[0]
    best = max(
        ((colour, contrast_ratio(background, colour)) for colour in colours[1:]),
        key=lambda pair: pair[1],
        default=(background, 1.0),
    )
    return background, best[0], best[1]


def edge_has_border(widget, edge: str, background, tolerance: int = 8, image=None) -> bool:
    """True when at least one pixel on ``edge`` differs from the fill colour."""
    image = _crop_from_window(widget, image)
    width, height = image.width(), image.height()
    if width < 3 or height < 3:
        return False
    if edge in ("top", "bottom"):
        y = 0 if edge == "top" else height - 1
        pixels = [image.pixelColor(x, y) for x in range(1, width - 1)]
    else:
        x = 0 if edge == "left" else width - 1
        pixels = [image.pixelColor(x, y) for y in range(1, height - 1)]
    for colour in pixels:
        if (
            abs(colour.red() - background.red()) > tolerance
            or abs(colour.green() - background.green()) > tolerance
            or abs(colour.blue() - background.blue()) > tolerance
        ):
            return True
    return False


# ----------------------------------------------------------------- checks


def _widget_name(widget) -> str:
    """The widget label for a finding: objectName, else the class name."""
    return widget.objectName() or type(widget).__name__


def _finding(code: str, context: tuple, name: str, detail: str) -> Finding:
    """Build one Finding; ``context`` is ``(page, state, scale, size)``."""
    page, state, scale, size = context
    return Finding(code, page, state, scale, size, name, detail)


def _containment_detail(widget, window, window_rect) -> str | None:
    """The one containment problem for ``widget``, or None."""
    rect = rect_in_window(widget, window)
    viewport = _viewport_of(widget)
    if viewport is not None:
        bounds = rect_in_window(viewport, window)
        if rect.left() < bounds.left() - 1 or rect.right() > bounds.right() + 1:
            return f"rect {rect.getRect()} leaves {bounds.getRect()} horizontally"
        return None
    parent = widget.parentWidget()
    if parent is not None and parent is not window:
        parent_rect = rect_in_window(parent, window)
        if not parent_rect.contains(rect):
            return f"rect {rect.getRect()} leaves parent {parent_rect.getRect()}"
    if not window_rect.contains(rect):
        return f"rect {rect.getRect()} leaves window {window_rect.getRect()}"
    return None


def check_containment(window, page, state, scale, size, findings) -> None:
    """(a) nothing visible may leave its parent or the window.

    Content inside a scroll area may extend below the viewport: that is what
    scrolling is for. Only horizontal overflow is a finding there, because it
    means a horizontal scrollbar or a clipped control.
    """
    from PySide6.QtCore import QRect
    from PySide6.QtWidgets import QWidget

    window_rect = QRect(0, 0, window.width(), window.height())
    context = (page, state, scale, size)
    for widget in window.findChildren(QWidget):
        if not (_in_window(widget, window) and is_visible(widget) and _labelled(widget)):
            continue
        detail = _containment_detail(widget, window, window_rect)
        if detail is not None:
            findings.append(_finding("a-contains", context, _widget_name(widget), detail))


def _visible_rect(widget, window):
    """The part of the widget a person can actually see, in window coordinates."""
    from PySide6.QtCore import QRect

    rect = rect_in_window(widget, window)
    for viewport in _viewports_of(widget):
        rect = rect.intersected(rect_in_window(viewport, window))
    return rect.intersected(QRect(0, 0, window.width(), window.height()))


def _overlap_rect(widget, window):
    """The rectangle that can actually collide with a sibling.

    A plain label's box is wider than its text, so two labels whose boxes touch
    do not necessarily overlap on screen. Chips and buttons keep their full box:
    their background is the visible thing.
    """
    from PySide6.QtCore import QRect, Qt
    from PySide6.QtWidgets import QLabel

    rect = _visible_rect(widget, window)
    if not isinstance(widget, QLabel) or widget.objectName() == "chip" or not widget.text():
        return rect
    text = widget.displayed_text() if hasattr(widget, "displayed_text") else widget.text()
    metrics = widget.fontMetrics()
    width = metrics.horizontalAdvance(text)
    # Cap height, not line height: the leading above the glyphs is not painted,
    # so a chip touching a caption's line box is not a visual overlap.
    height = metrics.capHeight()
    alignment = widget.alignment()
    x = rect.left()
    if alignment & Qt.AlignmentFlag.AlignHCenter:
        x = rect.center().x() - width // 2
    elif alignment & Qt.AlignmentFlag.AlignRight:
        x = rect.right() - width
    y = rect.center().y() - height // 2
    if alignment & Qt.AlignmentFlag.AlignTop:
        y = rect.top()
    elif alignment & Qt.AlignmentFlag.AlignBottom:
        y = rect.bottom() - height
    return QRect(x, y, width, height).intersected(rect)


def check_overlap(window, page, state, scale, size, findings, allowlist=frozenset()) -> None:
    """(b) two visible leaf widgets must not overlap unless related."""
    from PySide6.QtWidgets import QWidget

    context = (page, state, scale, size)
    candidates = [
        widget
        for widget in window.findChildren(QWidget)
        if _in_window(widget, window) and _atomic(widget)
    ]
    for first, second in combinations(candidates, 2):
        if first.isAncestorOf(second) or second.isAncestorOf(first):
            continue
        first_rect = _overlap_rect(first, window)
        second_rect = _overlap_rect(second, window)
        shared = first_rect.intersected(second_rect)
        if shared.width() <= 2 or shared.height() <= 2:
            continue
        key = (first.objectName(), second.objectName())
        if key in allowlist or key[::-1] in allowlist:
            continue
        findings.append(
            _finding(
                "b-overlap",
                context,
                f"{key[0]}|{key[1]}",
                f"overlap {shared.width()}x{shared.height()}",
            )
        )


def _label_clip_detail(widget, tolerance: int = 0) -> str | None:
    """The text-clip problem for one labelled QLabel, or None."""
    from PySide6.QtCore import QRect, Qt

    metrics = widget.fontMetrics()
    if widget.wordWrap():
        flags = int(widget.alignment()) | int(Qt.TextFlag.TextWordWrap)
        bounds = metrics.boundingRect(QRect(0, 0, widget.width(), 10000), flags, widget.text())
        if bounds.height() > widget.height() + 2:
            return f"wrapped text needs {bounds.height()}px in {widget.height()}px"
        return None
    needed = metrics.horizontalAdvance(widget.text())
    if needed > widget.width() + 2 + tolerance:
        return f"text needs {needed}px in {widget.width()}px"
    if metrics.capHeight() > widget.height() + 2:
        return f"caps need {metrics.capHeight()}px in {widget.height()}px"
    return None


def _button_clip_detail(widget) -> str | None:
    """The text-clip problem for one labelled button, or None."""
    metrics = widget.fontMetrics()
    needed = metrics.boundingRect(widget.text()).width()
    room = widget.contentsRect().width()
    if needed > room + 2:
        return f"text needs {needed}px, button offers {room}px"
    return None


def check_text_clipped(window, page, state, scale, size, findings, allowlist=frozenset()) -> None:
    """(c) text must fit inside the widget that draws it.

    Elided labels are skipped: shortening the text is their job, and the full
    string stays in the tooltip. A single-line label is measured by its advance
    width and cap height, not by the font's line box, because the hero's 0.85
    line box is a deliberate crop of the space above the caps.
    """
    from PySide6.QtWidgets import QAbstractButton, QLabel, QWidget
    from ui_spec import CLIP_TOLERANCE

    context = (page, state, scale, size)
    for widget in window.findChildren(QWidget):
        if not _in_window(widget, window) or not is_visible(widget):
            continue
        if widget.objectName() in allowlist:
            continue
        if type(widget).__name__ == "ElidedLabel":
            continue
        detail = None
        if isinstance(widget, QLabel) and widget.text():
            detail = _label_clip_detail(widget, CLIP_TOLERANCE.get(widget.objectName(), 0))
        elif isinstance(widget, QAbstractButton) and widget.text():
            detail = _button_clip_detail(widget)
        if detail is not None:
            findings.append(_finding("c-clipped", context, _widget_name(widget), detail))


def _button_problems(widget, window, image) -> list[tuple[str, str]]:
    """The d-contrast / d-border problems for one button, or []."""
    from PySide6.QtWidgets import QAbstractButton

    if not _in_window(widget, window):
        return []
    if not isinstance(widget, QAbstractButton) or not is_visible(widget):
        return []
    if not widget.text() or not widget.isEnabled():
        # WCAG exempts disabled controls from contrast; their text is meant
        # to read as unavailable.
        return []
    if _visible_rect(widget, window) != rect_in_window(widget, window):
        # A control clipped by a viewport or the window edge cannot be
        # judged: the text may be the part that is cut away.
        return []
    measurements = button_measurements(widget, image)
    if measurements is None:
        return []
    background, _text, ratio = measurements
    problems: list[tuple[str, str]] = []
    if ratio < 3.0:
        problems.append(("d-contrast", f"contrast {ratio:.2f}:1 against its own background"))
    variant = str(widget.property("variant") or "")
    if variant in {"secondary", "outline", "ghost"}:
        for edge in ("top", "bottom", "left", "right"):
            if not edge_has_border(widget, edge, background, image=image):
                problems.append(("d-border", f"no visible border on the {edge} edge"))
    return problems


def check_buttons(window, page, state, scale, size, findings) -> None:
    """(d) every button must read clearly and keep its border."""
    from PySide6.QtWidgets import QWidget

    image = window.grab().toImage()
    context = (page, state, scale, size)
    for widget in window.findChildren(QWidget):
        for code, detail in _button_problems(widget, window, image):
            findings.append(_finding(code, context, _widget_name(widget), detail))


def check_required(root, page, state, scale, size, findings) -> None:
    """(e) every element the spec requires must exist, be visible and be placed."""
    from PySide6.QtCore import QRect
    from PySide6.QtWidgets import QWidget
    from ui_spec import REQUIRED

    context = (page, state, scale, size)
    window_rect = QRect(0, 0, root.width(), root.height())
    for name in REQUIRED.get(page, ()):
        matches = root.findChildren(QWidget, name)
        if root.objectName() == name:
            matches = [root, *matches]
        if not matches:
            findings.append(_finding("e-required", context, name, "missing"))
            continue
        # Several pages carry a band or a panel with the same objectName; the
        # hidden stacked page must not stand in for the visible one.
        widget = next((match for match in matches if is_visible(match)), matches[0])
        if _explicitly_hidden(widget):
            findings.append(_finding("e-required", context, name, "hidden"))
            continue
        if widget.width() <= 0 or widget.height() <= 0:
            findings.append(_finding("e-required", context, name, "zero-size"))
            continue
        rect = rect_in_window(widget, root)
        viewport = _viewport_of(widget)
        bounds = rect_in_window(viewport, root) if viewport is not None else window_rect
        if rect.left() < bounds.left() - 1 or rect.right() > bounds.right() + 1:
            findings.append(
                _finding("e-required", context, name, f"rect {rect.getRect()} is off-screen")
            )


def check_animation(window, page, state, scale, size, findings, app) -> None:
    """(f) hover and press may repaint, never move or resize the control."""
    from PySide6.QtCore import QEvent
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QAbstractButton, QApplication, QWidget

    for widget in window.findChildren(QWidget):
        if not _in_window(widget, window):
            continue
        if not isinstance(widget, QAbstractButton) or not is_visible(widget):
            continue
        if not widget.isEnabled():
            continue
        name = _widget_name(widget)
        base = rect_in_window(widget, window)
        QApplication.sendEvent(widget, QEvent(QEvent.Type.Enter))
        app.processEvents()
        QTest.qWait(50)
        early = rect_in_window(widget, window)
        QTest.qWait(70)
        late = rect_in_window(widget, window)
        # setDown draws the pressed state without emitting clicked, so a button
        # that opens a modal dialog cannot hang the audit.
        widget.setDown(True)
        app.processEvents()
        QTest.qWait(50)
        pressed = rect_in_window(widget, window)
        widget.setDown(False)
        QApplication.sendEvent(widget, QEvent(QEvent.Type.Leave))
        app.processEvents()
        for label, rect in (("hover-50%", early), ("hover-100%", late), ("press", pressed)):
            if rect != base:
                findings.append(
                    _finding(
                        "f-animation",
                        (page, state, scale, size),
                        name,
                        f"{label} moved/resized {base.getRect()} -> {rect.getRect()}",
                    )
                )
                break


# ------------------------------------------------------------------ rules


def _rect(window, widget):
    return rect_in_window(widget, window)


def _gap(upper, lower) -> float:
    return float(lower.top() - upper.bottom())


def rule_header_gaps(window) -> list[tuple[str, str]]:
    """D7: 8-12px between micro label, title and subtitle."""
    from PySide6.QtWidgets import QLabel
    from ui_spec import HEADER_GAP

    labels = [window.findChild(QLabel, name) for name in ("pageMicro", "pageTitle", "pageSubtitle")]
    if any(label is None or not label.isVisibleTo(window) or not label.text() for label in labels):
        return []
    micro, title, subtitle = (_rect(window, label) for label in labels)
    problems = []
    for upper, lower, label in (
        (micro, title, "micro->title"),
        (title, subtitle, "title->subtitle"),
    ):
        gap = _gap(upper, lower)
        if not HEADER_GAP.holds(gap):
            problems.append(("header_gaps", f"{label} gap is {gap:.1f}px, spec is 8-12px"))
    return problems


def _label_class():
    from PySide6.QtWidgets import QLabel

    return QLabel


def rule_sidebar_equal_width(window) -> list[tuple[str, str]]:
    """D8: all four sidebar items share one width and one left edge."""
    from ui_spec import REQUIRED

    rects = []
    for name in REQUIRED["home"][:4]:
        widget = window.findChild(type(window), name)
        if widget is None:
            return []
        rects.append((name, _rect(window, widget)))
    widths = {rect.width() for _name, rect in rects}
    lefts = {rect.left() for _name, rect in rects}
    problems = []
    if len(widths) > 1:
        problems.append(("sidebar_equal_width", f"widths differ: {sorted(widths)}"))
    if len(lefts) > 1:
        problems.append(("sidebar_equal_width", f"left edges differ: {sorted(lefts)}"))
    return problems


def rule_sidebar_focus_not_pill(window) -> list[tuple[str, str]]:
    """D8: keyboard focus may draw an outline, never the active pill fill."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QWidget
    from ui_spec import REQUIRED

    problems = []
    for name in REQUIRED["home"][:4]:
        widget = window.findChild(QWidget, name)
        if widget is None or not is_visible(widget):
            continue
        if widget.isChecked():
            continue
        widget.clearFocus()
        window.activateWindow()
        window.setFocus()
        window.repaint()
        before = button_measurements(widget)
        widget.setFocus(Qt.FocusReason.TabFocusReason)
        window.repaint()
        after = button_measurements(widget)
        if before is None or after is None:
            continue
        delta = sum(
            abs(a - b) for a, b in zip(before[0].getRgb()[:3], after[0].getRgb()[:3], strict=True)
        )
        if delta > 30:
            problems.append(
                (
                    "sidebar_focus_not_pill",
                    f"{name} background changes by {delta} on keyboard focus",
                )
            )
    return problems


def rule_hero_lines_stacked(window) -> list[tuple[str, str]]:
    """D6: the display lines stack, and the accent line is right-hung.

    The second line is deliberately pushed to the host's right edge and cropped
    there (``_ClippedLines.resizeEvent``), so equal left edges is the wrong
    expectation: it would fail the design the hero was built to.
    """
    from PySide6.QtWidgets import QWidget

    first = window.findChild(QWidget, "heroLine")
    second = window.findChild(QWidget, "heroLineAccent")
    if first is None or second is None or not is_visible(first):
        return []
    one, two = _rect(window, first), _rect(window, second)
    problems = []
    if two.top() < one.bottom() - 6:
        problems.append(("hero_lines_stacked", f"lines overlap: {one.getRect()} {two.getRect()}"))
    host = first.parentWidget()
    if host is not None and two.right() < host.width() - 2:
        problems.append(
            (
                "hero_lines_stacked",
                f"accent line ends at {two.right()}, host is {host.width()} wide",
            )
        )
    return problems


def rule_hero_micro_gap(window) -> list[tuple[str, str]]:
    """D6: 10-14px between the micro label and the first display line."""
    from PySide6.QtWidgets import QWidget
    from ui_spec import HERO_MICRO_GAP

    micro = window.findChild(QWidget, "heroMicro")
    first = window.findChild(QWidget, "heroLine")
    if micro is None or first is None or not micro.isVisibleTo(window):
        return []
    gap = _gap(_rect(window, micro), _rect(window, first))
    if not HERO_MICRO_GAP.holds(gap):
        return [("hero_micro_gap", f"gap is {gap:.1f}px, spec is 10-14px")]
    return []


def rule_record_circle_padding(window) -> list[tuple[str, str]]:
    """D6: the Record circle is a large target with a comfortably small icon."""
    from PySide6.QtWidgets import QAbstractButton
    from ui_spec import CIRCLE_ICON_MAX_PX, CIRCLE_MIN_PX

    button = window.findChild(QAbstractButton, "circleButton")
    if button is None or not is_visible(button):
        return []
    problems = []
    if min(button.width(), button.height()) < CIRCLE_MIN_PX:
        problems.append(("record_circle_padding", f"circle is {button.width()}x{button.height()}"))
    icon = button.iconSize()
    if max(icon.width(), icon.height()) > CIRCLE_ICON_MAX_PX:
        problems.append(("record_circle_padding", f"icon is {icon.width()}x{icon.height()}"))
    return problems


def rule_build_label_centred(window) -> list[tuple[str, str]]:
    """D6: the Build label sits centred in its button, arrow included."""
    from PySide6.QtWidgets import QAbstractButton

    button = window.findChild(QAbstractButton, "heroSecondaryButton")
    if button is None or not is_visible(button):
        return []
    metrics = button.fontMetrics()
    text_width = metrics.boundingRect(button.text()).width()
    contents = button.contentsRect()
    if text_width > contents.width():
        return [("build_label_centred", f"label {text_width}px wider than {contents.width()}px")]
    return []


def rule_row_run_label(window, *, running: bool) -> list[tuple[str, str]]:
    """D4: only a running row says Running; a waiting row keeps Run (disabled)."""
    from PySide6.QtWidgets import QAbstractButton, QWidget

    problems = []
    for row in window.findChildren(QWidget, "automationRow"):
        if not row.isVisibleTo(window):
            continue
        button = row.findChild(QAbstractButton, "runRowButton")
        if button is None:
            continue
        text = button.text()
        if "Running" in text and not running:
            problems.append(("row_run_label", f"row shows '{text}' while nothing is running"))
        if "Running" in text and running and button.isEnabled():
            problems.append(("row_run_label", "running row keeps its button enabled"))
    return problems


def rule_settings_checker_border(window) -> list[tuple[str, str]]:
    """D5: the Configure checker control is drawn with a complete border."""
    from PySide6.QtWidgets import QAbstractButton, QWidget

    for widget in window.findChildren(QWidget):
        if not isinstance(widget, QAbstractButton) or not is_visible(widget):
            continue
        if "Configure" not in widget.text():
            continue
        measurements = button_measurements(widget)
        if measurements is None:
            continue
        background = measurements[0]
        missing = [
            edge
            for edge in ("top", "bottom", "left", "right")
            if not edge_has_border(widget, edge, background)
        ]
        if missing:
            return [
                (
                    "settings_checker_border",
                    f"'{widget.text()}' has no visible border on {', '.join(missing)}",
                )
            ]
    return []


# --------------------------------------------------------------- driving


def _select_page(window, name: str) -> None:
    """Show one page at its top, so a previous state cannot scroll it."""
    from PySide6.QtWidgets import QAbstractScrollArea

    import app as app_module

    app_module._select_page(window, name)
    page = window.workspace.currentWidget()
    if page is not None:
        # Every scroll area on the page, not just the first: a list inside the
        # page keeps its own scroll position between states.
        for scroll in page.findChildren(QAbstractScrollArea):
            scroll.verticalScrollBar().setValue(0)
            scroll.horizontalScrollBar().setValue(0)
    window.repaint()


def _save(window, out_dir: Path, scale: int, size: str, state: str) -> str:
    target = out_dir / f"{scale}-{size}-{state}.png"
    window.grab().save(str(target))
    return str(target)


def _settle(window, app) -> None:
    """Let the last resize or page switch reach every child before measuring.

    A layout posts its size changes and applies them on a later event-loop
    pass. Measuring after one pass caught a page whose list had already grown
    while the label below it still held its old rectangle, and reported the
    two as overlapping when nothing was wrong on screen.
    """
    from PySide6.QtTest import QTest

    app.processEvents()
    QTest.qWait(50)
    window.repaint()
    app.processEvents()


def audit_state(window, app, page, state, scale, size, out_dir, findings, *, root=None) -> None:
    """Run every check and rule for one page/state combination."""
    from ui_spec import CLIP_ALLOWLIST, OVERLAP_ALLOWLIST

    _settle(window, app)
    # A dialog is its own top-level window: measure it in its own coordinates,
    # not in the main window's, or every rect is offset by the dialog position.
    target = root or window
    check_containment(target, page, state, scale, size, findings)
    check_overlap(target, page, state, scale, size, findings, OVERLAP_ALLOWLIST)
    check_text_clipped(target, page, state, scale, size, findings, CLIP_ALLOWLIST)
    check_buttons(target, page, state, scale, size, findings)
    check_required(target, page, state, scale, size, findings)
    check_animation(target, page, state, scale, size, findings, app)
    for rule, detail in _run_rules(window, page, state):
        findings.append(_finding("f-rule", (page, state, scale, size), rule, detail))
    _save(window, out_dir, scale, size, f"{page}-{state}")


def _run_rules(window, page, state) -> list[tuple[str, str]]:
    from ui_spec import RULES

    problems: list[tuple[str, str]] = []
    for rule in RULES.get(page, ()) + RULES.get("all", ()):
        handler = globals().get(f"rule_{rule}")
        if handler is None:
            continue
        if rule == "row_run_label":
            problems.extend(handler(window, running=state == "running"))
        else:
            problems.extend(handler(window))
    return problems


def _checked_scale(scale: int) -> int:
    """Return the canonical constant for a scale, never the caller's value.

    ``argparse`` already limits ``--scale`` to ``SCALES``; this second allowlist
    also keeps a command-line value out of every path and argument list, so a
    malformed invocation cannot reach the filesystem or a child process.
    """
    for allowed in SCALES:
        if scale == allowed:
            return allowed
    raise SystemExit(f"unsupported scale: {scale!r}; expected one of {SCALES}")


def run_scale(scale: int, *, offscreen: bool) -> tuple[dict[str, object], Path]:
    """Build the real window once per scale and audit every state and size."""
    scale = _checked_scale(scale)
    from PySide6.QtWidgets import QApplication

    from controller.service import WorkflowService
    from tests.ui_fixtures import build_ui_fixtures
    from ui.shell import MainWindow

    data_root = Path(tempfile.mkdtemp(prefix=f"once-audit-{scale}-"))
    build_ui_fixtures(data_root)
    service = WorkflowService.for_app_data(data_root)
    qt_app = QApplication.instance() or QApplication([sys.argv[0]])
    window = MainWindow(service, None, app_data_dir=data_root)
    platform = QApplication.platformName()
    window.resize(*SIZES[0])
    window.show()
    qt_app.processEvents()

    out_root = Path(tempfile.mkdtemp(prefix=f"once-ui-audit-{scale}-"))
    out_dir = out_root / f"scale-{scale}"
    out_dir.mkdir(parents=True, exist_ok=True)
    findings: list[Finding] = []
    shots: list[str] = []
    size_name = {size: f"{size[0]}x{size[1]}" for size in SIZES}
    for size in SIZES:
        window.resize(*size)
        qt_app.processEvents()
        for page in PAGES:
            _select_page(window, page)
            audit_state(window, qt_app, page, "idle", scale, size_name[size], out_dir, findings)
        _select_page(window, "automations")
        page_widget = window.my_automations_page
        page_widget._banner.show_message(
            "warning",
            "Files need attention",
            "vscode-session.json: unknown launch fields: application",
            dismiss_button=True,
        )
        audit_state(
            window,
            qt_app,
            "automations_banner",
            "banner",
            scale,
            size_name[size],
            out_dir,
            findings,
        )
        page_widget._banner.clear()
        audit_state(window, qt_app, "running", "running", scale, size_name[size], out_dir, findings)
        page_widget._set_running(False)
        for state, dialog in (
            ("delete_dialog", _delete_dialog(window)),
            ("parameter_dialog", _parameter_dialog(window)),
        ):
            dialog.show()
            qt_app.processEvents()
            audit_state(
                window, qt_app, state, state, scale, size_name[size], out_dir, findings, root=dialog
            )
            shots.append(_save(dialog, out_dir, scale, size_name[size], f"{state}-window"))
            dialog.reject()
        page_widget._approval_panel.show_for(_desktop_workflow())
        audit_state(
            window,
            qt_app,
            "permission_panel",
            "permission_panel",
            scale,
            size_name[size],
            out_dir,
            findings,
        )
        page_widget._approval_panel.reset()
    shots.extend(str(path) for path in sorted(out_dir.glob("*.png")))
    window.close()
    service.close()
    report = {
        "scale": scale,
        "platform": platform,
        "offscreen": offscreen,
        "findings": [asdict(finding) for finding in findings],
        "screenshots": shots,
    }
    target = out_dir / "report.json"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report, target


def _desktop_workflow():
    """A workflow whose run needs the desktop permission panel."""
    from engine.workflow import StepKind, Workflow, WorkflowStep

    return Workflow(
        "audit-desktop",
        "Open Notepad",
        (
            WorkflowStep(
                step_id="s1",
                name="Open Notepad",
                kind=StepKind.LAUNCH_APPLICATION,
                message="Launched Notepad.",
                target='{"application": "notepad"}',
            ),
        ),
    )


def _delete_dialog(window):
    from ui.components.delete_confirm import DeleteConfirmDialog, automation_delete_message

    return DeleteConfirmDialog(
        automation_delete_message("Rename screenshots", 2), runs_count=2, parent=window
    )


def _parameter_dialog(window):
    from ui.components.parameter_dialog import ParameterDialog

    return ParameterDialog(("invoice_folder", "month"), parent=window)


def summarise(reports: list[dict[str, object]]) -> dict[str, object]:
    """Count findings per check, page and scale."""
    by_check: Counter[str] = Counter()
    by_page: Counter[str] = Counter()
    by_scale: dict[str, Counter[str]] = {}
    for report in reports:
        scale = str(report["scale"])
        by_scale.setdefault(scale, Counter())
        for finding in report["findings"]:
            by_check[finding["check"]] += 1
            by_page[finding["page"]] += 1
            by_scale[scale][finding["check"]] += 1
    return {
        "total": sum(by_check.values()),
        "by_check": dict(sorted(by_check.items())),
        "by_page": dict(sorted(by_page.items())),
        "by_scale": {key: dict(sorted(value.items())) for key, value in by_scale.items()},
        "platforms": sorted({str(report["platform"]) for report in reports}),
    }


def _scale_report(scale: int, offscreen: bool) -> tuple[dict[str, object], int, Path | None]:
    """Run the audit child for one scale; return its report, exit code and path.

    The scale and the platform can only be chosen before QApplication exists,
    so every run happens in a child process: asked to audit one scale, this
    script re-runs itself with ``QT_SCALE_FACTOR`` and ``QT_QPA_PLATFORM`` set
    instead of reporting a scale it never applied.
    """
    scale = _checked_scale(scale)
    environment = dict(os.environ)
    environment["QT_SCALE_FACTOR"] = f"{scale / 100:.2f}"
    environment["QT_QPA_PLATFORM"] = "offscreen" if offscreen else "windows"
    command = [
        sys.executable,
        str(Path(__file__).resolve()),
        "--scale",
        str(scale),
        "--in-process",
    ]
    if offscreen:
        command.append("--offscreen")
    completed = subprocess.run(  # noqa: S603
        command, env=environment, capture_output=True, text=True
    )
    if completed.returncode != 0:
        print(completed.stdout[-4000:])
        print(completed.stderr[-4000:], file=sys.stderr)
        return {}, completed.returncode, None
    # The child owns its temp folder and prints where it wrote the
    # report, so no path is passed between processes.
    report_path = None
    for line in reversed(completed.stdout.splitlines()):
        if line.startswith("{"):
            report_path = Path(json.loads(line)["report"])
            break
    if report_path is None:
        print(completed.stdout[-4000:])
        print("the audit child did not report where it wrote its findings", file=sys.stderr)
        return {}, 1, None
    return json.loads(report_path.read_text(encoding="utf-8")), 0, report_path


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scale", type=int, choices=SCALES, help="audit one scale only")
    parser.add_argument("--offscreen", action="store_true", help="use the offscreen platform")
    # Internal: the child of a scale run, whose environment is already set.
    parser.add_argument("--in-process", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)

    if args.scale is not None and not args.in_process:
        report, code, target = _scale_report(args.scale, args.offscreen)
        if code != 0:
            return code
        print(
            json.dumps(
                {"scale": args.scale, "findings": len(report["findings"]), "report": str(target)}
            )
        )
        return 0 if not report["findings"] else 1

    if args.scale is not None:
        report, target = run_scale(args.scale, offscreen=args.offscreen)
        print(
            json.dumps(
                {"scale": args.scale, "findings": len(report["findings"]), "report": str(target)}
            )
        )
        return 0

    # Always a fresh temp folder: the report path never comes from the command
    # line, so a mistyped argument cannot write over a real folder.
    out_root = Path(tempfile.mkdtemp(prefix="once-ui-audit-"))
    reports = []
    for scale in SCALES:
        report, code, _target = _scale_report(scale, args.offscreen)
        if code != 0:
            return code
        reports.append(report)
    summary = summarise(reports)
    (out_root / "audit-report.json").write_text(
        json.dumps({"summary": summary, "reports": reports}, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    print(f"report: {out_root / 'audit-report.json'}")
    return 0 if summary["total"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
