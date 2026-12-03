"""Cometa — rastro luminoso que acompanha o cursor do mouse.

Uso:  pip install PySide6   e depois   pythonw cometa.py
A janela de ajustes abre junto; fechar a janela deixa o rastro rodando na bandeja.
"""

import json
import math
import random
import sys
import time
from collections import deque
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, QRect, Qt, QTimer
from PySide6.QtGui import (QAction, QColor, QCursor, QGuiApplication, QIcon,
                           QPainter, QPainterPath, QPen, QPixmap)
from PySide6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QGridLayout,
                               QHBoxLayout, QLabel, QPushButton, QSlider,
                               QSystemTrayIcon, QVBoxLayout, QWidget, QMenu)

CONFIG = Path.home() / ".cometa.json"
FPS = 60

PALETA = ["#b4ff39", "#3ad6ff", "#ff4fd8", "#ffb020", "#8b5cff", "#ff3b47", "#ffffff"]

PADRAO = {
    "cor": "#b4ff39",
    "largura": 5,      # px do traço no topo da cauda
    "comprimento": 18,  # quantos pontos a cauda guarda
    "brilho": 11,      # px de halo em volta do traço
    "permanencia": 0.40,  # s até o ponto mais antigo sumir
    "afunilar": 85,    # % de quanto a cauda afina até a ponta
    "seguir": 0.45,    # 0..1, quanto a cabeça persegue o cursor por quadro
    "faiscas": True,
    "ligado": True,
}


def carregar():
    s = dict(PADRAO)
    try:
        s.update(json.loads(CONFIG.read_text(encoding="utf-8")))
    except Exception:
        pass  # primeira execução, ou arquivo corrompido: cai no padrão
    return s


def salvar(s):
    try:
        CONFIG.write_text(json.dumps(s, indent=2), encoding="utf-8")
    except OSError:
        pass  # sem permissão de escrita: os ajustes valem só nesta sessão


def clarear(cor: QColor, f: float) -> QColor:
    """Mistura a cor com branco. f=0 mantém, f=1 vira branco."""
    return QColor(
        round(cor.red() + (255 - cor.red()) * f),
        round(cor.green() + (255 - cor.green()) * f),
        round(cor.blue() + (255 - cor.blue()) * f),
    )


class Faisca:
    __slots__ = ("x", "y", "vx", "vy", "vida", "total")

    def __init__(self, x, y, vx, vy, vida):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.vida = self.total = vida

    def passo(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += 220 * dt          # gravidade leve, para a faísca cair
        self.vx *= 0.98
        self.vida -= dt
        return self.vida > 0


class Rastro(QWidget):
    """Camada transparente, sempre no topo e atravessável pelo clique."""

    def __init__(self, cfg):
        super().__init__(None)
        self.cfg = cfg
        self.pontos = deque(maxlen=400)
        self.faiscas = []
        self.cabeca = QPointF(*self._cursor())
        self.ultimo = None
        self.pintado = None  # região repintada no quadro anterior

        self.setWindowFlags(
            Qt.FramelessWindowHint
            | Qt.WindowStaysOnTopHint
            | Qt.Tool
            | Qt.WindowTransparentForInput
        )
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)

        self._cobrir_telas()
        self.show()
        self._atravessar_no_windows()

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tique)
        self.timer.start(1000 // FPS)

    # -- plumbing ---------------------------------------------------------

    def _cursor(self):
        p = QCursor.pos()
        return p.x(), p.y()

    def _cobrir_telas(self):
        r = None
        for tela in QGuiApplication.screens():
            g = tela.geometry()
            r = g if r is None else r.united(g)
        self.setGeometry(r)

    def _atravessar_no_windows(self):
        """Sem isto o overlay engole os cliques no Windows."""
        if sys.platform != "win32":
            return
        import ctypes
        GWL_EXSTYLE = -20
        WS_EX_TRANSPARENT, WS_EX_LAYERED = 0x20, 0x80000
        WS_EX_TOOLWINDOW, WS_EX_NOACTIVATE = 0x80, 0x08000000
        u = ctypes.windll.user32
        get = getattr(u, "GetWindowLongPtrW", u.GetWindowLongW)
        setw = getattr(u, "SetWindowLongPtrW", u.SetWindowLongW)
        h = int(self.winId())
        estilo = get(h, GWL_EXSTYLE)
        setw(h, GWL_EXSTYLE,
             estilo | WS_EX_TRANSPARENT | WS_EX_LAYERED | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE)

    # -- ciclo ------------------------------------------------------------

    def _regiao(self):
        """Retângulo a repintar: só onde há cauda e faíscas, com folga para o brilho."""
        xs = [q.x() for q, _ in self.pontos] + [s.x for s in self.faiscas]
        if not xs:
            return None
        ys = [q.y() for q, _ in self.pontos] + [s.y for s in self.faiscas]
        o = self.geometry().topLeft()
        folga = 8 + 3 * float(self.cfg["brilho"]) + float(self.cfg["largura"])
        x0, y0 = min(xs) - o.x() - folga, min(ys) - o.y() - folga
        return QRect(int(x0), int(y0),
                     int(max(xs) - min(xs) + 2 * folga) + 1,
                     int(max(ys) - min(ys) + 2 * folga) + 1)

    def _repintar(self):
        """Repinta a região de agora somada à do quadro anterior, senão sobra rastro."""
        r = self._regiao()
        alvo = r if self.pintado is None else (
            self.pintado if r is None else r.united(self.pintado))
        self.pintado = r
        if alvo is not None:
            self.update(alvo)

    def tique(self):
        dt = 1.0 / FPS
        if not self.cfg["ligado"]:
            if self.pontos or self.faiscas:
                self.pontos.clear()
                self.faiscas.clear()
                self._repintar()
            return

        alvo = QPointF(*self._cursor())
        # cauda já encolhida no cursor parado: nada muda, não repinta nem conta tempo
        if (not self.faiscas and len(self.pontos) <= 2
                and (alvo - self.cabeca).manhattanLength() < 0.5):
            self.timer.setInterval(50)
            return
        self.timer.setInterval(1000 // FPS)

        f = max(0.05, min(1.0, self.cfg["seguir"]))
        self.cabeca += (alvo - self.cabeca) * f

        if self.ultimo is not None:
            d = math.hypot(self.cabeca.x() - self.ultimo.x(), self.cabeca.y() - self.ultimo.y())
            if self.cfg["faiscas"] and d > 14 and len(self.faiscas) < 120:
                for _ in range(min(3, int(d / 14))):
                    ang = random.uniform(0, math.tau)
                    vel = random.uniform(30, 150)
                    self.faiscas.append(Faisca(
                        self.cabeca.x(), self.cabeca.y(),
                        math.cos(ang) * vel, math.sin(ang) * vel - 40,
                        random.uniform(0.25, 0.6)))
        self.ultimo = QPointF(self.cabeca)

        agora = time.monotonic()
        self.pontos.append((QPointF(self.cabeca), agora))
        # a cauda morre por dois limites: idade (Permanência) e contagem (Comprimento)
        limite = agora - max(0.05, float(self.cfg["permanencia"]))
        while self.pontos and self.pontos[0][1] < limite:
            self.pontos.popleft()
        while len(self.pontos) > max(2, int(self.cfg["comprimento"])):
            self.pontos.popleft()

        self.faiscas = [s for s in self.faiscas if s.passo(dt)]
        self._repintar()

    # -- desenho ----------------------------------------------------------

    def paintEvent(self, _):
        if not self.pontos and not self.faiscas:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setCompositionMode(QPainter.CompositionMode_Plus)  # luz soma, não cobre
        orig = self.geometry().topLeft()
        cor = QColor(self.cfg["cor"])

        pts = [q - QPointF(orig) for q, _ in self.pontos]
        if len(pts) >= 2:
            self._cauda(p, pts, cor)
        for s in self.faiscas:
            k = s.vida / s.total
            c = clarear(cor, 0.5)
            c.setAlphaF(k * 0.9)
            p.setPen(Qt.NoPen)
            p.setBrush(c)
            r = 1.0 + 1.8 * k
            p.drawEllipse(QPointF(s.x - orig.x(), s.y - orig.y()), r, r)
        p.end()

    def _cauda(self, p, pts, cor):
        n = len(pts)
        largura = max(1.0, float(self.cfg["largura"]))
        halo = max(0.0, float(self.cfg["brilho"]))
        afunil = max(0.0, min(0.98, self.cfg["afunilar"] / 100.0))

        # Cada segmento é desenhado sozinho para poder mudar de espessura e
        # opacidade ao longo da cauda — um QPainterPath único não permite isso.
        for i in range(n - 1):
            t = (i + 1) / (n - 1)          # 0 na ponta antiga, 1 na cabeça
            w = largura * (1.0 - afunil * (1.0 - t))
            a = t ** 1.6
            seg = QPainterPath(pts[i])
            seg.lineTo(pts[i + 1])

            if halo > 0.5:
                for camada, peso in ((2.2, 0.10), (1.5, 0.16)):
                    c = QColor(cor)
                    c.setAlphaF(a * peso)
                    p.setPen(QPen(c, w + halo * camada, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                    p.drawPath(seg)
            c = QColor(cor)
            c.setAlphaF(a * 0.75)
            p.setPen(QPen(c, w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(seg)

            nucleo = clarear(cor, 0.75)
            nucleo.setAlphaF(a * 0.85)
            p.setPen(QPen(nucleo, max(1.0, w * 0.42), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.drawPath(seg)


class Ajustes(QWidget):
    def __init__(self, cfg, rastro, aplicar):
        super().__init__()
        self.cfg, self.rastro, self.aplicar = cfg, rastro, aplicar
        self.setWindowTitle("Cometa")
        self.setMinimumWidth(380)
        v = QVBoxLayout(self)

        self.chave = QCheckBox("Rastro ligado")
        self.chave.setChecked(cfg["ligado"])
        self.chave.toggled.connect(lambda b: self._set("ligado", b))
        v.addWidget(self.chave)

        v.addWidget(QLabel("Cor"))
        linha = QHBoxLayout()
        for hexa in PALETA:
            b = QPushButton()
            b.setFixedSize(30, 30)
            b.setStyleSheet(
                f"background:{hexa};border:2px solid #444;border-radius:15px;")
            b.clicked.connect(lambda _=False, h=hexa: self._set("cor", h))
            linha.addWidget(b)
        outra = QPushButton("Outra…")
        outra.clicked.connect(self._escolher_cor)
        linha.addWidget(outra)
        linha.addStretch(1)
        v.addLayout(linha)

        g = QGridLayout()
        self.rotulos = {}
        self.escalas = {
            "largura": (1, 30, 1, "{} px"),
            "comprimento": (4, 80, 1, "{}"),
            "brilho": (0, 40, 1, "{} px"),
            "permanencia": (5, 150, 100, "{:.2f} s"),
            "afunilar": (0, 98, 1, "{} %"),
            "seguir": (5, 100, 100, "{:.2f}"),
        }
        nomes = {"largura": "Largura", "comprimento": "Comprimento", "brilho": "Brilho",
                 "permanencia": "Permanência", "afunilar": "Afunilamento", "seguir": "Perseguição"}
        for r, (chave, (lo, hi, div, fmt)) in enumerate(self.escalas.items()):
            s = QSlider(Qt.Horizontal)
            s.setRange(lo, hi)
            s.setValue(int(round(cfg[chave] * div)))
            s.valueChanged.connect(lambda val, k=chave, d=div: self._set(k, val / d if d > 1 else val))
            lab = QLabel(fmt.format(cfg[chave]))
            lab.setMinimumWidth(64)
            lab.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.rotulos[chave] = (lab, fmt)
            g.addWidget(QLabel(nomes[chave]), r, 0)
            g.addWidget(s, r, 1)
            g.addWidget(lab, r, 2)
        v.addLayout(g)

        self.fx = QCheckBox("Faíscas")
        self.fx.setChecked(cfg["faiscas"])
        self.fx.toggled.connect(lambda b: self._set("faiscas", b))
        v.addWidget(self.fx)

        v.addStretch(1)
        rodape = QHBoxLayout()
        rodape.addStretch(1)
        reset = QPushButton("Restaurar padrão")
        reset.clicked.connect(self._restaurar)
        rodape.addWidget(reset)
        v.addLayout(rodape)

    def _set(self, chave, valor):
        self.cfg[chave] = valor
        if chave in self.rotulos:
            lab, fmt = self.rotulos[chave]
            lab.setText(fmt.format(valor))
        salvar(self.cfg)
        self.aplicar()

    def _escolher_cor(self):
        c = QColorDialog.getColor(QColor(self.cfg["cor"]), self, "Cor do rastro")
        if c.isValid():
            self._set("cor", c.name())

    def _restaurar(self):
        self.cfg.update(PADRAO)
        salvar(self.cfg)
        for chave, (lo, hi, div, fmt) in self.escalas.items():
            lab, _ = self.rotulos[chave]
            lab.setText(fmt.format(self.cfg[chave]))
        self.chave.setChecked(self.cfg["ligado"])
        self.fx.setChecked(self.cfg["faiscas"])
        self.aplicar()


def icone(cor="#b4ff39"):
    pm = QPixmap(32, 32)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    c = QColor(cor)
    for w, a in ((11, 0.25), (6, 0.55), (2.5, 1.0)):
        cc = QColor(c)
        cc.setAlphaF(a)
        p.setPen(QPen(cc, w, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPoint(6, 25), QPoint(25, 7))
    p.end()
    return QIcon(pm)


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)
    cfg = carregar()
    rastro = Rastro(cfg)

    def aplicar():
        # a cauda encurta na hora; o resto é lido a cada quadro
        while len(rastro.pontos) > max(2, int(cfg["comprimento"])):
            rastro.pontos.popleft()

    janela = Ajustes(cfg, rastro, aplicar)
    janela.show()

    bandeja = QSystemTrayIcon(icone(cfg["cor"]), app)
    bandeja.setToolTip("Cometa")
    menu = QMenu()
    a_ajustes = QAction("Ajustes…", app)
    a_ajustes.triggered.connect(lambda: (janela.show(), janela.raise_(), janela.activateWindow()))
    a_lig = QAction("Rastro ligado", app, checkable=True, checked=cfg["ligado"])
    a_lig.toggled.connect(lambda b: (cfg.__setitem__("ligado", b), janela.chave.setChecked(b), salvar(cfg)))
    a_sair = QAction("Sair", app)
    a_sair.triggered.connect(app.quit)
    for a in (a_ajustes, a_lig, a_sair):
        menu.addAction(a)
    bandeja.setContextMenu(menu)
    bandeja.activated.connect(
        lambda r: janela.show() if r == QSystemTrayIcon.Trigger else None)
    bandeja.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
