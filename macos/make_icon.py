#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Generate the macOS app icon (master PNG + .iconset + .icns).

Run on macOS to (re)build ``PulseMonitor.icns``; on other platforms it still
writes the PNG sizes to ``icon.iconset/`` so the design can be reviewed.
"""

from __future__ import annotations

import os
import shutil
import subprocess

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QColor, QGuiApplication, QImage,
                           QLinearGradient, QPainter, QPainterPath, QPen,
                           QRadialGradient)

HERE = os.path.dirname(os.path.abspath(__file__))
ICONSET = os.path.join(HERE, "icon.iconset")
ICNS = os.path.join(HERE, "PulseMonitor.icns")
S = 1024


def draw_master() -> QImage:
    img = QImage(S, S, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)

    # Big Sur-style rounded square: 824 px content on a 1024 canvas.
    card = QRectF(100, 100, 824, 824)
    path = QPainterPath()
    path.addRoundedRect(card, 185, 185)

    base = QLinearGradient(card.topLeft(), card.bottomRight())
    base.setColorAt(0.0, QColor("#0A0E17"))
    base.setColorAt(0.55, QColor("#111A2B"))
    base.setColorAt(1.0, QColor("#1B2740"))
    p.fillPath(path, base)

    # Cool light from the top-left, like a glass panel.
    hl = QRadialGradient(QPointF(300, 260), 560)
    hl.setColorAt(0.0, QColor(90, 150, 220, 70))
    hl.setColorAt(1.0, QColor(90, 150, 220, 0))
    p.fillPath(path, hl)

    # Bottom inner shadow for depth.
    sh = QLinearGradient(QPointF(0, 620), QPointF(0, 924))
    sh.setColorAt(0.0, QColor(0, 0, 0, 0))
    sh.setColorAt(1.0, QColor(0, 0, 0, 110))
    p.fillPath(path, sh)

    # Cyan halo behind the trace.
    glow = QRadialGradient(QPointF(512, 512), 330)
    glow.setColorAt(0.0, QColor(79, 195, 247, 70))
    glow.setColorAt(0.55, QColor(79, 195, 247, 22))
    glow.setColorAt(1.0, QColor(79, 195, 247, 0))
    p.fillPath(path, glow)

    p.setPen(QPen(QColor(255, 255, 255, 34), 2))
    p.setBrush(Qt.NoBrush)
    p.drawPath(path)

    # The pulse: broad glow, then a bright core.
    pts = [QPointF(238, 512), QPointF(360, 512), QPointF(420, 360),
           QPointF(500, 700), QPointF(560, 512), QPointF(786, 512)]
    pulse = QPainterPath()
    pulse.moveTo(pts[0])
    for pt in pts[1:]:
        pulse.lineTo(pt)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(79, 195, 247, 26), 54, Qt.SolidLine, Qt.RoundCap,
                  Qt.RoundJoin))
    p.drawPath(pulse)
    p.setPen(QPen(QColor(79, 195, 247, 80), 26, Qt.SolidLine, Qt.RoundCap,
                  Qt.RoundJoin))
    p.drawPath(pulse)
    p.setPen(QPen(QColor("#8BE0FF"), 14, Qt.SolidLine, Qt.RoundCap,
                  Qt.RoundJoin))
    p.drawPath(pulse)

    # Brand accents: mint at the peak, violet at the trough.
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(105, 240, 174, 40))
    p.drawEllipse(QPointF(420, 360), 36, 36)
    p.setBrush(QColor(105, 240, 174, 235))
    p.drawEllipse(QPointF(420, 360), 12, 12)

    p.setBrush(QColor(179, 136, 255, 40))
    p.drawEllipse(QPointF(500, 700), 44, 44)
    p.setBrush(QColor(179, 136, 255, 230))
    p.drawEllipse(QPointF(500, 700), 15, 15)

    p.end()
    return img


def draw_small(size: int) -> QImage:
    """Simplified variant for 16–64 px, where the detailed trace turns to mush."""
    img = QImage(size, size, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)

    card = QRectF(size * 0.10, size * 0.10, size * 0.80, size * 0.80)
    path = QPainterPath()
    path.addRoundedRect(card, size * 0.185, size * 0.185)
    base = QLinearGradient(card.topLeft(), card.bottomRight())
    base.setColorAt(0.0, QColor("#0A0E17"))
    base.setColorAt(1.0, QColor("#1B2740"))
    p.fillPath(path, base)
    p.setPen(QPen(QColor(255, 255, 255, 28), max(1.0, size * 0.012)))
    p.setBrush(Qt.NoBrush)
    p.drawPath(path)

    pts = [(0.225, 0.50), (0.355, 0.50), (0.415, 0.34),
           (0.495, 0.68), (0.555, 0.50), (0.775, 0.50)]
    pulse = QPainterPath()
    pulse.moveTo(QPointF(pts[0][0] * size, pts[0][1] * size))
    for x, y in pts[1:]:
        pulse.lineTo(QPointF(x * size, y * size))
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(79, 195, 247, 42), max(1.5, size * 0.10),
                  Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(pulse)
    p.setPen(QPen(QColor("#8BE0FF"), max(1.0, size * 0.07),
                  Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.drawPath(pulse)
    p.end()
    return img


def main() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QGuiApplication.instance() or QGuiApplication(["make-icon"])
    master = draw_master()
    shutil.rmtree(ICONSET, ignore_errors=True)
    os.makedirs(ICONSET, exist_ok=True)

    # (pixel size, iconset file names)
    entries = {
        16: ("icon_16x16.png",),
        32: ("icon_16x16@2x.png", "icon_32x32.png"),
        64: ("icon_32x32@2x.png",),
        128: ("icon_128x128.png",),
        256: ("icon_128x128@2x.png", "icon_256x256.png"),
        512: ("icon_256x256@2x.png", "icon_512x512.png"),
        1024: ("icon_512x512@2x.png",),
    }
    for size, names in entries.items():
        if size <= 64:
            scaled = draw_small(size)
        else:
            scaled = master.scaled(size, size, Qt.KeepAspectRatio,
                                   Qt.SmoothTransformation)
        for name in names:
            scaled.save(os.path.join(ICONSET, name), "PNG")

    # Save the 1024 master for design review / future edits.
    master.save(os.path.join(HERE, "icon-master.png"), "PNG")

    if shutil.which("iconutil"):
        subprocess.run(["iconutil", "-c", "icns", ICONSET, "-o", ICNS],
                       check=True)
        print(f"Wrote {ICNS}")
    else:
        print(f"Wrote {ICONSET}; run on macOS (iconutil) to create "
              f"{os.path.basename(ICNS)}")


if __name__ == "__main__":
    main()
