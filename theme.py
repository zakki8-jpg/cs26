"""Colour palette and Qt style sheet.

Why the old version was unreadable: on Windows 11 with *dark mode* on, Qt
gives widgets a light-coloured text palette, but the old style sheet only
set light backgrounds, producing white text on white. This theme fixes that
at the root by (1) forcing Qt's Fusion style, (2) forcing the light colour
scheme and (3) setting an explicit light palette *and* explicit text colours
for every widget type, so the result no longer depends on the OS theme.
"""
from __future__ import annotations

import tempfile
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QPalette
from PyQt6.QtWidgets import QApplication

from .icons import icon_pixmap

C = {
    "sidebar": "#261c4a", "sidebar_hover": "#35296a", "sidebar_text": "#d8d0f2",
    "primary": "#6f45b8", "primary_hover": "#5f3a9f", "primary_pressed": "#4f2f86",
    "ink": "#231a4a",          # headings (dark purple)
    "text": "#2f2858",         # body text
    "muted": "#6f678f",        # secondary text (still passes WCAG AA on white)
    "bg": "#f7f6fc", "card": "#ffffff",
    "border": "#e5e1f2", "input_border": "#d6d0ea",
    "lavender": "#ece8f8", "lavender_hover": "#e0d9f4", "row_alt": "#faf9fe", "row_sel": "#ddd5f5",
    "danger": "#b42336", "danger_bg": "#fdecee", "danger_hover": "#f8d3d8",
    "success": "#17795a", "success_bg": "#e2f4ec",
    "warning": "#a85d08", "warning_bg": "#fdf0dc",
}

FONT_STACK = '"Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif'


def _asset_dir() -> Path:
    path = Path(tempfile.gettempdir()) / "cleanstock_assets"
    path.mkdir(parents=True, exist_ok=True)
    return path


def _make_assets() -> dict[str, str]:
    """Write the small arrow images that the style sheet refers to."""
    out = _asset_dir()
    files = {}
    for name, color in (("arrow_down", C["muted"]), ("arrow_down_disabled", "#b5afcc")):
        path = out / f"{name}.png"
        icon_pixmap("chevron_down", color, 14, 2.6).save(str(path), "PNG")
        files[name] = path.as_posix()
    return files


def build_stylesheet() -> str:
    a = _make_assets()
    return f"""
* {{ font-family: {FONT_STACK}; font-size: 10pt; color: {C['text']}; }}
QMainWindow, QWidget#root, QScrollArea, QScrollArea > QWidget > QWidget {{ background: {C['bg']}; }}
QWidget#page {{ background: {C['bg']}; }}
QToolTip {{ background: {C['ink']}; color: #ffffff; border: none; padding: 6px 8px; }}

/* ---------- sidebar ---------- */
QFrame#sidebar {{ background: {C['sidebar']}; }}
QFrame#sidebar QLabel {{ background: transparent; }}
QLabel#brandName {{ color: #ffffff; font-size: 15pt; font-weight: 700; }}
QLabel#brandTag {{ color: {C['sidebar_text']}; font-size: 8pt; }}
QLabel#sideFooter {{ color: #a79ccf; font-size: 8pt; }}
QPushButton#navButton {{
    background: transparent; color: {C['sidebar_text']}; border: none; border-radius: 12px;
    text-align: left; padding: 0 16px; min-height: 44px; font-weight: 600;
}}
QPushButton#navButton:hover {{ background: {C['sidebar_hover']}; color: #ffffff; }}
QPushButton#navButton:checked {{ background: {C['primary']}; color: #ffffff; }}

/* ---------- header ---------- */
QFrame#header {{ background: {C['card']}; border: none; border-bottom: 1px solid {C['border']}; }}
QLabel#pageTitle {{ color: {C['ink']}; font-size: 19pt; font-weight: 700; }}
QLabel#pageSubtitle {{ color: {C['muted']}; font-size: 9.5pt; }}
QLabel#headerApp {{ color: {C['ink']}; font-size: 11pt; font-weight: 700; }}
QLabel#headerDate {{ color: {C['muted']}; font-size: 9pt; }}

/* ---------- cards ---------- */
QFrame#card {{ background: {C['card']}; border: 1px solid {C['border']}; border-radius: 16px; }}
QFrame#card QLabel {{ background: transparent; }}
QLabel#cardTitle {{ color: {C['ink']}; font-size: 12pt; font-weight: 700; }}
QLabel#cardHint {{ color: {C['muted']}; font-size: 9pt; }}
QLabel#statLabel {{ color: {C['muted']}; font-size: 9.5pt; font-weight: 600; }}
QLabel#statValue {{ color: {C['ink']}; font-size: 23pt; font-weight: 700; }}
QLabel#statSub {{ color: {C['muted']}; font-size: 8.5pt; }}
QFrame#chip {{ border: none; border-radius: 12px; background: {C['lavender']}; }}
QFrame#chip[tone="warning"] {{ background: {C['warning_bg']}; }}
QFrame#chip[tone="danger"] {{ background: {C['danger_bg']}; }}
QFrame#chip[tone="success"] {{ background: {C['success_bg']}; }}
QLabel#fieldLabel {{ color: {C['ink']}; font-size: 9pt; font-weight: 600; }}
QLabel#fieldHint {{ color: {C['muted']}; font-size: 8.5pt; }}
QFrame#card QLabel#summary {{ background: {C['lavender']}; color: {C['ink']}; border-radius: 10px; padding: 10px 14px; font-weight: 600; }}
QFrame#card QLabel#summary[tone="danger"] {{ background: {C['danger_bg']}; color: {C['danger']}; }}
QFrame#card QLabel#summary[tone="success"] {{ background: {C['success_bg']}; color: {C['success']}; }}
QLabel#countLabel {{ color: {C['muted']}; font-size: 9pt; }}

/* ---------- inputs ---------- */
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateEdit {{
    background: #ffffff; color: {C['text']}; border: 1px solid {C['input_border']}; border-radius: 10px;
    padding: 0 12px; min-height: 38px; selection-background-color: {C['primary']}; selection-color: #ffffff;
}}
QLineEdit:hover, QComboBox:hover, QSpinBox:hover, QDoubleSpinBox:hover, QDateEdit:hover {{ border-color: #b9aee0; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus {{
    border: 1px solid {C['primary']}; }}
QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled, QDoubleSpinBox:disabled, QDateEdit:disabled {{
    background: #f1eff8; color: #8a84a6; border-color: #e5e1f2; }}
QComboBox::drop-down, QDateEdit::drop-down {{
    subcontrol-origin: padding; subcontrol-position: center right; width: 32px; border: none; }}
QComboBox::down-arrow, QDateEdit::down-arrow {{ image: url({a['arrow_down']}); width: 14px; height: 14px; }}
QComboBox::down-arrow:disabled, QDateEdit::down-arrow:disabled {{ image: url({a['arrow_down_disabled']}); }}
QComboBox QLineEdit {{ border: none; background: transparent; padding: 0; min-height: 0; }}
QComboBox QAbstractItemView {{
    background: #ffffff; color: {C['text']}; border: 1px solid {C['input_border']}; border-radius: 8px;
    selection-background-color: {C['lavender']}; selection-color: {C['ink']}; outline: 0; padding: 4px; }}
QCalendarWidget QWidget {{ background: #ffffff; color: {C['text']}; }}
QCalendarWidget QAbstractItemView:enabled {{ color: {C['text']}; selection-background-color: {C['primary']}; selection-color: #ffffff; }}
QCalendarWidget QAbstractItemView:disabled {{ color: #b5afcc; }}
QCalendarWidget QToolButton {{ color: {C['ink']}; background: transparent; border: none; padding: 4px 8px; font-weight: 600; }}
QCalendarWidget QToolButton:hover {{ background: {C['lavender']}; border-radius: 6px; }}
QCalendarWidget QMenu {{ background: #ffffff; color: {C['text']}; }}

/* ---------- buttons ---------- */
QPushButton {{
    background: {C['lavender']}; color: #4b2f8a; border: none; border-radius: 10px;
    padding: 0 20px; min-height: 38px; font-weight: 600; }}
QPushButton:hover {{ background: {C['lavender_hover']}; }}
QPushButton:pressed {{ background: #d3caef; }}
QPushButton:disabled {{ background: #f0eef7; color: #a29cbb; }}
QPushButton:focus {{ outline: none; }}
QPushButton[variant="primary"] {{ background: {C['primary']}; color: #ffffff; }}
QPushButton[variant="primary"]:hover {{ background: {C['primary_hover']}; }}
QPushButton[variant="primary"]:pressed {{ background: {C['primary_pressed']}; }}
QPushButton[variant="primary"]:disabled {{ background: #cdbfea; color: #ffffff; }}
QPushButton[variant="danger"] {{ background: {C['danger_bg']}; color: {C['danger']}; }}
QPushButton[variant="danger"]:hover {{ background: {C['danger_hover']}; }}
QPushButton[variant="danger"]:disabled {{ background: #f8f1f2; color: #d3a3aa; }}
QPushButton[variant="segment"] {{
    background: #ffffff; color: {C['text']}; border: 1px solid {C['input_border']}; padding: 0 18px; }}
QPushButton[variant="segment"]:hover {{ background: {C['lavender']}; }}
QPushButton[variant="segment"]:checked {{ background: {C['primary']}; color: #ffffff; border-color: {C['primary']}; }}

/* ---------- tables ---------- */
QTableWidget {{
    background: #ffffff; alternate-background-color: {C['row_alt']}; color: {C['text']};
    border: none; gridline-color: transparent; outline: 0;
    selection-background-color: {C['row_sel']}; selection-color: {C['ink']}; }}
QTableWidget::item {{ padding: 0 10px; border-bottom: 1px solid #f0edf8; }}
QTableWidget::item:selected {{ background: {C['row_sel']}; color: {C['ink']}; }}
QHeaderView {{ background: {C['lavender']}; border: none; }}
QHeaderView::section {{
    background: {C['lavender']}; color: {C['ink']}; font-weight: 700; padding: 10px 10px;
    border: none; border-right: 1px solid #ffffff; }}
QTableCornerButton::section {{ background: {C['lavender']}; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #cfc7e8; border-radius: 4px; min-height: 36px; margin: 0 2px; }}
QScrollBar::handle:vertical:hover {{ background: #b3a6dc; }}
QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #cfc7e8; border-radius: 4px; min-width: 36px; margin: 2px 0; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

/* ---------- dialogs & toast ---------- */
QDialog, QMessageBox {{ background: #ffffff; }}
QMessageBox QLabel {{ color: {C['text']}; background: transparent; font-size: 10pt; min-width: 300px; }}
QMessageBox QPushButton {{ min-width: 84px; }}
QLabel#toast {{ background: {C['ink']}; color: #ffffff; border-radius: 12px; padding: 14px 20px; font-weight: 600; }}
QLabel#toast[tone="success"] {{ background: {C['success']}; color: #ffffff; }}
QLabel#toast[tone="info"] {{ background: {C['primary']}; color: #ffffff; }}
"""


def build_palette() -> QPalette:
    pal = QPalette()
    R = QPalette.ColorRole
    G = QPalette.ColorGroup
    roles = {
        R.Window: C["bg"], R.WindowText: C["text"], R.Base: "#ffffff", R.AlternateBase: C["row_alt"],
        R.Text: C["text"], R.Button: C["lavender"], R.ButtonText: "#4b2f8a", R.BrightText: "#ffffff",
        R.ToolTipBase: C["ink"], R.ToolTipText: "#ffffff", R.Highlight: C["primary"],
        R.HighlightedText: "#ffffff", R.Link: C["primary"], R.PlaceholderText: "#8f89aa",
        R.Light: "#ffffff", R.Midlight: "#f3f0fb", R.Mid: C["input_border"], R.Dark: "#b9aee0",
        R.Shadow: "#000000",
    }
    for role, color in roles.items():
        pal.setColor(role, QColor(color))
    for role in (R.Text, R.WindowText, R.ButtonText):
        pal.setColor(G.Disabled, role, QColor("#9a94b3"))
    return pal


def apply_theme(app: QApplication) -> None:
    app.setStyle("Fusion")
    hints = app.styleHints()
    if hasattr(hints, "setColorScheme"):          # Qt 6.8+: ignore Windows dark mode
        hints.setColorScheme(Qt.ColorScheme.Light)
    app.setPalette(build_palette())
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(build_stylesheet())
