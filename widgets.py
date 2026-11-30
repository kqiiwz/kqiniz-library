"""Общие виджеты и анимации KQINIZ LIBRARY (используются во всех окнах)."""
import math
import os
import random
from PyQt6.QtCore import (QEasingCurve, QParallelAnimationGroup, QPoint, QPointF,
                          QPropertyAnimation, QRectF, QSize, Qt, QTimer, QVariantAnimation,
                          pyqtSignal)
from PyQt6.QtGui import (QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen,
                         QPixmap, QRadialGradient, QImageReader, QIcon)
from PyQt6.QtWidgets import (QButtonGroup, QDialog, QFrame, QGraphicsDropShadowEffect,
                             QGraphicsOpacityEffect, QHBoxLayout, QLabel, QLineEdit, QMenu,
                             QPushButton, QSizePolicy, QVBoxLayout, QWidget)
import database as db
import ui_styles as S

# ──────────────────────────── КЭШ PIXMAP ────────────────────────────
_PIXMAP_CACHE = {}


def get_cached_pixmap(path: str, w: int, h: int) -> QPixmap:
    """АНИМАЦИЯ: кэш QPixmap по (путь, ширина, высота)."""
    key = ("file", path, w, h)
    if key in _PIXMAP_CACHE:
        return _PIXMAP_CACHE[key]
    pm = QPixmap(path)
    if pm.isNull():
        return QPixmap()
    scaled = pm.scaled(w, h, Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                       Qt.TransformationMode.SmoothTransformation)
    _PIXMAP_CACHE[key] = scaled
    if len(_PIXMAP_CACHE) > 220:
        _PIXMAP_CACHE.pop(next(iter(_PIXMAP_CACHE)))
    return scaled


def _title_hash_colors(title: str):
    """Фиолетовая пара цветов по хэшу названия."""
    h = 0
    for ch in (title or "K"):
        h = (h * 33 + ord(ch)) & 0xFFFFFFFF
    # Базовые оттенки фиолетовой гаммы
    palette = [
        (QColor("#312E81"), QColor("#7C3AED")),
        (QColor("#4C1D95"), QColor("#A78BFA")),
        (QColor("#5B21B6"), QColor("#C084FC")),
        (QColor("#3730A3"), QColor("#8B5CF6")),
        (QColor("#1E1B4B"), QColor("#6366F1")),
        (QColor("#581C87"), QColor("#E879F9")),
        (QColor("#2E1065"), QColor("#9333EA")),
        (QColor("#3B0764"), QColor("#D946EF")),
    ]
    return palette[h % len(palette)]


def make_placeholder_cover(title: str, kind: str, w: int, h: int) -> QPixmap:
    """Программная обложка-заглушка: градиент + буква + бейдж КНИГА/ФИЛЬМ."""
    key = ("ph", title or "", kind or "", w, h)
    if key in _PIXMAP_CACHE:
        return _PIXMAP_CACHE[key]
    pm = QPixmap(max(1, w), max(1, h))
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    c1, c2 = _title_hash_colors(title)
    grad = QLinearGradient(0, 0, w, h)
    grad.setColorAt(0.0, c1)
    grad.setColorAt(1.0, c2)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, w, h), 12, 12)
    p.fillPath(path, QBrush(grad))
    # Крупная первая буква
    letter = (title or "?").strip()[:1].upper() or "?"
    font = QFont(S.HEAD_FAMILY if hasattr(S, "HEAD_FAMILY") else "Segoe UI")
    font.setPixelSize(max(28, int(min(w, h) * 0.42)))
    font.setBold(True)
    p.setFont(font)
    p.setPen(QColor(255, 255, 255, 230))
    p.drawText(QRectF(0, h * 0.12, w, h * 0.55), Qt.AlignmentFlag.AlignCenter, letter)
    # Бейдж типа
    badge = "ФИЛЬМ" if kind == "Фильм" else "КНИГА"
    bf = QFont("Segoe UI")
    bf.setPixelSize(max(9, int(min(w, h) * 0.08)))
    bf.setBold(True)
    p.setFont(bf)
    br = QRectF(10, h - 28, w - 20, 18)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(0, 0, 0, 90))
    p.drawRoundedRect(br, 8, 8)
    p.setPen(QColor(S.TEXT))
    p.drawText(br, Qt.AlignmentFlag.AlignCenter, badge)
    p.end()
    _PIXMAP_CACHE[key] = pm
    if len(_PIXMAP_CACHE) > 220:
        _PIXMAP_CACHE.pop(next(iter(_PIXMAP_CACHE)))
    return pm


def cover_pixmap(item, w: int, h: int) -> QPixmap:
    """Реальный постер или программная заглушка (из кэша)."""
    path = db.resolve_poster_path(getattr(item, "poster_path", None))
    if path and os.path.isfile(path):
        pm = get_cached_pixmap(path, w, h)
        if not pm.isNull():
            return pm
    return make_placeholder_cover(
        getattr(item, "title", "") or "",
        getattr(item, "kind", "") or "Книга",
        w, h,
    )


# ────────────────────────── вспомогательное ─────────────────────────
def lbl(text="", role=None, wrap=False):
    """Создаёт QLabel с ролью оформления из ui_styles."""
    label = QLabel(text)
    if role:
        label.setProperty("role", role)
    label.setWordWrap(wrap)
    return label


def _safe_delete_later(w):
    """Безопасно вызвать deleteLater у виджета (если он ещё жив)."""
    if w is None:
        return
    try:
        w.deleteLater()
    except RuntimeError:
        # C++-объект уже уничтожен
        pass


def _defer(owner, fn):
    """Выполнить fn на следующем витке цикла событий."""
    # owner может быть уже уничтожен — тогда таймер без родителя
    try:
        alive = owner is not None and shiboken6_is_valid(owner)
    except Exception:
        alive = owner is not None
    t = QTimer(owner if alive else None)
    t.setSingleShot(True)

    def _run():
        try:
            fn()
        except (RuntimeError, AttributeError, TypeError):
            pass
        # таймер без родителя нужно удалить вручную
        if t.parent() is None:
            t.deleteLater()

    t.timeout.connect(_run)
    t.start(0)


def shiboken6_is_valid(obj):
    """Проверка, что Qt-объект ещё не уничтожен."""
    try:
        from shiboken6 import isValid
        return isValid(obj)
    except Exception:
        try:
            # fallback: любое обращение к metaObject
            obj.metaObject()
            return True
        except Exception:
            return False


def _draw_linear_icon(p: QPainter, kind: str, rect: QRectF, color: QColor, pen_width: float = 1.8):
    """Рисует минималистичные линейные иконки через QPainterPath."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(color, pen_width, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    cx, cy = rect.center().x(), rect.center().y()
    w, h = rect.width(), rect.height()
    r = min(w, h) * 0.42
    if kind == "logo":
        draw_brand_logo(p, rect)
    elif kind == "home":
        path = QPainterPath()
        path.moveTo(cx - r, cy - r * 0.1)
        path.lineTo(cx, cy - r)
        path.lineTo(cx + r, cy - r * 0.1)
        path.moveTo(cx - r * 0.72, cy - r * 0.25)
        path.lineTo(cx - r * 0.72, cy + r * 0.85)
        path.lineTo(cx + r * 0.72, cy + r * 0.85)
        path.lineTo(cx + r * 0.72, cy - r * 0.25)
        p.drawPath(path)
    elif kind == "catalog":
        step = r * 0.52
        box = r * 0.68
        for dx in (-step, step):
            for dy in (-step, step):
                p.drawRoundedRect(QRectF(cx + dx - box / 2, cy + dy - box / 2, box, box), 3, 3)
    elif kind == "loans":
        path = QPainterPath()
        path.moveTo(cx - r * 0.85, cy - r * 0.35)
        path.lineTo(cx + r * 0.85, cy - r * 0.35)
        path.lineTo(cx + r * 0.45, cy - r * 0.75)
        path.moveTo(cx + r * 0.85, cy + r * 0.35)
        path.lineTo(cx - r * 0.85, cy + r * 0.35)
        path.lineTo(cx - r * 0.45, cy + r * 0.75)
        p.drawPath(path)
    elif kind == "reports":
        p.drawLine(QPointF(cx - r * 0.6, cy + r * 0.75), QPointF(cx - r * 0.6, cy + r * 0.1))
        p.drawLine(QPointF(cx, cy + r * 0.75), QPointF(cx, cy - r * 0.55))
        p.drawLine(QPointF(cx + r * 0.6, cy + r * 0.75), QPointF(cx + r * 0.6, cy - r * 0.15))
    elif kind == "users":
        p.drawEllipse(QPointF(cx, cy - r * 0.32), r * 0.38, r * 0.38)
        arc = QPainterPath()
        arc.moveTo(cx - r * 0.78, cy + r * 0.82)
        arc.quadTo(cx, cy + r * 0.2, cx + r * 0.78, cy + r * 0.82)
        p.drawPath(arc)
    elif kind == "categories":
        path = QPainterPath()
        path.moveTo(cx, cy - r * 0.85)
        path.lineTo(cx + r * 0.85, cy)
        path.lineTo(cx, cy + r * 0.85)
        path.lineTo(cx - r * 0.85, cy)
        path.closeSubpath()
        p.drawPath(path)
    elif kind == "journal":
        for dy in (-r * 0.5, 0.0, r * 0.5):
            p.drawLine(QPointF(cx - r * 0.7, cy + dy), QPointF(cx + r * 0.7, cy + dy))
    elif kind == "contacts":
        box = QRectF(cx - r * 0.85, cy - r * 0.6, r * 1.7, r * 1.2)
        p.drawRoundedRect(box, 3, 3)
        path = QPainterPath()
        path.moveTo(box.left() + 2, box.top() + 2)
        path.lineTo(cx, cy + r * 0.1)
        path.lineTo(box.right() - 2, box.top() + 2)
        p.drawPath(path)
    elif kind == "logout":
        path = QPainterPath()
        path.moveTo(cx, cy - r * 0.85)
        path.lineTo(cx - r * 0.75, cy - r * 0.85)
        path.lineTo(cx - r * 0.75, cy + r * 0.85)
        path.lineTo(cx, cy + r * 0.85)
        path.moveTo(cx - r * 0.2, cy)
        path.lineTo(cx + r * 0.85, cy)
        path.lineTo(cx + r * 0.45, cy - r * 0.4)
        path.moveTo(cx + r * 0.85, cy)
        path.lineTo(cx + r * 0.45, cy + r * 0.4)
        p.drawPath(path)
    elif kind == "bell":
        path = QPainterPath()
        path.moveTo(cx - r * 0.65, cy + r * 0.35)
        path.lineTo(cx - r * 0.5, cy - r * 0.25)
        path.quadTo(cx - r * 0.5, cy - r * 0.8, cx, cy - r * 0.8)
        path.quadTo(cx + r * 0.5, cy - r * 0.8, cx + r * 0.5, cy - r * 0.25)
        path.lineTo(cx + r * 0.65, cy + r * 0.35)
        path.closeSubpath()
        p.drawPath(path)
        p.drawLine(QPointF(cx - r * 0.22, cy + r * 0.65), QPointF(cx + r * 0.22, cy + r * 0.65))
    elif kind in ("eye", "eye_off"):
        eye = QPainterPath()
        eye.moveTo(cx - r * 1.05, cy)
        eye.quadTo(cx, cy - r * 1.15, cx + r * 1.05, cy)
        eye.quadTo(cx, cy + r * 1.15, cx - r * 1.05, cy)
        eye.closeSubpath()
        p.drawPath(eye)
        p.drawEllipse(QPointF(cx, cy), r * 0.34, r * 0.34)
        if kind == "eye_off":
            p.setPen(QPen(color, pen_width + 0.4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            p.drawLine(QPointF(cx - r * 0.9, cy - r * 0.9), QPointF(cx + r * 0.9, cy + r * 0.9))
    elif kind == "lock":
        p.drawRoundedRect(QRectF(cx - r * 0.75, cy - r * 0.05, r * 1.5, r * 1.0), 3, 3)
        sh = QPainterPath()
        sh.moveTo(cx - r * 0.45, cy - r * 0.05)
        sh.lineTo(cx - r * 0.45, cy - r * 0.42)
        sh.cubicTo(cx - r * 0.45, cy - r * 1.05, cx + r * 0.45, cy - r * 1.05, cx + r * 0.45, cy - r * 0.42)
        sh.lineTo(cx + r * 0.45, cy - r * 0.05)
        p.drawPath(sh)
        p.drawPoint(QPointF(cx, cy + r * 0.42))
    elif kind == "search":
        p.drawEllipse(QPointF(cx - r * 0.15, cy - r * 0.15), r * 0.55, r * 0.55)
        p.drawLine(QPointF(cx + r * 0.26, cy + r * 0.26), QPointF(cx + r * 0.78, cy + r * 0.78))
    p.restore()


def draw_brand_logo(p: QPainter, rect: QRectF, glow: float = 0.0):
    """Логотип: фиолетовый значок с раскрытой книгой и искрой."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    side = min(rect.width(), rect.height())
    x0, y0 = rect.center().x() - side / 2, rect.center().y() - side / 2
    box = QRectF(x0, y0, side, side)
    cx, cy = box.center().x(), box.center().y() + side * 0.04
    if glow > 0:
        g = QRadialGradient(box.center(), side * 0.82)
        c = QColor(S.LIVE_ACCENT)
        c.setAlpha(int(110 * glow))
        g.setColorAt(0.55, c)
        c0 = QColor(c)
        c0.setAlpha(0)
        g.setColorAt(1.0, c0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(g))
        p.drawEllipse(box.center(), side * 0.82, side * 0.82)
    # значок
    grad = QLinearGradient(box.topLeft(), box.bottomRight())
    grad.setColorAt(0.0, QColor(S.ACCENT_START))
    grad.setColorAt(1.0, QColor(S.ACCENT_END))
    badge = QPainterPath()
    badge.addRoundedRect(box, side * 0.30, side * 0.30)
    p.fillPath(badge, QBrush(grad))
    p.setPen(QPen(QColor(255, 255, 255, 80), max(1.0, side * 0.025)))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawPath(badge)
    # раскрытая книга
    s = side
    book = QPainterPath()
    book.moveTo(cx, cy - 0.14 * s)
    book.quadTo(cx - 0.15 * s, cy - 0.26 * s, cx - 0.30 * s, cy - 0.20 * s)
    book.lineTo(cx - 0.30 * s, cy + 0.18 * s)
    book.quadTo(cx - 0.15 * s, cy + 0.12 * s, cx, cy + 0.24 * s)
    book.quadTo(cx + 0.15 * s, cy + 0.12 * s, cx + 0.30 * s, cy + 0.18 * s)
    book.lineTo(cx + 0.30 * s, cy - 0.20 * s)
    book.quadTo(cx + 0.15 * s, cy - 0.26 * s, cx, cy - 0.14 * s)
    book.closeSubpath()
    p.setPen(QPen(QColor("#FFFFFF"), max(1.5, s * 0.055), Qt.PenStyle.SolidLine,
                  Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(QColor(255, 255, 255, 46))
    p.drawPath(book)
    p.drawLine(QPointF(cx, cy - 0.14 * s), QPointF(cx, cy + 0.24 * s))
    # искра
    sx, sy, sr = cx + 0.27 * s, cy - 0.33 * s, 0.085 * s
    star = QPainterPath()
    for i, (dx, dy) in enumerate(((0, -1), (0.28, -0.28), (1, 0), (0.28, 0.28),
                                  (0, 1), (-0.28, 0.28), (-1, 0), (-0.28, -0.28))):
        pt = QPointF(sx + dx * sr, sy + dy * sr)
        star.moveTo(pt) if i == 0 else star.lineTo(pt)
    star.closeSubpath()
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor("#FFFFFF"))
    p.drawPath(star)
    p.restore()


def logo_pixmap(size: int) -> QPixmap:
    """Логотип как QPixmap (для иконки кнопки в шапке), чёткий на HiDPI."""
    pm = QPixmap(size * 2, size * 2)
    pm.setDevicePixelRatio(2.0)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    draw_brand_logo(p, QRectF(1, 1, size - 2, size - 2))
    p.end()
    return pm


def icon_from_kind(kind: str, color: str, size: int = 20) -> QIcon:
    """Линейная иконка из набора _draw_linear_icon как QIcon."""
    pm = QPixmap(size * 2, size * 2)
    pm.setDevicePixelRatio(2.0)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    _draw_linear_icon(p, kind, QRectF(0, 0, size, size), QColor(color), pen_width=1.7)
    p.end()
    return QIcon(pm)


def add_password_eye(edit: QLineEdit):
    """Кнопка-«глазик» внутри поля пароля: показать / скрыть."""
    icon_show = icon_from_kind("eye", S.MUTED, 20)
    icon_hide = icon_from_kind("eye_off", S.VIOLET_SOFT, 20)
    act = edit.addAction(icon_show, QLineEdit.ActionPosition.TrailingPosition)
    act.setToolTip("Показать пароль")

    def toggle():
        hidden = edit.echoMode() == QLineEdit.EchoMode.Password
        edit.setEchoMode(QLineEdit.EchoMode.Normal if hidden else QLineEdit.EchoMode.Password)
        act.setIcon(icon_hide if hidden else icon_show)
        act.setToolTip("Скрыть пароль" if hidden else "Показать пароль")

    act.triggered.connect(toggle)
    return act


class LogoMark(QWidget):
    """Виджет-логотип. animated=True — мягкое «дыхание» свечения."""
    clicked = pyqtSignal()

    def __init__(self, size=48, animated=False, parent=None):
        super().__init__(parent)
        self.setFixedSize(size, size)
        self._glow = 0.0
        self._anim = None
        if animated:
            self._anim = QVariantAnimation(self)
            self._anim.setDuration(2800)
            self._anim.setStartValue(0.0)
            self._anim.setEndValue(1.0)
            self._anim.setLoopCount(-1)
            self._anim.valueChanged.connect(self._on_anim)
        else:
            self.setCursor(Qt.CursorShape.PointingHandCursor)

    def _on_anim(self, v):
        self._glow = 0.5 + 0.5 * math.sin(2 * math.pi * float(v))
        self.update()

    def showEvent(self, e):
        super().showEvent(e)
        if self._anim:
            self._anim.start()

    def hideEvent(self, e):
        super().hideEvent(e)
        if self._anim:
            self._anim.stop()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        pad = self.width() * (0.20 if self._anim else 0.04)
        draw_brand_logo(p, QRectF(pad, pad, self.width() - 2 * pad, self.height() - 2 * pad),
                        glow=self._glow if self._anim else 0.0)


def crossfade(parent, pixmap, duration=320):
    """АНИМАЦИЯ ПЕРЕХОДА между экранами."""
    ov = QLabel(parent)
    ov.setPixmap(pixmap)
    ov.setGeometry(0, 0, parent.width(), parent.height())
    ov.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    eff = QGraphicsOpacityEffect(ov)
    eff.setOpacity(1.0)
    ov.setGraphicsEffect(eff)
    group = QParallelAnimationGroup(ov)
    fade = QPropertyAnimation(eff, b"opacity", group)
    fade.setDuration(duration)
    fade.setStartValue(1.0)
    fade.setEndValue(0.0)
    fade.setEasingCurve(QEasingCurve.Type.InOutCubic)
    slide = QPropertyAnimation(ov, b"pos", group)
    slide.setDuration(duration)
    slide.setStartValue(QPoint(0, 0))
    slide.setEndValue(QPoint(-12, 0))
    slide.setEasingCurve(QEasingCurve.Type.OutCubic)
    group.addAnimation(fade)
    group.addAnimation(slide)
    group.finished.connect(lambda: _defer(parent, lambda: _safe_delete_later(ov)))
    ov.show()
    ov.raise_()
    group.start()


# ────────────────────────── анимированный фон ─────────────────────────
class AnimatedBackground(QWidget):
    """АНИМАЦИЯ ФОНА: плавные фиолетовые туманности, мерцающие звёзды и частицы."""

    def __init__(self, parent=None, radius=S.WINDOW_RADIUS):
        super().__init__(parent)
        self.radius = radius
        self.t = 0.0
        self.stars = []
        self.particles = []
        self._nebula_cache = None
        self._nebula_size = None
        self.timer = QTimer(self)
        self.timer.setInterval(33)
        self.timer.timeout.connect(self._tick)

    def showEvent(self, e):
        super().showEvent(e)
        self.timer.start()

    def hideEvent(self, e):
        super().hideEvent(e)
        self.timer.stop()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        w, h = max(self.width(), 1), max(self.height(), 1)
        rnd = random.Random(7)
        self.stars = [(rnd.uniform(0, w), rnd.uniform(0, h), rnd.uniform(0.6, 1.6), rnd.uniform(0, 6.28))
                      for _ in range(int(w * h / 11000))]
        colors = [QColor(S.VIOLET), QColor(S.VIOLET_LIGHT), QColor(S.LIVE_ACCENT)]
        self.particles = [{
            "x": random.uniform(0, w), "y": random.uniform(0, h),
            "s": random.uniform(2, 4.5), "vx": random.uniform(-0.3, 0.3), "vy": random.uniform(-0.6, -0.15),
            "a": random.randint(45, 130), "c": random.choice(colors)
        } for _ in range(30)]
        # Кэшируем статичные туманности
        self._nebula_cache = None
        self._nebula_size = (w, h)

    def _render_nebulae(self, w, h):
        """Рендерит туманности один раз в QPixmap."""
        pm = QPixmap(w, h)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for cx, cy, r, color, ph in (
            (0.20, 0.26, 0.44, QColor(139, 92, 246, 48), 0.0),
            (0.80, 0.72, 0.46, QColor(232, 121, 249, 34), 2.1),
            (0.55, 0.16, 0.36, QColor(167, 139, 250, 38), 4.2),
        ):
            x = w * cx
            y = h * cy
            rad = max(w, h) * r
            g = QRadialGradient(QPointF(x, y), rad)
            g.setColorAt(0, color)
            c2 = QColor(color)
            c2.setAlpha(0)
            g.setColorAt(1, c2)
            p.fillRect(pm.rect(), QBrush(g))
        p.end()
        return pm

    def _tick(self):
        self.t += 0.03
        w, h = self.width(), self.height()
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            if p["y"] < -5:
                p["y"], p["x"] = h + 5, random.uniform(0, w)
            p["x"] %= max(w, 1)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        rect = QRectF(self.rect())
        if self.radius:
            path = QPainterPath()
            path.addRoundedRect(rect.adjusted(0.5, 0.5, -0.5, -0.5), self.radius, self.radius)
            p.setClipPath(path)
        # Вертикальный градиент окна
        sky = QLinearGradient(0, 0, 0, h)
        sky.setColorAt(0.0, QColor(S.BG_TOP))
        sky.setColorAt(1.0, QColor(S.BG_BOTTOM))
        p.fillRect(self.rect(), sky)
        # Туманности из кэша
        if self._nebula_cache is None or self._nebula_size != (w, h):
            self._nebula_cache = self._render_nebulae(w, h)
        if self._nebula_cache:
            p.drawPixmap(0, 0, self._nebula_cache)
        # Мерцающие звёзды
        p.setPen(Qt.PenStyle.NoPen)
        for x, y, r, ph in self.stars:
            a = int(45 + 95 * (0.5 + 0.5 * math.sin(self.t * 1.5 + ph)))
            p.setBrush(QColor(216, 204, 255, a))
            p.drawEllipse(QPointF(x, y), r, r)
        # Плывущие частицы
        for q in self.particles:
            c = QColor(q["c"])
            c.setAlpha(q["a"])
            p.setBrush(c)
            p.drawEllipse(QRectF(q["x"], q["y"], q["s"], q["s"]))
        # Тонкая неоморфная окантовка
        if self.radius:
            p.setClipping(False)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.setPen(QPen(QColor(167, 139, 250, 55), 1.2))
            p.drawRoundedRect(rect.adjusted(0.6, 0.6, -0.6, -0.6), self.radius, self.radius)


# ────────────────────────── кнопка с анимацией ─────────────────────────
class AnimatedButton(QPushButton):
    """АНИМАЦИЯ КНОПКИ: плавное фиолетовое свечение при наведении."""

    def __init__(self, text="", variant=None, parent=None):
        super().__init__(text, parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAutoDefault(False)
        if variant:
            self.setProperty("variant", variant)
        self._fx = None
        self._anim = None

    def _ensure_effect(self):
        if self._fx is None:
            glow = QColor(S.BUSY_PINK if self.property("variant") == "danger"
                          else S.ACCENT_END if self.property("variant") == "primary"
                          else S.VIOLET)
            glow.setAlpha(190)
            self._fx = QGraphicsDropShadowEffect(self)
            self._fx.setBlurRadius(0)
            self._fx.setOffset(0, 0)
            self._fx.setColor(glow)
            self._anim = QPropertyAnimation(self._fx, b"blurRadius", self)
            self._anim.setDuration(180)
            self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)

    def _glow_to(self, value):
        self._ensure_effect()
        self._anim.stop()
        try:
            self._anim.finished.disconnect(self._clear_effect)
        except TypeError:
            pass
        self._anim.setStartValue(self._fx.blurRadius())
        self._anim.setEndValue(value)
        # При уходе снимаем эффект после завершения анимации
        if value == 0:
            self._anim.finished.connect(self._clear_effect)
        self.setGraphicsEffect(self._fx)
        self._anim.start()

    def _clear_effect(self):
        try:
            self._anim.finished.disconnect(self._clear_effect)
        except TypeError:
            pass
        if self._fx and self._fx.blurRadius() <= 0.5:
            self.setGraphicsEffect(None)
            self._fx = None
            self._anim = None

    def enterEvent(self, e):
        super().enterEvent(e)
        if self.isEnabled():
            self._glow_to(24)

    def leaveEvent(self, e):
        super().leaveEvent(e)
        self._glow_to(0)

    def mousePressEvent(self, e):
        if self.isEnabled():
            self._glow_to(4)
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        super().mouseReleaseEvent(e)
        self._glow_to(24 if self.underMouse() else 0)


# ────────────────────────── иконочная кнопка левой капсулы ─────────────────────────
class IconNavButton(QPushButton):
    """Круглая иконочная кнопка навигации для левой вертикальной капсулы."""

    def __init__(self, icon_kind: str, tooltip_text: str, parent=None):
        super().__init__(parent)
        self.icon_kind = icon_kind
        self.setToolTip(tooltip_text)
        self.setCheckable(True)
        self.setFixedSize(56, 48)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._hover_t = 0.0
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(180)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(self._on_anim)

    def _on_anim(self, val):
        self._hover_t = float(val)
        self.update()

    def enterEvent(self, e):
        super().enterEvent(e)
        self._anim.stop()
        self._anim.setStartValue(self._hover_t)
        self._anim.setEndValue(1.0)
        self._anim.start()

    def leaveEvent(self, e):
        super().leaveEvent(e)
        self._anim.stop()
        self._anim.setStartValue(self._hover_t)
        self._anim.setEndValue(0.0)
        self._anim.start()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        active = self.isChecked()
        strength = 1.0 if active else self._hover_t
        if strength > 0.01:
            circle = QRectF(8, 4, self.width() - 16, self.height() - 8)
            glow = QRadialGradient(circle.center(), circle.width() * 0.65)
            c_in = QColor(139, 92, 246, int(95 * strength))
            c_out = QColor(139, 92, 246, 0)
            glow.setColorAt(0.0, c_in)
            glow.setColorAt(1.0, c_out)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(glow))
            p.drawEllipse(circle.adjusted(-4, -4, 4, 4))
            bg = QColor(42, 31, 102, int(210 * strength))
            p.setBrush(bg)
            p.setPen(QPen(QColor(192, 132, 252, int(130 * strength)), 1.0))
            p.drawRoundedRect(circle, 16, 16)
        if active:
            ind = QPainterPath()
            ind.addRoundedRect(QRectF(0, 11, 3.5, self.height() - 22), 2, 2)
            grad = QLinearGradient(0, 11, 0, self.height() - 11)
            grad.setColorAt(0.0, QColor(S.ACCENT_START))
            grad.setColorAt(1.0, QColor(S.ACCENT_END))
            p.fillPath(ind, QBrush(grad))
        icon_color = QColor(S.VIOLET_SOFT if active else (S.TEXT if self._hover_t > 0.3 else S.MUTED))
        icon_rect = QRectF((self.width() - 22) / 2, (self.height() - 22) / 2, 22, 22)
        _draw_linear_icon(p, self.icon_kind, icon_rect, icon_color, pen_width=1.9 if active else 1.7)


# ────────────────────────── круглый аватар с инициалами ─────────────────────────
class AvatarBubble(QWidget):
    """Круглый градиентный аватар с инициалами и опциональным розовым бейджем-счётчиком."""
    clicked = pyqtSignal()

    def __init__(self, username: str, size: int = 56, badge_count: int = 0,
                 clickable: bool = True, parent=None):
        super().__init__(parent)
        self.username = (username or "?").strip()
        self.avatar_size = size
        self.badge_count = badge_count
        self.clickable = clickable
        self._hovered = False
        self.setFixedSize(size + 6, size + 6)
        if clickable:
            self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_user(self, username: str, badge_count: int = 0):
        self.username = (username or "?").strip()
        self.badge_count = badge_count
        self.update()

    def enterEvent(self, e):
        super().enterEvent(e)
        self._hovered = True
        self.update()

    def leaveEvent(self, e):
        super().leaveEvent(e)
        self._hovered = False
        self.update()

    def mouseReleaseEvent(self, e):
        if self.clickable and e.button() == Qt.MouseButton.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
        super().mouseReleaseEvent(e)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        s = self.avatar_size
        rect = QRectF(3, 3, s, s)
        h = sum(ord(ch) for ch in self.username) % 3
        pairs = [
            (S.ACCENT_START, S.ACCENT_END),
            (S.VIOLET, S.LIVE_ACCENT),
            ("#5B21B6", S.VIOLET_LIGHT),
        ]
        c1, c2 = pairs[h]
        grad = QLinearGradient(rect.topLeft(), rect.bottomRight())
        grad.setColorAt(0.0, QColor(c1))
        grad.setColorAt(1.0, QColor(c2))
        p.setBrush(QBrush(grad))
        border_col = QColor(S.TEXT if self._hovered else S.VIOLET_SOFT)
        border_col.setAlpha(210 if self._hovered else 110)
        p.setPen(QPen(border_col, 1.8))
        p.drawEllipse(rect)
        initials = self.username[:2].upper()
        f = QFont(S.HEAD_FAMILY, max(11, int(s * 0.28)), QFont.Weight.Bold)
        p.setFont(f)
        p.setPen(QColor(S.TEXT))
        p.drawText(rect, Qt.AlignmentFlag.AlignCenter, initials)
        if self.badge_count > 0:
            br = max(18, int(s * 0.34))
            badge_rect = QRectF(rect.right() - br + 2, rect.bottom() - br + 2, br, br)
            p.setBrush(QColor(S.LIVE_ACCENT))
            p.setPen(QPen(QColor(S.BG_TOP), 1.8))
            p.drawEllipse(badge_rect)
            bf = QFont(S.HEAD_FAMILY, max(8, int(br * 0.46)), QFont.Weight.Bold)
            p.setFont(bf)
            p.setPen(QColor("#FFFFFF"))
            p.drawText(badge_rect, Qt.AlignmentFlag.AlignCenter, str(self.badge_count))


# ────────────────────────── спарклайн для мини-статистики ─────────────────────────
class Sparkline(QWidget):
    """Плавная кривая спарклайна с градиентным свечением."""

    def __init__(self, points=None, color=S.VIOLET_LIGHT, parent=None):
        super().__init__(parent)
        self.points = list(points or [0.3, 0.55, 0.42, 0.78, 0.65, 0.92])
        self.line_color = QColor(color)
        self.setMinimumSize(74, 34)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_points(self, points):
        if points:
            self.points = list(points)
            self.update()

    def paintEvent(self, e):
        if len(self.points) < 2:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width() - 8, self.height() - 8
        if w <= 4 or h <= 4:
            return
        lo, hi = min(self.points), max(self.points)
        span = (hi - lo) or 1.0
        coords = []
        for i, v in enumerate(self.points):
            x = 4 + (w * i / (len(self.points) - 1))
            norm = (v - lo) / span
            y = 4 + h * (1.0 - (0.18 + 0.68 * norm))
            coords.append(QPointF(x, y))
        path = QPainterPath(coords[0])
        for i in range(len(coords) - 1):
            p0, p1 = coords[i], coords[i + 1]
            mid_x = (p0.x() + p1.x()) / 2.0
            path.cubicTo(QPointF(mid_x, p0.y()), QPointF(mid_x, p1.y()), p1)
        fill_path = QPainterPath(path)
        fill_path.lineTo(coords[-1].x(), self.height() - 2)
        fill_path.lineTo(coords[0].x(), self.height() - 2)
        fill_path.closeSubpath()
        grad = QLinearGradient(0, 0, 0, self.height())
        c_top = QColor(self.line_color)
        c_top.setAlpha(75)
        c_bot = QColor(self.line_color)
        c_bot.setAlpha(0)
        grad.setColorAt(0.0, c_top)
        grad.setColorAt(1.0, c_bot)
        p.fillPath(fill_path, QBrush(grad))
        pen = QPen(self.line_color, 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        p.setBrush(QColor(S.TEXT))
        p.setPen(QPen(self.line_color, 2.0))
        p.drawEllipse(coords[-1], 3.0, 3.0)


# ────────────────────────── радарная диаграмма по категориям ─────────────────────────
class RadarChart(QWidget):
    """Радар по категориям: серии «Позиций» и «Выдач».
    Если категорий < 3 — столбчатая мини-диаграмма."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.axes = []
        self.items_vals = []   # позиции
        self.loans_vals = []   # выдачи
        self.setMinimumHeight(210)

    def set_data(self, labels, items_values, loans_values=None):
        self.axes = list(labels)
        self.items_vals = [max(0.0, float(v)) for v in items_values]
        if loans_values is not None:
            self.loans_vals = [max(0.0, float(v)) for v in loans_values]
        else:
            self.loans_vals = [0.0] * len(self.items_vals)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        leg_font = QFont(S.BODY_CANDIDATES[0], 9)
        p.setFont(leg_font)
        cx_top = self.width() / 2.0
        # Легенда
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(S.ACCENT_END))
        p.drawEllipse(QPointF(cx_top - 72, 10), 4, 4)
        p.setPen(QColor(S.TEXT))
        p.drawText(QRectF(cx_top - 64, 2, 56, 16), Qt.AlignmentFlag.AlignVCenter, "Позиций")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(S.LIVE_ACCENT))
        p.drawEllipse(QPointF(cx_top + 12, 10), 4, 4)
        p.setPen(QColor(S.MUTED))
        p.drawText(QRectF(cx_top + 20, 2, 56, 16), Qt.AlignmentFlag.AlignVCenter, "Выдач")

        n = len(self.axes)
        if n == 0:
            p.setPen(QColor(S.MUTED))
            p.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Нет категорий")
            return

        # Меньше 3 категорий — столбчатая диаграмма
        if n < 3:
            self._paint_bars(p)
            return

        cx = self.width() / 2.0
        cy = (self.height() + 20) / 2.0
        radius = min(self.width() * 0.31, (self.height() - 36) * 0.36)
        if radius <= 16:
            return
        max_val = max(max(self.items_vals, default=1.0), max(self.loans_vals, default=1.0), 1.0)
        grid_pen = QPen(QColor(167, 139, 250, 38), 1.0)
        p.setPen(grid_pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for ring in range(1, 5):
            rr = radius * (ring / 4.0)
            poly = QPainterPath()
            for i in range(n):
                ang = -math.pi / 2 + (2 * math.pi * i / n)
                pt = QPointF(cx + rr * math.cos(ang), cy + rr * math.sin(ang))
                if i == 0:
                    poly.moveTo(pt)
                else:
                    poly.lineTo(pt)
            poly.closeSubpath()
            p.drawPath(poly)
        lbl_font = QFont(S.BODY_CANDIDATES[0], 8)
        p.setFont(lbl_font)
        for i, name in enumerate(self.axes):
            ang = -math.pi / 2 + (2 * math.pi * i / n)
            end = QPointF(cx + radius * math.cos(ang), cy + radius * math.sin(ang))
            p.setPen(QPen(QColor(167, 139, 250, 45), 1.0))
            p.drawLine(QPointF(cx, cy), end)
            lx = cx + (radius + 20) * math.cos(ang)
            ly = cy + (radius + 16) * math.sin(ang)
            short = name if len(name) <= 10 else name[:9] + "…"
            p.setPen(QColor(S.MUTED))
            p.drawText(QRectF(lx - 36, ly - 9, 72, 18), Qt.AlignmentFlag.AlignCenter, short)

        def _build_poly(vals):
            path = QPainterPath()
            pts = []
            for i, v in enumerate(vals):
                ang = -math.pi / 2 + (2 * math.pi * i / n)
                rr = radius * (0.15 + 0.85 * (v / max_val))
                pt = QPointF(cx + rr * math.cos(ang), cy + rr * math.sin(ang))
                pts.append(pt)
                if i == 0:
                    path.moveTo(pt)
                else:
                    path.lineTo(pt)
            path.closeSubpath()
            return path, pts

        loans_path, _ = _build_poly(self.loans_vals)
        p.setPen(QPen(QColor(S.LIVE_ACCENT), 1.4))
        p.setBrush(QColor(232, 121, 249, 50))
        p.drawPath(loans_path)
        items_path, items_pts = _build_poly(self.items_vals)
        grad = QRadialGradient(QPointF(cx, cy), radius)
        grad.setColorAt(0.0, QColor(124, 58, 237, 90))
        grad.setColorAt(1.0, QColor(192, 132, 252, 145))
        p.setPen(QPen(QColor(S.ACCENT_END), 1.8))
        p.setBrush(QBrush(grad))
        p.drawPath(items_path)
        p.setBrush(QColor(S.TEXT))
        p.setPen(QPen(QColor(S.VIOLET), 1.5))
        for pt in items_pts:
            p.drawEllipse(pt, 2.6, 2.6)

    def _paint_bars(self, p: QPainter):
        """Столбчатая мини-диаграмма при < 3 категориях."""
        n = len(self.axes)
        max_val = max(max(self.items_vals, default=1.0), max(self.loans_vals, default=1.0), 1.0)
        margin_l, margin_r, margin_t, margin_b = 16, 16, 28, 28
        chart_w = self.width() - margin_l - margin_r
        chart_h = self.height() - margin_t - margin_b
        group_w = chart_w / max(n, 1)
        bar_w = group_w * 0.28
        p.setFont(QFont(S.BODY_CANDIDATES[0], 8))
        for i, name in enumerate(self.axes):
            gx = margin_l + i * group_w + group_w * 0.5
            # Позиции
            h1 = chart_h * (self.items_vals[i] / max_val) if max_val else 0
            r1 = QRectF(gx - bar_w - 2, margin_t + chart_h - h1, bar_w, h1)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(S.ACCENT_END))
            p.drawRoundedRect(r1, 3, 3)
            # Выдачи
            h2 = chart_h * (self.loans_vals[i] / max_val) if max_val else 0
            r2 = QRectF(gx + 2, margin_t + chart_h - h2, bar_w, h2)
            p.setBrush(QColor(S.LIVE_ACCENT))
            p.drawRoundedRect(r2, 3, 3)
            short = name if len(name) <= 10 else name[:9] + "…"
            p.setPen(QColor(S.MUTED))
            p.drawText(QRectF(gx - group_w * 0.45, self.height() - 22, group_w * 0.9, 16),
                       Qt.AlignmentFlag.AlignCenter, short)


# ────────────────────────── вкладки с плавным индикатором ─────────────────────────
class TabBar(QWidget):
    """Панель вкладок с градиентным индикатором."""
    tab_changed = pyqtSignal(str)

    def __init__(self, tabs, parent=None):
        super().__init__(parent)
        self.setFixedHeight(42)
        self._buttons = {}
        self._group = QButtonGroup(self)
        self._group.setExclusive(True)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 6)
        lay.setSpacing(6)
        for key, title in tabs:
            b = QPushButton(title)
            b.setProperty("variant", "tab")
            b.setCheckable(True)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.clicked.connect(lambda _=False, k=key: self._select(k, animate=True))
            self._group.addButton(b)
            self._buttons[key] = b
            lay.addWidget(b)
        lay.addStretch()
        self._ind_x = 0.0
        self._ind_w = 60.0
        self._anim_x = QVariantAnimation(self)
        self._anim_x.setDuration(240)
        self._anim_x.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim_x.valueChanged.connect(self._set_ind_x)
        self._anim_w = QVariantAnimation(self)
        self._anim_w.setDuration(240)
        self._anim_w.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim_w.valueChanged.connect(self._set_ind_w)
        if tabs:
            first_key = tabs[0][0]
            self._buttons[first_key].setChecked(True)
            _defer(self, lambda: self._sync_indicator(first_key, animate=False))

    def _set_ind_x(self, v):
        self._ind_x = float(v)
        self.update()

    def _set_ind_w(self, v):
        self._ind_w = float(v)
        self.update()

    def _sync_indicator(self, key, animate=True):
        btn = self._buttons.get(key)
        if not btn:
            return
        target_x = float(btn.x() + 10)
        target_w = float(max(24, btn.width() - 20))
        if not animate or not self.isVisible():
            self._ind_x, self._ind_w = target_x, target_w
            self.update()
            return
        self._anim_x.stop()
        self._anim_x.setStartValue(self._ind_x)
        self._anim_x.setEndValue(target_x)
        self._anim_x.start()
        self._anim_w.stop()
        self._anim_w.setStartValue(self._ind_w)
        self._anim_w.setEndValue(target_w)
        self._anim_w.start()

    def _select(self, key, animate=True):
        self._buttons[key].setChecked(True)
        self._sync_indicator(key, animate=animate)
        self.tab_changed.emit(key)

    def current_key(self):
        for k, b in self._buttons.items():
            if b.isChecked():
                return k
        return None

    def resizeEvent(self, e):
        super().resizeEvent(e)
        k = self.current_key()
        if k:
            self._sync_indicator(k, animate=False)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        bar = QPainterPath()
        bar.addRoundedRect(QRectF(self._ind_x, self.height() - 4, self._ind_w, 3.5), 2, 2)
        grad = QLinearGradient(self._ind_x, 0, self._ind_x + self._ind_w, 0)
        grad.setColorAt(0.0, QColor(S.ACCENT_START))
        grad.setColorAt(1.0, QColor(S.ACCENT_END))
        p.fillPath(bar, QBrush(grad))


# ────────────────────────── карточки ─────────────────────────
class ClickableCard(QFrame):
    """Неоморфная кликабельная карточка."""
    clicked = pyqtSignal()

    def __init__(self, glow=S.VIOLET, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._glow = QColor(glow)
        self._fx = None
        self._anim = None
        self._pressed = False

    def install_shadow(self):
        fx = QGraphicsDropShadowEffect(self)
        fx.setBlurRadius(10)
        fx.setOffset(0, 4)
        c = QColor(self._glow)
        c.setAlpha(95)
        fx.setColor(c)
        self.setGraphicsEffect(fx)
        self._fx = fx
        self._anim = QPropertyAnimation(fx, b"blurRadius", self)
        self._anim.setDuration(200)

    def appear(self, delay=0):
        """АНИМАЦИЯ ОБЪЕКТА: карточка плавно проявляется (fade-in).
        pos НЕ анимируем: позицией виджета управляет layout, и анимация pos
        до первой раскладки сбрасывала все карточки в (0, 0) — список «складывался»."""
        eff = QGraphicsOpacityEffect(self)
        eff.setOpacity(0.0)
        self.setGraphicsEffect(eff)

        def _start():
            if not shiboken6_is_valid(self) or self.graphicsEffect() is not eff:
                return
            fade = QPropertyAnimation(eff, b"opacity", self)
            fade.setDuration(360)
            fade.setStartValue(0.0)
            fade.setEndValue(1.0)
            fade.setEasingCurve(QEasingCurve.Type.OutCubic)

            def _after_appear():
                if shiboken6_is_valid(self):
                    self.install_shadow()

            fade.finished.connect(lambda: _defer(self, _after_appear))
            fade.start()
            self._appear_anim = fade

        t = QTimer(self)
        t.setSingleShot(True)
        t.timeout.connect(_start)
        t.start(delay)

    def _glow_to(self, v):
        if self._fx is not None and self._anim is not None:
            self._anim.stop()
            self._anim.setStartValue(self._fx.blurRadius())
            self._anim.setEndValue(v)
            self._anim.start()

    def enterEvent(self, e):
        super().enterEvent(e)
        self._glow_to(32)

    def leaveEvent(self, e):
        super().leaveEvent(e)
        self._glow_to(10)

    def mousePressEvent(self, e):
        self._pressed = e.button() == Qt.MouseButton.LeftButton
        self._glow_to(14)
        super().mousePressEvent(e)

    def mouseReleaseEvent(self, e):
        if self._pressed and self.rect().contains(e.position().toPoint()):
            self.clicked.emit()
        self._pressed = False
        self._glow_to(32 if self.underMouse() else 10)
        super().mouseReleaseEvent(e)


class PosterCard(ClickableCard):
    """Вертикальная карточка-постер для ленты «Популярное»."""

    def __init__(self, item, featured: bool = False, parent=None):
        super().__init__(glow=S.ACCENT_END if featured else S.VIOLET, parent=parent)
        self.item = item
        self.featured = featured
        self._base_w = 148 if featured else 134
        self._base_h = 204 if featured else 186
        self.setFixedSize(self._base_w, self._base_h)
        if featured:
            self.setStyleSheet(
                f"QFrame#card {{ border: 1.5px solid {S.ACCENT_END}; "
                f"background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #352780, stop:1 #211852); }}"
            )
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 10)
        lay.setSpacing(6)
        cover = QLabel()
        cover_h = self._base_h - 52
        cover_w = self._base_w - 16
        cover.setFixedSize(cover_w, cover_h)
        cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        cover.setPixmap(cover_pixmap(item, cover_w, cover_h))
        cover.setStyleSheet("border-radius: 14px;")
        lay.addWidget(cover)
        title = lbl(item.title, "body", wrap=True)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"font-size: 12px; font-weight: 700; color: {S.TEXT};")
        lay.addWidget(title)
        self._scale_anim = QVariantAnimation(self)
        self._scale_anim.setDuration(180)
        self._scale_anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._scale_anim.valueChanged.connect(self._apply_scale)

    def _apply_scale(self, s):
        self.setFixedSize(int(self._base_w * s), int(self._base_h * s))

    def enterEvent(self, e):
        super().enterEvent(e)
        self._scale_anim.stop()
        self._scale_anim.setStartValue(self.width() / self._base_w)
        self._scale_anim.setEndValue(1.07)
        self._scale_anim.start()

    def leaveEvent(self, e):
        super().leaveEvent(e)
        self._scale_anim.stop()
        self._scale_anim.setStartValue(self.width() / self._base_w)
        self._scale_anim.setEndValue(1.0)
        self._scale_anim.start()


class CompactMediaCard(ClickableCard):
    """Компактная карточка-превью для нижней ленты вкладок."""

    def __init__(self, item, parent=None):
        super().__init__(glow=S.VIOLET, parent=parent)
        self.setFixedHeight(148)
        self.setMinimumWidth(160)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(8, 8, 8, 8)
        lay.setSpacing(6)
        thumb = QLabel()
        thumb.setFixedHeight(84)
        thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thumb.setPixmap(cover_pixmap(item, 220, 84))
        thumb.setStyleSheet("border-radius: 12px;")
        lay.addWidget(thumb)
        title = lbl(item.title, "body")
        title.setStyleSheet(f"font-size: 12px; font-weight: 700; color: {S.TEXT};")
        lay.addWidget(title)
        free = item.status == db.STATUS_FREE
        st_col = S.AVAIL_GREEN if free else S.BUSY_PINK
        status_lbl = QLabel(f"● {item.status}")
        status_lbl.setStyleSheet(f"color: {st_col}; font-size: 11px; font-weight: 700;")
        lay.addWidget(status_lbl)


class MediaCard(ClickableCard):
    """Карточка позиции для экрана «Каталог»."""

    def __init__(self, item, accent=S.VIOLET):
        super().__init__(glow=accent)
        self.setFixedHeight(172)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 14, 16, 14)
        lay.setSpacing(14)
        thumb = QLabel()
        thumb.setFixedSize(94, 142)
        thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        thumb.setPixmap(cover_pixmap(item, 94, 142))
        thumb.setStyleSheet(f"border-radius: 14px; border: 1px solid {S.BORDER_HOVER};")
        root = lay
        root.addWidget(thumb)
        col = QVBoxLayout()
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(6)
        top = QHBoxLayout()
        top.addWidget(lbl(f"{item.kind.upper()}  ·  {item.year or '—'}", "muted"))
        top.addStretch()
        free = item.status == db.STATUS_FREE
        st_col = S.AVAIL_GREEN if free else S.BUSY_PINK
        st_bg = "rgba(52, 211, 153, 0.14)" if free else "rgba(244, 114, 182, 0.15)"
        pill = QLabel(f"● {item.status}")
        pill.setStyleSheet(
            f"color:{st_col}; background:{st_bg}; border-radius:999px; padding:3px 11px; "
            f"font-size:12px; font-weight:700;"
        )
        top.addWidget(pill)
        col.addLayout(top)
        col.addWidget(lbl(item.title, "cardtitle", wrap=True))
        col.addWidget(lbl(item.author_director, "muted"))
        col.addStretch()
        cat = lbl(item.category.name.upper(), "accent")
        cat.setStyleSheet(f"color:{S.VIOLET_LIGHT}; font-size:11px; font-weight:700; letter-spacing:1px;")
        col.addWidget(cat)
        root.addLayout(col, 1)


class ActionCard(ClickableCard):
    """Карточка быстрого действия."""

    def __init__(self, title, subtitle, accent=S.VIOLET):
        super().__init__(glow=accent)
        self.setFixedHeight(124)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 16, 20, 16)
        lay.setSpacing(6)
        t = lbl(title, "cardtitle")
        t.setStyleSheet(f"color:{S.VIOLET_SOFT};")
        lay.addWidget(t)
        lay.addWidget(lbl(subtitle, "muted", wrap=True))
        lay.addStretch()


class StatCard(QFrame):
    """Вдавленная мини-карточка статистики со спарклайном."""

    def __init__(self, title, color=S.VIOLET_LIGHT, points=None):
        super().__init__()
        self.setObjectName("statCard")
        self.setFixedHeight(74)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 12, 10)
        lay.setSpacing(8)
        left = QVBoxLayout()
        left.setSpacing(2)
        t_lbl = lbl(title, "dim")
        left.addWidget(t_lbl)
        self.value = lbl("0", "stat")
        self.value.setStyleSheet(f"color:{S.TEXT};")
        left.addWidget(self.value)
        lay.addLayout(left)
        self.spark = Sparkline(points=points, color=color)
        lay.addWidget(self.spark, 1)
        self._anim = None

    def set_value(self, n, points=None):
        """АНИМАЦИЯ ОБЪЕКТА: число плавно «набегает» от 0 до целевого значения."""
        if points:
            self.spark.set_points(points)
        self._anim = QVariantAnimation(self)
        self._anim.setDuration(680)
        self._anim.setStartValue(0)
        self._anim.setEndValue(int(n))
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.valueChanged.connect(lambda v: self.value.setText(str(int(v))))
        self._anim.start()


# ────────────────────────── правая информационная панель ─────────────────────────
class RightPanel(QFrame):
    """Фиксированная правая информационная панель (~300 px)."""
    search_submitted = pyqtSignal(str)
    logout_requested = pyqtSignal()
    username_change_requested = pyqtSignal()
    password_change_requested = pyqtSignal()
    contacts_requested = pyqtSignal()

    def __init__(self, user, parent=None):
        super().__init__(parent)
        self.user = user
        self.setObjectName("rightPanel")
        self.setFixedWidth(S.RIGHT_PANEL_WIDTH)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 16, 16, 16)
        lay.setSpacing(12)
        prof_row = QHBoxLayout()
        prof_row.setSpacing(10)
        bell = QPushButton()
        bell.setFixedSize(36, 36)
        bell.setProperty("variant", "icon")
        bell.setToolTip("Центр уведомлений")
        bell.clicked.connect(self._open_notifications)
        bell_lay = QVBoxLayout(bell)
        bell_lay.setContentsMargins(0, 0, 0, 0)
        self._bell_icon = _IconLabel("bell", S.MUTED, dot=False)
        bell_lay.addWidget(self._bell_icon)
        prof_row.addWidget(bell)
        self._bell_btn = bell
        prof_row.addStretch()
        info_col = QVBoxLayout()
        info_col.setSpacing(1)
        self.name_lbl = lbl(user.username.capitalize(), "cardtitle")
        self.name_lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
        info_col.addWidget(self.name_lbl)
        role_row = QHBoxLayout()
        role_row.setContentsMargins(0, 0, 0, 0)
        role_row.setSpacing(4)
        role_row.addStretch()
        check = QLabel("✓")
        check.setStyleSheet(f"color: {S.AVAIL_GREEN}; font-size: 11px; font-weight: 700;")
        role_row.addWidget(check)
        self.role_lbl = lbl(db.role_title(user.role), "dim")
        role_row.addWidget(self.role_lbl)
        info_col.addLayout(role_row)
        prof_row.addLayout(info_col)
        self.avatar = AvatarBubble(user.username, size=44, badge_count=0, clickable=True)
        self.avatar.setToolTip("Настройки профиля и выход")
        self.avatar.clicked.connect(self._open_profile_menu)
        prof_row.addWidget(self.avatar)
        lay.addLayout(prof_row)
        search_wrap = QFrame()
        search_wrap.setObjectName("miniCard")
        search_wrap.setFixedHeight(42)
        sw_lay = QHBoxLayout(search_wrap)
        sw_lay.setContentsMargins(12, 0, 10, 0)
        sw_lay.setSpacing(6)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Поиск по библиотеке…  Ctrl+K")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setStyleSheet(
            "QLineEdit { background: transparent; border: none; padding: 0; font-size: 13px; }"
        )
        self.search_input.returnPressed.connect(
            lambda: self.search_submitted.emit(self.search_input.text().strip())
        )
        sw_lay.addWidget(self.search_input, 1)
        sw_lay.addWidget(_IconLabel("search", S.MUTED))
        lay.addWidget(search_wrap)
        self.st_total = StatCard("Всего в каталоге", S.VIOLET_LIGHT, [18, 22, 21, 28, 32, 36])
        self.st_busy = StatCard("На руках", S.LIVE_ACCENT, [4, 7, 6, 10, 9, 11])
        self.st_readers = StatCard("Читателей", S.AVAIL_GREEN, [2, 3, 4, 4, 5, 6])
        for st in (self.st_total, self.st_busy, self.st_readers):
            lay.addWidget(st)
        radar_box = QFrame()
        radar_box.setObjectName("miniCard")
        rb_lay = QVBoxLayout(radar_box)
        rb_lay.setContentsMargins(10, 10, 10, 8)
        rb_lay.setSpacing(2)
        r_title = lbl("Радар по категориям", "cardtitle")
        r_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        r_title.setStyleSheet(f"font-size: 14px; color: {S.TEXT};")
        rb_lay.addWidget(r_title)
        self.radar = RadarChart()
        rb_lay.addWidget(self.radar)
        lay.addWidget(radar_box, 1)
        news_card = QFrame()
        news_card.setObjectName("card")
        nc_lay = QVBoxLayout(news_card)
        nc_lay.setContentsMargins(14, 12, 14, 12)
        nc_lay.setSpacing(6)
        nh = QHBoxLayout()
        nh.addWidget(lbl("Новости библиотеки", "cardtitle"))
        nh.addStretch()
        live_dot = QLabel("● LIVE")
        live_dot.setStyleSheet(f"color: {S.LIVE_ACCENT}; font-size: 10px; font-weight: 700;")
        nh.addWidget(live_dot)
        nc_lay.addLayout(nh)
        self.news_list_lay = QVBoxLayout()
        self.news_list_lay.setSpacing(4)
        nc_lay.addLayout(self.news_list_lay)
        lay.addWidget(news_card)

    def _open_profile_menu(self):
        menu = QMenu(self)
        menu.addAction("Сменить логин", self.username_change_requested.emit)
        menu.addAction("Сменить пароль", self.password_change_requested.emit)
        menu.addAction("О программе", self.contacts_requested.emit)
        menu.addSeparator()
        menu.addAction("Сменить аккаунт", self.logout_requested.emit)
        menu.exec(self.avatar.mapToGlobal(self.avatar.rect().bottomLeft()))

    def update_user(self, user):
        self.user = user
        self.name_lbl.setText(user.username.capitalize())
        self.role_lbl.setText(db.role_title(user.role))
        self.avatar.set_user(user.username)

    def _open_notifications(self):
        """Центр уведомлений: личные уведомления пользователя из базы данных."""
        parent = self.window()
        session = getattr(parent, "session", None)
        items = []
        if session is not None:
            items = db.list_notifications(session, self.user, limit=30)
        d = GlassDialog(parent, "Уведомления", 440)
        if not items:
            d.body.addWidget(lbl("Пока нет уведомлений.", "body"))
        for n in items[:12]:
            mark = "● " if not n.is_read else ""
            d.body.addWidget(lbl(f"{mark}{n.created_at:%d.%m %H:%M} — {n.text}", "body", wrap=True))

        def clear_all():
            db.clear_notifications(session, self.user)
            d.accept()
            if hasattr(parent, "toast"):
                parent.toast.show_message("Уведомления очищены")

        d.add_buttons("Очистить список", clear_all, secondary_text="Закрыть")
        if session is not None and items:
            db.mark_notifications_read(session, self.user)
        if getattr(self, "_bell_icon", None) is not None:
            self._bell_icon.dot = False
            self._bell_icon.update()
        d.exec()

    def refresh_stats(self, session):
        """Обновляет счётчики, радар (позиции + выдачи) и блок новостей."""
        from sqlalchemy import func
        from datetime import datetime, timedelta
        from sqlalchemy import func
        total = session.query(db.MediaItem).count()
        busy = session.query(db.MediaItem).filter(db.MediaItem.status == db.STATUS_BUSY).count()
        readers = session.query(db.User).count()
        # Спарклайны: выдачи и новые позиции за последние 6 недель
        now = datetime.now()
        loans_series = []
        items_series = []
        for w in range(5, -1, -1):
            start = now - timedelta(days=7 * (w + 1))
            end = now - timedelta(days=7 * w)
            loans_series.append(
                session.query(func.count(db.Loan.id)).filter(
                    db.Loan.issue_date >= start, db.Loan.issue_date < end
                ).scalar() or 0
            )
            # «Новые позиции» аппроксимируем по id-порядку нет created_at — используем выдачи как активность
            items_series.append(loans_series[-1])
        self.st_total.set_value(total, items_series if any(items_series) else [total] * 6)
        self.st_busy.set_value(busy, loans_series if any(loans_series) else [busy] * 6)
        self.st_readers.set_value(readers, [readers] * 6)
        # Точка на колокольчике, если есть непрочитанные уведомления
        if self._bell_icon is not None:
            self._bell_icon.dot = db.unread_count(session, self.user) > 0
            self._bell_icon.update()
        cats = session.query(db.Category).order_by(db.Category.name).all()[:8]
        labels = [c.name for c in cats]
        items_vals = [len(c.media_items) for c in cats]
        # Число выдач по категории (все loans, не только активные)
        loan_counts = dict(
            session.query(db.MediaItem.category_id, func.count(db.Loan.id))
            .join(db.Loan, db.Loan.media_id == db.MediaItem.id)
            .group_by(db.MediaItem.category_id)
            .all()
        )
        loans_vals = [float(loan_counts.get(c.id, 0)) for c in cats]
        self.radar.set_data(labels, items_vals, loans_vals)
        while self.news_list_lay.count():
            it = self.news_list_lay.takeAt(0)
            w = it.widget()
            if w is not None:
                w.setParent(None)
                _safe_delete_later(w)
        if getattr(self.user, "role", None) == db.ROLE_ADMIN:
            events = [lg.action for lg in
                      session.query(db.AuditLog).order_by(db.AuditLog.timestamp.desc()).limit(3).all()]
        else:
            events = [n.text for n in db.list_notifications(session, self.user, limit=3)]
        if not events:
            self.news_list_lay.addWidget(lbl("Пока нет событий", "dim"))
        else:
            for text in events:
                row_lbl = lbl(f"• {text}", "muted", wrap=True)
                row_lbl.setStyleSheet(f"color: {S.MUTED}; font-size: 12px;")
                self.news_list_lay.addWidget(row_lbl)


class _IconLabel(QWidget):
    """Вспомогательный мини-виджет с линейной иконкой QPainter."""

    def __init__(self, kind: str, color: str, dot: bool = False, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.color = QColor(color)
        self.dot = dot
        self.setFixedSize(22, 22)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        _draw_linear_icon(p, self.kind, QRectF(2, 2, 18, 18), self.color, pen_width=1.6)
        if self.dot:
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(S.LIVE_ACCENT))
            p.drawEllipse(QPointF(16, 5), 3.0, 3.0)


# ────────────────────────── шапка, крошки, тосты ─────────────────────────
class HeaderBar(QWidget):
    """Тонкая прозрачная шапка окна."""

    def __init__(self):
        super().__init__()
        self.setFixedHeight(48)

    def paintEvent(self, e):
        p = QPainter(self)
        g = QLinearGradient(0, 0, self.width(), 0)
        g.setColorAt(0.0, QColor(11, 8, 32, 140))
        g.setColorAt(0.5, QColor(26, 19, 66, 110))
        g.setColorAt(1.0, QColor(11, 8, 32, 140))
        p.fillRect(self.rect(), QBrush(g))
        p.setPen(QColor(167, 139, 250, 35))
        p.drawLine(18, self.height() - 1, self.width() - 18, self.height() - 1)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.window().windowHandle():
            self.window().windowHandle().startSystemMove()

    def mouseDoubleClickEvent(self, e):
        w = self.window()
        w.showNormal() if w.isMaximized() else w.showMaximized()


class Breadcrumbs(QWidget):
    """«Хлебные крошки»: каждая крошка (кроме последней) кликабельна."""
    navigate = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(2, 0, 0, 0)
        self._lay.setSpacing(6)

    def set_path(self, parts):
        while self._lay.count():
            w = self._lay.takeAt(0).widget()
            if w is not None:
                w.setParent(None)
                _safe_delete_later(w)
        for i, (text, key) in enumerate(parts):
            if i:
                self._lay.addWidget(lbl("›", "sep"))
            if i == len(parts) - 1 or key is None:
                self._lay.addWidget(lbl(text, "crumb"))
            else:
                b = QPushButton(text)
                b.setProperty("variant", "crumb")
                b.setCursor(Qt.CursorShape.PointingHandCursor)
                b.clicked.connect(lambda _=False, k=key: self.navigate.emit(k))
                self._lay.addWidget(b)
        self._lay.addStretch()


class Toast(QLabel):
    """Всплывающее уведомление в стиле фиолетовой «пилюли»."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setObjectName("toast")
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.hide()
        self._eff = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._eff)
        self._anim = QPropertyAnimation(self._eff, b"opacity", self)
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._fade_out)

    def show_message(self, text):
        self.setText(text)
        self.adjustSize()
        p = self.parentWidget()
        self.move((p.width() - self.width()) // 2, p.height() - self.height() - 56)
        self.show()
        self.raise_()
        self._anim.stop()
        self._anim.setDuration(240)
        self._anim.setStartValue(self._eff.opacity())
        self._anim.setEndValue(1.0)
        self._anim.start()
        self._timer.start(2600)

    def _fade_out(self):
        self._anim.stop()
        try:
            self._anim.finished.disconnect(self._on_fade_done)
        except TypeError:
            pass
        self._anim.setDuration(380)
        self._anim.setStartValue(1.0)
        self._anim.setEndValue(0.0)
        self._anim.finished.connect(self._on_fade_done)
        self._anim.start()

    def _on_fade_done(self):
        try:
            self._anim.finished.disconnect(self._on_fade_done)
        except (TypeError, RuntimeError):
            pass
        try:
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            self.hide()
        except RuntimeError:
            pass


# ────────────────────────── диалоги ─────────────────────────
class GlassDialog(QDialog):
    """Стеклянное модальное окно."""

    def __init__(self, parent, title, width=460, danger=False):
        super().__init__(parent)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setModal(True)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)
        self.card = QFrame()
        self.card.setObjectName("dialogCard")
        self.card.setProperty("danger", danger)
        self.card.setMinimumWidth(width)
        outer.addWidget(self.card)
        self.body = QVBoxLayout(self.card)
        self.body.setContentsMargins(28, 24, 28, 24)
        self.body.setSpacing(10)
        self.body.addWidget(lbl(title, "h2"))
        self.error = lbl("", "error", wrap=True)
        self.error.hide()

    def add_field(self, caption, widget):
        self.body.addWidget(lbl(caption, "field"))
        self.body.addWidget(widget)

    def show_error(self, text):
        self.error.setText(text)
        self.error.show()

    def add_buttons(self, primary_text, on_primary, secondary_text="Отмена", primary_variant="primary"):
        self.body.addWidget(self.error)
        self.body.addSpacing(6)
        row = QHBoxLayout()
        row.setSpacing(10)
        row.addStretch()
        cancel = AnimatedButton(secondary_text, "ghost")
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        ok = AnimatedButton(primary_text, primary_variant)
        ok.setDefault(True)
        ok.clicked.connect(on_primary)
        row.addWidget(ok)
        self.body.addLayout(row)
        return ok, cancel

    def showEvent(self, e):
        super().showEvent(e)
        p = self.parentWidget()
        if p:
            self.move(p.window().frameGeometry().center() - self.rect().center())
        self.setWindowOpacity(0.0)
        a = QPropertyAnimation(self, b"windowOpacity", self)
        a.setDuration(200)
        a.setStartValue(0.0)
        a.setEndValue(1.0)
        a.start()
        self._open_anim = a

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.windowHandle():
            self.windowHandle().startSystemMove()


def confirm_dialog(parent, title, text, ok_text="Подтвердить", danger=False):
    """Подтверждение действия."""
    d = GlassDialog(parent, title, 400, danger)
    d.body.addWidget(lbl(text, "body", wrap=True))
    d.add_buttons(ok_text, d.accept, "Отмена", "danger" if danger else "primary")
    return d.exec() == QDialog.DialogCode.Accepted


def message_dialog(parent, title, text, error=False):
    d = GlassDialog(parent, title, 400, danger=error)
    d.body.addWidget(lbl(text, "body", wrap=True))
    d.body.addSpacing(6)
    row = QHBoxLayout()
    row.addStretch()
    ok = AnimatedButton("ОК", "primary")
    ok.setDefault(True)
    ok.clicked.connect(d.accept)
    row.addWidget(ok)
    d.body.addLayout(row)
    d.exec()