"""Vector icons drawn with QPainter, so the app needs no image files."""
from __future__ import annotations

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QPolygonF

_SCALE = 3  # render at 3x so icons stay sharp on high-DPI screens


def _poly(*pts) -> QPolygonF:
    return QPolygonF([QPointF(x, y) for x, y in pts])


def _line(p, x1, y1, x2, y2):
    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def _tray(p):
    path = QPainterPath()
    path.moveTo(4, 15); path.lineTo(4, 20); path.lineTo(20, 20); path.lineTo(20, 15)
    p.drawPath(path)


def _arrow_head_down(p):
    p.drawPolyline(_poly((7, 11), (12, 16), (17, 11)))


def _arrow_head_up(p):
    p.drawPolyline(_poly((7, 8), (12, 3), (17, 8)))


def _dashboard(p):
    for x, y, w, h in [(3, 3, 7.5, 10), (13.5, 3, 7.5, 5.5), (13.5, 11.5, 7.5, 9.5), (3, 16, 7.5, 5)]:
        p.drawRoundedRect(QRectF(x, y, w, h), 2, 2)


def _inventory(p):
    p.drawRoundedRect(QRectF(2.5, 3.5, 19, 5), 1.5, 1.5)
    path = QPainterPath()
    path.moveTo(4.5, 8.5); path.lineTo(4.5, 19); path.quadTo(4.5, 20.5, 6, 20.5)
    path.lineTo(18, 20.5); path.quadTo(19.5, 20.5, 19.5, 19); path.lineTo(19.5, 8.5)
    p.drawPath(path)
    _line(p, 9.5, 12.5, 14.5, 12.5)


def _category(p):
    p.drawPolygon(_poly((3, 3), (12, 3), (21, 12), (12, 21), (3, 12)))
    p.drawEllipse(QPointF(8, 8), 1.6, 1.6)


def _supplier(p):
    p.drawRoundedRect(QRectF(2, 6, 12, 9.5), 1.5, 1.5)
    p.drawPolygon(_poly((14, 9.5), (18, 9.5), (21.5, 12.5), (21.5, 15.5), (14, 15.5)))
    p.drawEllipse(QPointF(7, 18), 2, 2)
    p.drawEllipse(QPointF(17, 18), 2, 2)


def _stock_in(p):
    _tray(p); _line(p, 12, 3, 12, 15.5); _arrow_head_down(p)


def _stock_out(p):
    _tray(p); _line(p, 12, 15.5, 12, 3.5); _arrow_head_up(p)


def _history(p):
    p.drawEllipse(QPointF(12, 12), 9, 9)
    p.drawPolyline(_poly((12, 7), (12, 12), (15.5, 14)))


def _exit(p):
    path = QPainterPath()
    path.moveTo(10, 3.5); path.lineTo(5, 3.5); path.lineTo(5, 20.5); path.lineTo(10, 20.5)
    p.drawPath(path)
    _line(p, 10, 12, 21, 12); p.drawPolyline(_poly((17, 8), (21, 12), (17, 16)))


def _layers(p):
    p.drawPolygon(_poly((12, 3), (21, 8), (12, 13), (3, 8)))
    p.drawPolyline(_poly((3, 12), (12, 17), (21, 12)))
    p.drawPolyline(_poly((3, 16), (12, 21), (21, 16)))


def _warning(p):
    p.drawPolygon(_poly((12, 3.5), (21.5, 20), (2.5, 20)))
    _line(p, 12, 9.5, 12, 14); _line(p, 12, 17, 12, 17.01)


def _chevron_down(p):
    p.drawPolyline(_poly((6, 9), (12, 15), (18, 9)))


_DRAWERS = {
    "dashboard": _dashboard, "inventory": _inventory, "category": _category, "supplier": _supplier,
    "stock_in": _stock_in, "stock_out": _stock_out, "history": _history, "exit": _exit,
    "layers": _layers, "warning": _warning, "chevron_down": _chevron_down,
}


def icon_pixmap(name: str, color: str = "#ffffff", size: int = 22, stroke: float = 1.9) -> QPixmap:
    pix = QPixmap(size * _SCALE, size * _SCALE)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(size * _SCALE / 24, size * _SCALE / 24)
    pen = QPen(QColor(color), stroke)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    _DRAWERS[name](p)
    p.end()
    pix.setDevicePixelRatio(_SCALE)
    return pix


def make_icon(name: str, color: str = "#ffffff", size: int = 22) -> QIcon:
    return QIcon(icon_pixmap(name, color, size))


def brand_pixmap(size: int = 44) -> QPixmap:
    """CleanStock logo: purple rounded square with a white water droplet."""
    px = size * _SCALE
    pix = QPixmap(px, px)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    grad = QLinearGradient(0, 0, px, px)
    grad.setColorAt(0, QColor("#8f63d6"))
    grad.setColorAt(1, QColor("#5b36a0"))
    p.setBrush(grad)
    p.setPen(Qt.PenStyle.NoPen)
    p.drawRoundedRect(QRectF(0, 0, px, px), px * 0.26, px * 0.26)
    p.scale(px / 24, px / 24)
    drop = QPainterPath()
    drop.moveTo(12, 4)
    drop.cubicTo(12, 4, 6, 10.6, 6, 14.6)
    drop.cubicTo(6, 18, 8.7, 20.4, 12, 20.4)
    drop.cubicTo(15.3, 20.4, 18, 18, 18, 14.6)
    drop.cubicTo(18, 10.6, 12, 4, 12, 4)
    p.setBrush(QColor("#ffffff"))
    p.drawPath(drop)
    pen = QPen(QColor("#a98be0"), 1.5)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    p.setPen(pen)
    p.setBrush(Qt.BrushStyle.NoBrush)
    arc = QPainterPath()
    arc.moveTo(9, 15); arc.quadTo(9.2, 17.4, 11.6, 17.8)
    p.drawPath(arc)
    p.end()
    pix.setDevicePixelRatio(_SCALE)
    return pix
