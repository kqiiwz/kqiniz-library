"""
Единый стиль приложения KQINIZ LIBRARY.
Токены цветов и радиусов, QSS собирается через string.Template.
"""
from string import Template
from PyQt6.QtGui import QFontDatabase

# ──────────────────────────── ТОКЕНЫ ────────────────────────────
TOKENS = {
    # Фоны
    "BG_TOP": "#0B0820",
    "BG_BOTTOM": "#150F36",
    "BG": "#0B0820",
    "PANEL": "#1A1342",
    "SURFACE": "#211852",
    "SURFACE_HIGH": "#2A1F66",
    "SURFACE_2": "#160F38",
    # Фиолетовые
    "VIOLET": "#8B5CF6",
    "VIOLET_LIGHT": "#A78BFA",
    "VIOLET_SOFT": "#C4B5FD",
    "ACCENT_START": "#7C3AED",
    "ACCENT_END": "#C084FC",
    # Акценты
    "LIVE_ACCENT": "#E879F9",
    "AVAIL_GREEN": "#34D399",
    "BUSY_PINK": "#F472B6",
    "BLUE": "#6366F1",
    "PINK": "#F472B6",
    "CYAN": "#22D3EE",
    "DANGER": "#9F1239",
    # Текст
    "TEXT": "#F5F3FF",
    "SOFT": "#DDD6FE",
    "MUTED": "#A5A0C8",
    "DIM": "#6D668F",
    # Бордеры
    "BORDER_SUBTLE": "rgba(167, 139, 250, 0.18)",
    "BORDER_HOVER": "rgba(192, 132, 252, 0.55)",
    # Радиусы
    "WINDOW_RADIUS": "30",
    "CARD_RADIUS": "20",
    "MINI_CARD_RADIUS": "16",
    "INPUT_RADIUS": "16",
    "PILL_RADIUS": "999",
    "RAIL_WIDTH": "76",
    "RAIL_RADIUS": "38",
    "RIGHT_PANEL_WIDTH": "300",
    "DIALOG_RADIUS": "26",
}

# Прямые константы для быстрого доступа из кода
BG_TOP = TOKENS["BG_TOP"]
BG_BOTTOM = TOKENS["BG_BOTTOM"]
BG = TOKENS["BG"]
PANEL = TOKENS["PANEL"]
SURFACE = TOKENS["SURFACE"]
SURFACE_HIGH = TOKENS["SURFACE_HIGH"]
SURFACE_2 = TOKENS["SURFACE_2"]
VIOLET = TOKENS["VIOLET"]
VIOLET_LIGHT = TOKENS["VIOLET_LIGHT"]
VIOLET_SOFT = TOKENS["VIOLET_SOFT"]
ACCENT_START = TOKENS["ACCENT_START"]
ACCENT_END = TOKENS["ACCENT_END"]
LIVE_ACCENT = TOKENS["LIVE_ACCENT"]
AVAIL_GREEN = TOKENS["AVAIL_GREEN"]
BUSY_PINK = TOKENS["BUSY_PINK"]
BLUE = TOKENS["BLUE"]
PINK = TOKENS["PINK"]
CYAN = TOKENS["CYAN"]
DANGER = TOKENS["DANGER"]
TEXT = TOKENS["TEXT"]
SOFT = TOKENS["SOFT"]
MUTED = TOKENS["MUTED"]
DIM = TOKENS["DIM"]
BORDER_SUBTLE = TOKENS["BORDER_SUBTLE"]
BORDER_HOVER = TOKENS["BORDER_HOVER"]
WINDOW_RADIUS = int(TOKENS["WINDOW_RADIUS"])
CARD_RADIUS = int(TOKENS["CARD_RADIUS"])
MINI_CARD_RADIUS = int(TOKENS["MINI_CARD_RADIUS"])
INPUT_RADIUS = int(TOKENS["INPUT_RADIUS"])
PILL_RADIUS = int(TOKENS["PILL_RADIUS"])
RAIL_WIDTH = int(TOKENS["RAIL_WIDTH"])
RAIL_RADIUS = int(TOKENS["RAIL_RADIUS"])
RIGHT_PANEL_WIDTH = int(TOKENS["RIGHT_PANEL_WIDTH"])
DIALOG_RADIUS = int(TOKENS["DIALOG_RADIUS"])

HEAD_FAMILY = "Segoe UI"
HEAD_CANDIDATES = ["Bahnschrift", "Segoe UI Semibold", "Segoe UI", "Arial"]
BODY_CANDIDATES = ["Segoe UI", "Inter", "Arial"]


def pick_family(candidates):
    """Возвращает первый установленный шрифт из списка."""
    installed = set(QFontDatabase.families())
    for name in candidates:
        if name in installed:
            return name
    return candidates[-1]


_QSS_TEMPLATE = Template("""
QWidget {
color: $TEXT;
font-family: "$BODY";
font-size: 14px;
}
QMainWindow, QDialog {
background: transparent;
}
QLabel {
background: transparent;
border: none;
}
QLabel[role="h1"] {
font-family: "$HEAD";
font-size: 28px;
font-weight: 700;
color: $TEXT;
}
QLabel[role="h2"] {
font-family: "$HEAD";
font-size: 19px;
font-weight: 700;
color: $VIOLET_SOFT;
}
QLabel[role="logo"] {
font-family: "$HEAD";
font-size: 18px;
font-weight: 700;
color: $VIOLET_SOFT;
letter-spacing: 2px;
}
QLabel[role="cardtitle"] {
font-family: "$HEAD";
font-size: 16px;
font-weight: 700;
color: $TEXT;
}
QLabel[role="stat"] {
font-family: "$HEAD";
font-size: 24px;
font-weight: 700;
color: $TEXT;
}
QLabel[role="muted"] {
color: $MUTED;
font-size: 13px;
}
QLabel[role="dim"] {
color: $DIM;
font-size: 12px;
}
QLabel[role="body"] {
color: $SOFT;
font-size: 14px;
}
QLabel[role="field"] {
color: $MUTED;
font-size: 12px;
font-weight: 600;
}
QLabel[role="error"] {
color: $BUSY_PINK;
font-size: 13px;
font-weight: 600;
}
QLabel[role="crumb"] {
color: $TEXT;
font-weight: 700;
}
QLabel[role="sep"] {
color: $DIM;
}
QLabel[role="accent"] {
color: $LIVE_ACCENT;
font-size: 12px;
font-weight: 700;
}
QLabel#toast {
background: rgba(22, 15, 56, 0.96);
border: 1.5px solid $VIOLET;
border-radius: ${PILL_RADIUS}px;
padding: 11px 22px;
color: $TEXT;
font-weight: 600;
}
QPushButton {
background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 $SURFACE_HIGH, stop:1 $PANEL);
border-top: 1px solid rgba(196, 181, 253, 0.28);
border-left: 1px solid rgba(167, 139, 250, 0.18);
border-right: 1px solid rgba(167, 139, 250, 0.18);
border-bottom: 2px solid $BG_TOP;
border-radius: ${PILL_RADIUS}px;
padding: 9px 20px;
color: $TEXT;
font-weight: 600;
}
QPushButton:hover {
background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 $ACCENT_START, stop:1 $ACCENT_END);
border: 1px solid rgba(192, 132, 252, 0.70);
color: #FFFFFF;
}
QPushButton:pressed {
background: $SURFACE_2;
border-top: 2px solid $BG_TOP;
border-bottom: 1px solid rgba(167, 139, 250, 0.20);
}
QPushButton:disabled {
color: $DIM;
background: $SURFACE_2;
border: 1px solid rgba(167, 139, 250, 0.10);
}
QPushButton::menu-indicator { image: none; width: 0px; }
QPushButton[variant="primary"] {
background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 $ACCENT_START, stop:1 $ACCENT_END);
border: 1px solid rgba(245, 243, 255, 0.22);
border-bottom: 2px solid #4C1D95;
color: #FFFFFF;
}
QPushButton[variant="primary"]:hover {
background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 $VIOLET, stop:1 $LIVE_ACCENT);
border: 1px solid $ACCENT_END;
}
QPushButton[variant="primary"]:pressed { background: #6D28D9; }
QPushButton[variant="ghost"] {
background: rgba(26, 19, 66, 0.65);
border: 1px solid rgba(167, 139, 250, 0.28);
color: $VIOLET_SOFT;
}
QPushButton[variant="ghost"]:hover {
background: rgba(139, 92, 246, 0.24);
border: 1px solid rgba(192, 132, 252, 0.60);
color: $TEXT;
}
QPushButton[variant="danger"] {
background: rgba(159, 18, 57, 0.45);
border: 1px solid rgba(244, 114, 182, 0.45);
color: $BUSY_PINK;
}
QPushButton[variant="danger"]:hover {
background: $DANGER;
border: 1px solid $BUSY_PINK;
color: #FFFFFF;
}
QPushButton[variant="nav"] {
text-align: left; padding: 11px 16px; background: transparent;
border: 1px solid transparent; border-radius: 16px;
color: $MUTED; font-size: 14px;
}
QPushButton[variant="nav"]:hover {
background: rgba(139, 92, 246, 0.16);
border: 1px solid rgba(167, 139, 250, 0.28);
color: $TEXT;
}
QPushButton[variant="nav"]:checked {
background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(124, 58, 237, 0.45), stop:1 rgba(192, 132, 252, 0.25));
border: 1px solid rgba(192, 132, 252, 0.55);
color: $VIOLET_SOFT;
}
QPushButton[variant="tab"] {
background: transparent; border: none; border-radius: 10px;
padding: 8px 14px; color: $MUTED; font-weight: 600;
}
QPushButton[variant="tab"]:hover { color: $TEXT; background: rgba(139, 92, 246, 0.12); }
QPushButton[variant="tab"]:checked { color: $VIOLET_SOFT; background: transparent; }
QPushButton[variant="crumb"] {
background: transparent; border: none; color: $VIOLET_LIGHT;
padding: 2px 4px; font-weight: 600;
}
QPushButton[variant="crumb"]:hover { color: $LIVE_ACCENT; }
QPushButton[variant="icon"] {
background: rgba(22, 15, 56, 0.70);
border: 1px solid rgba(167, 139, 250, 0.18);
color: $MUTED; padding: 0; font-size: 14px; border-radius: ${PILL_RADIUS}px;
}
QPushButton[variant="icon"]:hover {
background: rgba(139, 92, 246, 0.28);
border: 1px solid rgba(192, 132, 252, 0.55);
color: $TEXT;
}
QPushButton[variant="iconclose"] {
background: rgba(22, 15, 56, 0.70);
border: 1px solid rgba(167, 139, 250, 0.18);
color: $MUTED; padding: 0; font-size: 14px; border-radius: ${PILL_RADIUS}px;
}
QPushButton[variant="iconclose"]:hover {
background: rgba(244, 114, 182, 0.28);
border: 1px solid rgba(244, 114, 182, 0.60);
color: $TEXT;
}
QLineEdit, QTextEdit, QComboBox, QDateEdit {
background-color: $SURFACE_2;
border-top: 2px solid $BG_TOP;
border-left: 1px solid rgba(167, 139, 250, 0.14);
border-right: 1px solid rgba(167, 139, 250, 0.14);
border-bottom: 1px solid rgba(196, 181, 253, 0.22);
border-radius: ${INPUT_RADIUS}px;
padding: 8px 15px;
color: $TEXT;
font-size: 14px;
selection-background-color: $ACCENT_START;
}
QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QDateEdit:focus {
border: 1.5px solid $VIOLET;
background-color: $PANEL;
}
QLineEdit:disabled { color: $DIM; background-color: #120C2E; }
QComboBox, QDateEdit { padding-right: 34px; }
QComboBox::drop-down, QDateEdit::drop-down { border: none; width: 32px; }
QComboBox::down-arrow, QDateEdit::down-arrow {
image: url($CHEVRON); width: 14px; height: 14px; margin-right: 10px;
}
QComboBox QAbstractItemView {
background: $SURFACE_2;
border: 1px solid rgba(167, 139, 250, 0.35);
border-radius: 14px;
selection-background-color: $ACCENT_START;
selection-color: #FFFFFF;
outline: 0; padding: 6px;
}
QListWidget {
background: rgba(15, 12, 40, 0.92);
border: 1px solid rgba(167, 139, 250, 0.28);
border-radius: 16px;
padding: 8px;
outline: none;
}
QListWidget::item {
background: transparent;
border: 1px solid transparent;
border-radius: 12px;
padding: 12px 14px;
margin: 3px 2px;
color: $SOFT;
min-height: 22px;
}
QListWidget::item:hover {
background: rgba(139, 92, 246, 0.18);
border: 1px solid rgba(167, 139, 250, 0.35);
color: $TEXT;
}
QListWidget::item:selected {
background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(124, 58, 237, 0.45), stop:1 rgba(192, 132, 252, 0.28));
border: 1px solid rgba(192, 132, 252, 0.55);
color: $TEXT;
}
QTableWidget {
background: transparent;
alternate-background-color: transparent;
border: none;
gridline-color: transparent;
selection-background-color: rgba(139, 92, 246, 0.34);
selection-color: $TEXT;
outline: 0;
}
QTableWidget::item {
background: rgba(33, 24, 82, 0.72);
padding: 8px 14px;
margin-top: 3px; margin-bottom: 3px;
border-top: 1px solid rgba(167, 139, 250, 0.14);
border-bottom: 1px solid rgba(11, 8, 32, 0.75);
}
QTableWidget::item:first-child {
border-top-left-radius: 16px; border-bottom-left-radius: 16px;
border-left: 1px solid rgba(167, 139, 250, 0.18);
}
QTableWidget::item:last-child {
border-top-right-radius: 16px; border-bottom-right-radius: 16px;
border-right: 1px solid rgba(167, 139, 250, 0.18);
}
QTableWidget::item:hover {
background: rgba(42, 31, 102, 0.92);
border-top: 1px solid rgba(192, 132, 252, 0.45);
}
QTableWidget::item:selected {
background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 rgba(124, 58, 237, 0.55), stop:1 rgba(192, 132, 252, 0.32));
}
QHeaderView { background: transparent; }
QHeaderView::section {
background: transparent; color: $VIOLET_SOFT; border: none;
padding: 8px 14px; font-weight: 700; font-size: 13px;
}
QHeaderView::section:hover { color: $TEXT; }
QTableCornerButton::section { background: transparent; border: none; }
QScrollArea { border: none; background: transparent; }
QScrollArea > QWidget > QWidget { background: transparent; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical {
background: rgba(167, 139, 250, 0.32); border-radius: 4px; min-height: 28px;
}
QScrollBar::handle:vertical:hover { background: $VIOLET; }
QScrollBar:horizontal { background: transparent; height: 8px; margin: 2px; }
QScrollBar::handle:horizontal {
background: rgba(167, 139, 250, 0.32); border-radius: 4px; min-width: 28px;
}
QScrollBar::handle:horizontal:hover { background: $VIOLET; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QMenu {
background-color: $PANEL;
border: 1px solid rgba(167, 139, 250, 0.32);
border-radius: 16px; padding: 8px;
}
QMenu::item {
padding: 9px 22px; border-radius: 12px; font-size: 13px; color: $TEXT;
}
QMenu::item:selected {
background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 $ACCENT_START, stop:1 $ACCENT_END);
color: #FFFFFF;
}
QMenu::separator {
height: 1px; background: rgba(167, 139, 250, 0.20); margin: 6px 10px;
}
QToolTip {
background: $PANEL; color: $TEXT;
border: 1px solid rgba(192, 132, 252, 0.55);
border-radius: 10px; padding: 6px 10px; font-size: 12px;
}
QFrame#card {
background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(42, 31, 102, 0.92), stop:1 rgba(33, 24, 82, 0.95));
border-top: 1px solid rgba(196, 181, 253, 0.26);
border-left: 1px solid rgba(167, 139, 250, 0.18);
border-right: 1px solid rgba(167, 139, 250, 0.18);
border-bottom: 2px solid $BG_TOP;
border-radius: ${CARD_RADIUS}px;
}
QFrame#card:hover {
border: 1.5px solid rgba(192, 132, 252, 0.65);
background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(52, 39, 126, 0.96), stop:1 rgba(38, 28, 94, 0.98));
}
QFrame#miniCard {
background: $SURFACE_2;
border-top: 2px solid $BG_TOP;
border-left: 1px solid rgba(167, 139, 250, 0.12);
border-right: 1px solid rgba(167, 139, 250, 0.12);
border-bottom: 1px solid rgba(196, 181, 253, 0.18);
border-radius: ${MINI_CARD_RADIUS}px;
}
QFrame#miniCard:hover { border: 1px solid rgba(167, 139, 250, 0.42); }
QFrame#statCard {
background: $SURFACE_2;
border-top: 2px solid $BG_TOP;
border-left: 1px solid rgba(167, 139, 250, 0.14);
border-right: 1px solid rgba(167, 139, 250, 0.14);
border-bottom: 1px solid rgba(196, 181, 253, 0.20);
border-radius: ${MINI_CARD_RADIUS}px;
}
QFrame#panel {
background: rgba(26, 19, 66, 0.78);
border: 1px solid rgba(167, 139, 250, 0.18);
border-radius: ${CARD_RADIUS}px;
}
QFrame#banner {
background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(124, 58, 237, 0.34), stop:0.55 rgba(33, 24, 82, 0.78), stop:1 rgba(192, 132, 252, 0.24));
border-top: 1px solid rgba(196, 181, 253, 0.32);
border-left: 1px solid rgba(167, 139, 250, 0.22);
border-right: 1px solid rgba(167, 139, 250, 0.22);
border-bottom: 2px solid $BG_TOP;
border-radius: ${CARD_RADIUS}px;
}
QFrame#railCapsule {
background: rgba(26, 19, 66, 0.88);
border-top: 1px solid rgba(196, 181, 253, 0.24);
border-left: 1px solid rgba(167, 139, 250, 0.18);
border-right: 1px solid rgba(167, 139, 250, 0.18);
border-bottom: 2px solid $BG_TOP;
border-radius: ${RAIL_RADIUS}px;
}
QFrame#rightPanel {
background: rgba(26, 19, 66, 0.84);
border-top: 1px solid rgba(196, 181, 253, 0.22);
border-left: 1px solid rgba(167, 139, 250, 0.18);
border-right: 1px solid rgba(167, 139, 250, 0.18);
border-bottom: 2px solid $BG_TOP;
border-radius: 24px;
}
QFrame#dialogCard {
background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 rgba(33, 24, 82, 0.98), stop:1 rgba(22, 15, 56, 0.99));
border: 1.5px solid rgba(192, 132, 252, 0.42);
border-radius: ${DIALOG_RADIUS}px;
}
QFrame#dialogCard[danger="true"] {
border: 1.5px solid rgba(244, 114, 182, 0.55);
}
QFrame#dialogCard[danger="true"] QLabel[role="h2"] { color: $BUSY_PINK; }
""")


def _make_chevron():
    """Рисует иконку-«шеврон» для выпадающих списков (CSS-треугольник Qt не умеет — был прямоугольник)."""
    import os
    import tempfile
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QColor, QPainter, QPainterPath, QPen, QPixmap
    path = os.path.join(tempfile.gettempdir(), "kqiniz_chevron.png")
    pm = QPixmap(14, 14)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor(VIOLET_LIGHT), 1.9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    ch = QPainterPath()
    ch.moveTo(3, 5)
    ch.lineTo(7, 9)
    ch.lineTo(11, 5)
    p.drawPath(ch)
    p.end()
    pm.save(path, "PNG")
    return path.replace("\\", "/")


def build_qss(head_family, body_family):
    return _QSS_TEMPLATE.substitute(
        HEAD=head_family, BODY=body_family, CHEVRON=_make_chevron(),
        **{k: str(v) for k, v in TOKENS.items()}
    )