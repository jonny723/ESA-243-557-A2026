"""Décor vectoriel original : aucun téléchargement ni police externe requis."""
import math
from PyQt6.QtCore import Qt, QRectF, QPointF
from PyQt6.QtGui import QColor, QPainter, QPen, QLinearGradient, QPainterPath, QFont
from PyQt6.QtWidgets import QWidget


class Banniere(QWidget):
    def __init__(self, equipe=3):
        super().__init__()
        self.equipe = equipe
        self.setFixedHeight(130)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        g = QLinearGradient(0, 0, w, h)
        for at, c in [(0, '#111333'), (.45, '#251147'), (.75, '#73277b'), (1, '#131630')]:
            g.setColorAt(at, QColor(c))
        p.fillRect(self.rect(), g)
        cx = w * .76
        sun = QLinearGradient(0, 12, 0, 130)
        sun.setColorAt(0, QColor('#ffdc8a')); sun.setColorAt(1, QColor('#ff4ba8'))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(sun)
        p.drawEllipse(QRectF(cx-58, 8, 116, 116))
        p.setPen(QPen(QColor('#652363'), 3))
        for y in range(70, 126, 9):
            dx = math.sqrt(max(0, 58**2-(y-66)**2))
            p.drawLine(QPointF(cx-dx, y), QPointF(cx+dx, y))
        p.setPen(Qt.PenStyle.NoPen); p.setBrush(QColor('#100f2c'))
        for i in range(30):
            x = w*.51 + i*24
            ht = 14 + (i*23 % 52)
            p.drawRect(QRectF(x, h-ht, 19, ht))
            if i % 3 == 0:
                p.fillRect(QRectF(x+5, h-ht+8, 3, 3), QColor('#c847ab'))
        for x, scale in [(w*.59, .9), (w*.91, 1.12), (w*.98, .68)]:
            self.palmier(p, x, h, scale)
        p.setPen(QColor('#f6f4ff')); p.setFont(QFont('Segoe UI', 26, QFont.Weight.Bold))
        p.drawText(QRectF(30, 24, w*.58, 50), Qt.AlignmentFlag.AlignVCenter, 'ESA — SUPERVISION')
        p.setFont(QFont('Segoe UI', 11)); p.setPen(QColor('#c1b9e9'))
        p.drawText(32, 100, f'ÉQUIPE {self.equipe}  /  STATIONNEMENT AUTOMATISÉ')
        p.setPen(QPen(QColor('#e95aff'), 2)); p.drawLine(0, h-2, w, h-2)

    def palmier(self, p, x, y, scale):
        p.save(); p.translate(x, y); p.scale(scale, scale)
        p.setPen(QPen(QColor('#100d28'), 5)); p.setBrush(QColor('#100d28'))
        tronc = QPainterPath(QPointF(0, 0)); tronc.quadTo(-14, -55, 0, -100); p.drawPath(tronc)
        p.setPen(Qt.PenStyle.NoPen)
        for dx, dy in [(-55, 0), (-45, 25), (-28, 36), (50, 0), (42, 28), (24, 37), (-25, -18), (30, -14)]:
            path=QPainterPath(QPointF(0,-100));path.quadTo(dx*.5,-125+dy*.2,dx,-100+dy)
            path.quadTo(dx*.4,-111+dy*.5,0,-100);p.drawPath(path)
        p.restore()


class Voiture(QWidget):
    def __init__(self):
        super().__init__(); self.couleur='#5c617c'; self.setMinimumHeight(60)

    def paintEvent(self, event):
        p=QPainter(self);p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.translate(self.width()/2,self.height()/2);p.scale(.82,.82)
        c=QColor(self.couleur)
        p.setPen(Qt.PenStyle.NoPen);p.setBrush(QColor('#050818'))
        for x in (-25,18):
            for y in (-24,16):p.drawRoundedRect(QRectF(x,y,7,17),2,2)
        p.setPen(QPen(c,2)); fill=QColor(c);fill.setAlpha(45);p.setBrush(fill)
        p.drawRoundedRect(QRectF(-20,-37,40,74),12,12)
        p.setBrush(QColor('#10132c'));p.drawRoundedRect(QRectF(-15,-20,30,38),7,7)
        p.setBrush(c);p.setPen(Qt.PenStyle.NoPen)
        p.drawRoundedRect(QRectF(-14,-29,28,6),2,2)
        p.drawRoundedRect(QRectF(-13,23,26,5),2,2)
