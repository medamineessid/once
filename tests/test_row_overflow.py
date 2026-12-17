"""Rows must keep their buttons inside the row when a name is long.

At 960x600 a plain ``QLabel`` title reported the width of its whole text as its
minimum, so the row grew past the page: the status chip and the Run / Open /
Delete buttons were pushed off the right edge and became unreachable. These
tests pin the fix (``ElidedLabel``) at row level.
"""

from __future__ import annotations

from PySide6.QtWidgets import QSizePolicy

from ui.components.labels import ElidedLabel
from ui.pages.activity import RunRow
from ui.pages.my_automations import AutomationRow

LONG_NAME = (
    "Send the monthly invoice pack to every client in the north region "
    "and keep the original file names"
)
NARROW = 520


def test_elided_label_keeps_full_text_and_paints_an_ellipsis(qtbot) -> None:
    label = ElidedLabel(LONG_NAME)
    qtbot.addWidget(label)
    label.resize(160, 24)
    label.show()

    assert label.text() == LONG_NAME
    assert label.displayed_text().endswith("…")
    assert label.displayed_text() != LONG_NAME


def test_elided_label_does_not_demand_the_full_text_width() -> None:
    label = ElidedLabel(LONG_NAME)

    policy = label.sizePolicy().horizontalPolicy()
    assert policy == QSizePolicy.Policy.Ignored
    assert label.minimumWidth() == 0


def test_automation_row_keeps_run_open_delete_inside_a_narrow_row(qtbot) -> None:
    row = AutomationRow(LONG_NAME, "Succeeded", "ok", saved_on="Saved 2026-12-08")
    qtbot.addWidget(row)
    row.resize(NARROW, 120)
    row.show()
    row.layout().activate()

    for button in (row.run_button, row.open_button, row.delete_button):
        assert button.geometry().right() <= NARROW, (
            f"{button.objectName()} ends at {button.geometry().right()} in a {NARROW}px row"
        )
    # The title must own the leftover width: an Ignored-policy label next to a
    # stretch is given zero width and the name disappears from the row.
    assert row._name_label.width() > 0
    assert row._name_label.displayed_text()


def test_activity_run_row_keeps_its_actions_inside_a_narrow_row(qtbot) -> None:
    row = RunRow(LONG_NAME, "Succeeded", "ok", "20 Nov 2026, 12:00")
    qtbot.addWidget(row)
    row.resize(NARROW, 120)
    row.show()
    row.layout().activate()

    for button in (row.rerun_button, row.delete_button):
        assert button.geometry().right() <= NARROW, (
            f"{button.objectName()} ends at {button.geometry().right()} in a {NARROW}px row"
        )
    assert row._name_label.width() > 0
    assert row._name_label.displayed_text()


def test_home_page_scrolls_instead_of_squeezing_the_hero(qtbot) -> None:
    """At 960x600 the hero used to be compressed until it painted over itself."""
    from ui.components.scroll_page import ScrollPage
    from ui.pages.home import HomePage

    page = HomePage()
    qtbot.addWidget(page)

    assert page.findChild(ScrollPage) is not None


def test_hero_holds_enough_height_for_both_display_lines(qtbot) -> None:
    from ui.components.hero import Hero, hero_line_height

    hero = Hero(
        "0 saved automations ready",
        (("Automate", False), ("anything.", True)),
        subtitle="Choose how to show Once the task.",
    )
    qtbot.addWidget(hero)

    assert hero.minimumHeight() >= 2 * hero_line_height()


def test_page_band_uses_one_twelve_pixel_rhythm(qtbot) -> None:
    """V7: the micro label used to sit 4px above the display title."""
    from ui.components.band import PageBand

    band = PageBand("My automations", micro="15 saved", description="A subtitle.")
    qtbot.addWidget(band)
    band.resize(900, 240)
    band.show()
    qtbot.wait(20)
    band.layout().activate()

    micro = band.micro_label
    title = band.title_label
    gap = title.geometry().top() - micro.geometry().bottom() - 1
    assert gap == 12, f"micro-to-title gap is {gap}px"
