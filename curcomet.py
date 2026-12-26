"""CurComet — rastro luminoso que acompanha o cursor do mouse.

Uso:  pip install PySide6   e depois   pythonw curcomet.py
Fechar a janela de ajustes deixa o rastro rodando; o ícone fica na bandeja.
"""

import json
import math
import random
import re
import sys
import threading
import time
from collections import deque
from pathlib import Path

from PySide6.QtCore import (QAbstractNativeEventFilter, QDateTime, QEvent, QObject, QPoint,
                            QPointF, QRect, QRectF, QSize, Qt, QTimer, QTimeZone, Signal)
from PySide6.QtGui import (QAction, QBrush, QColor, QCursor, QFont, QGuiApplication, QIcon, QImage,
                           QKeySequence, QLinearGradient, QPainter, QPainterPath,
                           QPainterPathStroker, QPen, QPixmap, QPolygonF, QRadialGradient,
                           QTransform)
from PySide6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QComboBox,
                               QDialog, QFrame, QGridLayout, QGroupBox, QHBoxLayout,
                               QInputDialog, QScrollArea, QListWidget, QListWidgetItem,
                               QPlainTextEdit,
                               QLabel, QLineEdit, QMenu, QMessageBox, QPushButton, QSlider,
                               QSystemTrayIcon, QStackedWidget, QTextBrowser,
                               QButtonGroup, QFileDialog, QToolButton, QWidgetAction,
                               QVBoxLayout, QWidget)

APP = "CurComet"
VERSAO = "2.9.1"
REPO = "JairoRLJ/CurComet"
CONFIG = Path.home() / ".curcomet.json"

# Degradês: cada um anda num arco curto do círculo de cores (cores análogas),
# por isso combinam; a primeira cor fica na ponta da cauda, a última na cabeça.
PALETAS = {
    "Aurora": ["#3ad6ff", "#3affc8", "#b4ff39"],
    "Pôr do sol": ["#ff3b6b", "#ff7a3d", "#ffc23d"],
    "Oceano": ["#3a5bff", "#3a9bff", "#3ad6ff"],
    "Lavanda": ["#5b5cff", "#8b5cff", "#ff4fd8"],
    "Brasa": ["#ff3b47", "#ff6a2b", "#ffb020"],
    "Menta": ["#2bd98a", "#7ff2c4", "#e6fff5"],
    "Floresta": ["#1f7a3a", "#2bd98a", "#b4ff39"],
    "Ouro": ["#a0620a", "#ffb020", "#fff1a8"],
    "Algodão-doce": ["#ff9ad5", "#c59bff", "#8fd3ff"],
    "Gelo": ["#4f8dff", "#9fd0ff", "#ffffff"],
    "Arco-íris": ["#ff3b47", "#ffb020", "#b4ff39", "#3ad6ff", "#8b5cff"],
    "Preto ao branco": ["#000000", "#7a7a7a", "#ffffff"],
}
PROPRIO = "Personalizado"  # degradê de duas cores escolhidas pelo usuário (degradeProprio)

PALETA = ["#b4ff39", "#3ad6ff", "#ff4fd8", "#ffb020", "#8b5cff", "#ff3b47", "#ffffff"]

PADRAO = {
    "cor": "#b4ff39",
    "corSistema": False,    # usa a cor de destaque do Windows
    "paleta": "",           # nome em PALETAS para rastro em degradê; "" = cor única
    "largura": 5,           # px do traço junto ao cursor
    "comprimento": 18,      # quantos pontos a cauda guarda
    "brilho": 11,           # px de halo em volta do traço
    "halo": 100,            # % do halo (0 tira o brilho sem tirar o traço)
    "permanencia": 0.40,    # s até o ponto mais antigo sumir
    "afunilar": 85,         # % de quanto a cauda afina até a ponta
    "seguir": 0.45,         # 0..1, quanto a cabeça persegue o cursor por quadro
    "suavizar": 60,         # 0..100, arredonda as quinas das mudanças de sentido
    "ponta": 10,            # px da bola na cabeça (0 = sem bola)
    "bolaParado": True,     # mantém a bola com o cursor parado
    "velocidade": True,     # rastro reage à velocidade do cursor
    "velForca": 60,         # % de quanto reage
    "pausarTelaCheia": True,
    "tema": "neon",         # rastro temático (TEMAS)
    "explosao": "faiscas",  # efeito do clique esquerdo (EFEITOS)
    "somClique": "nenhum",  # som do clique esquerdo (SONS_CLIQUE)
    "somVolume": 60,        # % do som do clique
    "cursor": "sistema",    # estilo do cursor (ESTILOS_CURSOR); "sistema" não mexe no Windows
    "fps": 60,
    "ligado": True,
    "iniciarComWindows": False,
    "atalhos": {"ligar": "Ctrl+Alt+C", "radial": "Ctrl+Shift+R", "snippets": "Ctrl+Shift+Space"},
    "perfis": {},
    "gestosLigados": True,  # desenhar com o Ctrl apertado dispara uma ação
    "gestos": {"horario": "F5", "antihorario": "Alt+Left", "z": "Ctrl+Z"},
    "opacidade": 100,       # % do rastro inteiro (menos = mais transparente)
    "degradeProprio": ["#ff4fd8", "#3ad6ff"],
    "fluxo": True,          # efeito de carregamento no cursor (ar, fogo, fumaça, esteira)
    "fluxoTipo": "auto",    # auto (ar com perninha, fogo sem) ou uma chave de TIPOS_JATO
    "fluxoSempre": False,   # mostra o efeito sempre, não só com o cursor de espera
    "fluxoQualquer": False, # também com a seta do Windows, não só com os estilos do app
    "zzz": True,            # Zzz saindo do cursor parado
    "zzzTempo": 30,         # s parado até o cursor "dormir"
    "temaApp": "sistema",   # aparência da janela de ajustes (TEMAS_APP)
    "procurarAtualizacao": True,
    "ocultarCaptura": False,  # tira rastro, cliques e roda de prints e gravações de tela
    "radialLigado": True,   # menu radial: roda de atalhos aberta pelo atalho "radial"
    "radialSecoes": 6,      # 4, 5 ou 6
    "radialTamanho": 140,   # raio em px
    "radialFundo": "#16181f",
    "radialOpacidade": 88,  # % do fundo da roda
    "radialCorRastro": False,  # todos os ícones na cor do rastro
    "radialModo": "auto",   # auto (apertar deixa aberta, segurar executa ao soltar), pressionar, segurar
    "radialPosicao": "ponteiro",  # ponteiro ou centro (da tela onde está o cursor)
    "radialMouse": "nenhum",  # nenhum, x1, x2 (botões laterais) ou duplo (dois cliques no direito)
    "radialItens": [
        {"icone": "camera", "cor": "#3ad6ff", "acao": "Win+Shift+S"},
        {"icone": "pasta", "cor": "#ffc83a", "acao": "Win+E"},
        {"icone": "globo", "cor": "#4f8cff", "acao": "https://www.google.com"},
        {"icone": "tocar", "cor": "#3ddc6b", "acao": "PlayPause"},
        {"icone": "calculadora", "cor": "#b45cff", "acao": "calc"},
        {"icone": "cadeado", "cor": "#ff4f6d", "acao": "Win+L"},
    ],
    "snippetsLigados": True,  # expande o gatilho digitado (;email) no texto do snippet
    "snippetsSom": False,     # bipe ao expandir
    "snippetsMenu": True,     # o atalho "snippets" abre um menu com busca
    "snippets": [
        {"nome": "Data de hoje", "gatilho": ";hoje", "imediato": False, "ignorarCaixa": True,
         "pasta": "", "menu": True, "texto": "{{date:dd/MM/yyyy}}"},
    ],
}
CAMPOS_SNIPPET = {"nome": "", "gatilho": "", "imediato": False, "ignorarCaixa": True,
                  "pasta": "", "menu": True, "texto": ""}

ACOES = {"ligar": "Ligar/desligar o rastro", "radial": "Abrir o menu radial",
         "snippets": "Abrir o menu de snippets"}

PERFIS_FIXOS = {
    "Trabalho": {"largura": 3, "comprimento": 10, "brilho": 5, "halo": 40, "ponta": 5,
                 "bolaParado": False, "permanencia": 0.25, "velocidade": True,
                 "velForca": 40, "tema": "neon", "explosao": "nenhuma"},
    "Apresentação": {"largura": 7, "comprimento": 26, "brilho": 16, "halo": 120, "ponta": 14,
                     "bolaParado": True, "permanencia": 0.60, "velocidade": True,
                     "velForca": 90, "tema": "faiscas", "explosao": "anel"},
}


# --------------------------------------------------------------------------
# configuração
# --------------------------------------------------------------------------

def carregar():
    s = json.loads(json.dumps(PADRAO))  # cópia funda: "atalhos" e "perfis" são dicts
    try:
        gravado = json.loads(CONFIG.read_text(encoding="utf-8"))
    except Exception:
        return s  # primeira execução, ou arquivo corrompido: cai no padrão
    for k, v in gravado.items():
        if k in ("atalhos", "perfis", "gestos") and isinstance(v, dict):
            s[k].update(v)
        elif k == "degradeProprio" and not (isinstance(v, list) and len(v) == 2
                                            and all(QColor.isValidColorName(c) for c in v)):
            continue  # arquivo editado à mão com cor inválida: fica o padrão
        elif k == "radialItens":
            if isinstance(v, list):  # completa até 6 e só aceita os campos conhecidos
                for i, item in enumerate(v[:6]):
                    if isinstance(item, dict):
                        s[k][i].update({c: str(item[c]) for c in ("icone", "cor", "acao") if c in item})
        elif k == "snippets":
            if isinstance(v, list):  # só os campos conhecidos, com o tipo do padrão
                s[k] = [{c: type(p)(item.get(c, p)) for c, p in CAMPOS_SNIPPET.items()}
                        for item in v if isinstance(item, dict)]
        elif k == "radialFundo" and not QColor.isValidColorName(str(v)):
            continue
        elif k in s:
            s[k] = v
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


def cor_do_sistema():
    """Cor de destaque do Windows. Devolve None fora do Windows ou se falhar."""
    if sys.platform != "win32":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                            r"Software\Microsoft\Windows\DWM") as k:
            v, _ = winreg.QueryValueEx(k, "AccentColor")
        # AccentColor vem como AABBGGRR
        return QColor((v >> 0) & 0xFF, (v >> 8) & 0xFF, (v >> 16) & 0xFF).name()
    except Exception:
        return None


def ocultar_de_capturas(janela, ocultar):
    """Com True, a janela some de prints e gravações (ShareX, OBS, reuniões), mas não da tela."""
    if sys.platform != "win32":
        return False
    import ctypes
    # 0x11 = WDA_EXCLUDEFROMCAPTURE (Windows 10 2004+); em Windows mais antigo a chamada falha
    return bool(ctypes.windll.user32.SetWindowDisplayAffinity(int(janela.winId()),
                                                               0x11 if ocultar else 0))


def tela_cheia_ativa():
    """True quando há jogo ou apresentação em tela cheia no Windows."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        estado = ctypes.c_int(0)
        if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(estado)) == 0:
            # 3 = D3D em tela cheia, 4 = modo apresentação. O 2 (QUNS_BUSY) fica de
            # fora: a própria camada do rastro, no topo e do tamanho da tela, o dispara.
            if estado.value in (3, 4):
                return True
        import ctypes
        return janela_cobre_monitor(ctypes.windll.user32.GetForegroundWindow())
    except Exception:
        return False


def janela_cobre_monitor(h):
    """Jogo sem borda, vídeo em F11: a janela ocupa o monitor inteiro."""
    import ctypes
    import ctypes.wintypes as wt
    u = ctypes.windll.user32
    # maximizada passa 8 px da borda e, num monitor sem barra de tarefas, cobre tudo
    if not h or u.IsZoomed(h):
        return False
    classe = ctypes.create_unicode_buffer(64)
    u.GetClassNameW(h, classe, 64)
    if classe.value in ("Progman", "WorkerW"):  # área de trabalho também cobre a tela
        return False

    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT),
                    ("rcWork", wt.RECT), ("dwFlags", wt.DWORD)]

    r = wt.RECT()
    u.GetWindowRect(h, ctypes.byref(r))
    mi = MONITORINFO()
    mi.cbSize = ctypes.sizeof(MONITORINFO)
    u.MonitorFromWindow.restype = wt.HMONITOR
    if not u.GetMonitorInfoW(u.MonitorFromWindow(h, 2), ctypes.byref(mi)):  # 2 = o mais próximo
        return False
    m = mi.rcMonitor
    return r.left <= m.left and r.top <= m.top and r.right >= m.right and r.bottom >= m.bottom


def iniciar_com_windows(ligado):
    """Grava ou apaga a entrada em HKCU\\...\\Run. Devolve True se conseguiu."""
    if sys.platform != "win32":
        return False
    try:
        import winreg
        caminho = r"Software\Microsoft\Windows\CurrentVersion\Run"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, caminho, 0,
                            winreg.KEY_SET_VALUE) as k:
            if ligado:
                if getattr(sys, "frozen", False):
                    alvo = f'"{sys.executable}"'
                else:
                    py = Path(sys.executable).with_name("pythonw.exe")
                    exe = py if py.exists() else Path(sys.executable)
                    alvo = f'"{exe}" "{Path(__file__).resolve()}"'
                winreg.SetValueEx(k, APP, 0, winreg.REG_SZ, alvo)
            else:
                try:
                    winreg.DeleteValue(k, APP)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False


# --------------------------------------------------------------------------
# geometria do rastro
# --------------------------------------------------------------------------

def chaikin(pts, voltas):
    """Corta as quinas: cada passada troca um vértice por dois pontos a 1/4 e 3/4.

    É o que remove os nós que aparecem quando o cursor inverte o sentido.
    """
    for _ in range(voltas):
        if len(pts) < 3:
            return pts
        novo = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            novo.append(QPointF(a.x() * 0.75 + b.x() * 0.25, a.y() * 0.75 + b.y() * 0.25))
            novo.append(QPointF(a.x() * 0.25 + b.x() * 0.75, a.y() * 0.25 + b.y() * 0.75))
        novo.append(pts[-1])
        pts = novo
    return pts


def fita(pts, meias):
    """Contorno fechado da cauda: sobe por um lado e volta pelo outro.

    Um polígono só, preenchido de uma vez: onde o rastro se cruza o pixel é
    pintado uma única vez, e é por isso que o brilho fica uniforme. Desenhar
    segmento por segmento com soma de luz era o que criava as bolas claras nas
    curvas, onde os pontos se amontoam.
    """
    n = len(pts)
    esq, dire = [], []
    for i, p in enumerate(pts):
        a = pts[i - 1] if i else pts[0]
        b = pts[i + 1] if i < n - 1 else pts[-1]
        dx, dy = b.x() - a.x(), b.y() - a.y()
        c = math.hypot(dx, dy)
        nx, ny = (-dy / c, dx / c) if c > 1e-6 else (0.0, 0.0)
        w = meias[i]
        esq.append(QPointF(p.x() + nx * w, p.y() + ny * w))
        dire.append(QPointF(p.x() - nx * w, p.y() - ny * w))
    cam = QPainterPath()
    cam.setFillRule(Qt.WindingFill)
    cam.addPolygon(QPolygonF(esq + dire[::-1]))
    cam.closeSubpath()
    return cam


# --------------------------------------------------------------------------
# camada do rastro
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# rastros temáticos e efeitos de clique — porte de prototipo/prototipo.html
# --------------------------------------------------------------------------

NOTAS = ["♪", "♫", "♩", "♬"]

TEMAS = {
    "neon": {"nome": "Neon", "traco": True},
    "faiscas": {"nome": "Faíscas", "traco": True, "taxa": 14, "vida": (0.25, 0.6),
                "vel": (30, 150), "g": 220, "r": (1, 2.8), "aditivo": True, "tinta": 0.5},
    "fogo": {"nome": "Fogo", "traco": False, "taxa": 3, "vida": (0.3, 0.72), "vel": (6, 34),
             "g": -260, "r": (3, 8), "aditivo": True, "rampa": True, "chama": True,
             "viesY": -50, "arraste": 0.9, "tremor": 30},
    "bolhas": {"nome": "Bolhas", "traco": False, "taxa": 7, "vida": (0.35, 0.8),
               "vel": (12, 55), "g": -150, "r": (3, 7), "aditivo": True, "tinta": 0.25,
               "viesY": -30},
    "notas": {"nome": "Notas musicais", "traco": False, "taxa": 11, "vida": (0.9, 1.8),
              "vel": (8, 36), "g": -55, "r": (11, 21), "aditivo": True, "glifo": True,
              "tinta": 0.35, "viesY": -26, "arraste": 0.985, "tremor": 16},
    "fumaca": {"nome": "Fumaça", "traco": False, "taxa": 10, "vida": (0.8, 1.8),
               "vel": (8, 30), "g": -40, "r": (5, 12), "aditivo": False,
               "fixa": (150, 158, 170), "cresce": True, "viesY": -20},
    "spray": {"nome": "Spray", "traco": True, "taxa": 5, "vida": (0.3, 0.7), "vel": (40, 180),
              "g": 160, "r": (0.6, 1.5), "aditivo": True, "tinta": 0.3},
    "poeira": {"nome": "Poeira", "traco": True, "taxa": 18, "vida": (0.6, 1.5),
               "vel": (10, 45), "g": 8, "r": (1, 2.6), "aditivo": True, "tinta": 0.4},
    "penas": {"nome": "Penas", "traco": False, "taxa": 18, "vida": (1.3, 2.4), "vel": (8, 34),
              "g": 30, "r": (6, 10), "aditivo": False, "forma": "pena", "viesY": -22,
              "arraste": 0.96, "tremor": 22},
    "folhas": {"nome": "Folhas", "traco": False, "taxa": 18, "vida": (1.3, 2.4), "vel": (8, 40),
               "g": 55, "r": (6, 10), "aditivo": False, "forma": "folha", "viesY": -26,
               "arraste": 0.96, "tremor": 24},
    # inspirados em animes e em fantasia medieval; desenhos e nomes próprios
    "espiral": {"nome": "Vento espiral", "traco": True, "taxa": 9, "vida": (0.35, 0.7),
                "vel": (0, 0), "g": 0, "r": (2, 3.4), "aditivo": True, "forma": "espiral",
                "fixa": (120, 205, 255)},
    "aura": {"nome": "Aura dourada", "traco": False, "taxa": 3, "vida": (0.25, 0.55),
             "vel": (4, 22), "g": -420, "r": (5, 10), "aditivo": True, "chama": True,
             "fixa": (255, 196, 40), "viesY": -90, "arraste": 0.92, "tremor": 18},
    "runas": {"nome": "Runas élficas", "traco": False, "taxa": 22, "vida": (0.9, 1.6),
              "vel": (4, 16), "g": -18, "r": (5, 8), "aditivo": True, "forma": "runa",
              "fixa": (255, 170, 60), "viesY": -10, "arraste": 0.97},
}
# runas inventadas (não são de nenhum alfabeto real): traços numa célula de -1 a 1
RUNAS = [
    [(0, -1, 0, 1), (0, -0.4, 0.6, -1), (0, 0.1, 0.6, -0.5)],
    [(-0.4, -1, -0.4, 1), (-0.4, -1, 0.5, -0.2), (0.5, -0.2, -0.4, 0.3)],
    [(0, -1, 0, 1), (-0.6, -0.3, 0.6, 0.3), (-0.6, 0.3, 0.6, -0.3)],
    [(-0.5, 1, 0, -1), (0, -1, 0.5, 1), (-0.25, 0.1, 0.25, 0.1)],
    [(0, -1, 0, 1), (0, -0.2, -0.6, -0.8), (0, 0.4, 0.6, -0.2)],
    [(-0.5, -1, -0.5, 1), (0.5, -1, 0.5, 1), (-0.5, -0.5, 0.5, 0.5)],
    [(0, -1, 0.6, 0), (0.6, 0, 0, 1), (0, 1, -0.6, 0), (-0.6, 0, 0, -1)],
    [(0, -1, 0, 1), (0, -1, 0.6, -0.6), (0, 0.2, -0.6, 0.7)],
]
FOLHAS = ["#7cb342", "#c0ca33", "#f9a825", "#ef6c00", "#d84315"]

# rampa de brasa: branco-amarelo ao nascer, vermelho escuro ao morrer
BRASA = [(0, (64, 12, 6)), (0.28, (206, 54, 14)), (0.58, (255, 158, 38)),
         (0.82, (255, 214, 110)), (1, (255, 250, 222))]


def fogo_cor(k):
    for (ka, a), (kb, b) in zip(BRASA, BRASA[1:]):
        if k <= kb or kb == 1:
            f = max(0.0, min(1.0, (k - ka) / max(1e-4, kb - ka)))
            return tuple(round(a[i] + (b[i] - a[i]) * f) for i in range(3))
    return BRASA[-1][1]


def rgba(c, a):
    """(r, g, b) ou QColor com opacidade a, de 0 a 1."""
    q = QColor(c) if isinstance(c, QColor) else QColor(*c)
    q.setAlphaF(max(0.0, min(1.0, a)))
    return q


def bolinha(p, x, y, r, cor):
    p.setPen(Qt.NoPen)
    p.setBrush(cor)
    p.drawEllipse(QPointF(x, y), max(0.0, r), max(0.0, r))


def traco(p, x1, y1, x2, y2, w, cor):
    p.setPen(QPen(cor, max(0.1, w), Qt.SolidLine, Qt.RoundCap))
    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def chama(p, x, y, r, cor):
    """Silhueta de chama: bico em cima, barriga embaixo."""
    c = QPainterPath(QPointF(x, y - r * 1.75))
    c.cubicTo(x + r * 0.95, y - r * 0.55, x + r * 0.85, y + r * 0.75, x, y + r)
    c.cubicTo(x - r * 0.85, y + r * 0.75, x - r * 0.95, y - r * 0.55, x, y - r * 1.75)
    p.fillPath(c, cor)


class Particula:
    """Partícula solta pelo rastro temático (os 'restos' do protótipo)."""

    def __init__(self, x, y, tema):
        t = TEMAS[tema]
        a = random.uniform(0, math.tau)
        v = random.uniform(*t["vel"])
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(a) * v, math.sin(a) * v + t.get("viesY", 0)
        self.r = random.uniform(*t["r"])
        self.vida = self.total = random.uniform(*t["vida"])
        self.t = t
        self.nota = random.choice(NOTAS)
        self.giro = (random.random() - 0.5) * 0.6
        self.ang = random.uniform(0, math.tau)     # penas e folhas giram enquanto caem
        self.vang = random.uniform(-2.0, 2.0)
        self.tom = random.choice(FOLHAS)
        self.runa = random.choice(RUNAS)
        self.cx, self.cy, self.raio = x, y, random.uniform(2, 6)
        if t.get("forma") == "espiral":
            self.vang = random.choice((-1, 1)) * random.uniform(8, 12)

    def passo(self, dt):
        if self.t.get("forma") == "espiral":
            # gira em volta do ponto onde nasceu, abrindo o raio
            self.ang += self.vang * dt
            self.raio += 34 * dt
            self.x = self.cx + math.cos(self.ang) * self.raio
            self.y = self.cy + math.sin(self.ang) * self.raio
            self.vida -= dt
            return self.vida > 0
        ar = self.t.get("arraste", 0.98)
        if self.t.get("tremor"):
            self.vx += (random.random() - 0.5) * self.t["tremor"] * dt * 60
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += self.t["g"] * dt
        self.vx *= ar
        self.vy *= ar
        self.ang += self.vang * dt
        self.vida -= dt
        return self.vida > 0

    def pintar(self, p, cor):
        t, k = self.t, self.vida / self.total
        aditivo = t.get("aditivo", True)
        p.setCompositionMode(QPainter.CompositionMode_Plus if aditivo
                             else QPainter.CompositionMode_SourceOver)
        if t.get("rampa"):
            base = fogo_cor(k)
        elif t.get("fixa"):
            base = t["fixa"]
        else:
            base = clarear(cor, t.get("tinta", 0))
        alfa = k * 0.85 if aditivo else k * 0.4
        if t.get("glifo"):
            p.save()
            p.translate(self.x, self.y)
            p.rotate(math.degrees(self.giro * (1 - k) * 2))
            f = p.font()
            f.setFamilies(["Georgia", "Segoe UI Symbol"])
            f.setPixelSize(max(1, round(self.r * (0.6 + 0.4 * k))))
            p.setFont(f)
            p.setPen(rgba(base, alfa))
            p.drawText(QRect(-40, -40, 80, 80), Qt.AlignCenter, self.nota)
            p.restore()
        elif t.get("forma") == "espiral":
            # cometa curto ao longo da própria órbita
            pts = [QPointF(self.cx + math.cos(self.ang - s * self.vang * 0.012) * self.raio,
                           self.cy + math.sin(self.ang - s * self.vang * 0.012) * self.raio)
                   for s in range(6)]
            for cor, a, w in ((base, alfa * 0.45, self.r * 2.2), ((235, 248, 255), alfa, self.r * 0.8)):
                p.setPen(QPen(rgba(cor, a), w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
                p.drawPolyline(QPolygonF(pts))
        elif t.get("forma") == "runa":
            pintar_runa(p, self.x, self.y, self.r, self.runa, base, min(1.0, k * 1.6))
        elif t.get("forma"):
            r = self.r
            p.save()
            p.translate(self.x, self.y)
            p.rotate(math.degrees(self.ang + 0.5 * math.sin(self.vida * 3)))
            p.setOpacity(p.opacity() * min(1.0, k * 1.8))
            if t["forma"] == "pena":
                c = QPainterPath(QPointF(0, -r))
                c.cubicTo(r * 0.45, -r * 0.5, r * 0.4, r * 0.6, 0, r)
                c.cubicTo(-r * 0.35, r * 0.5, -r * 0.45, -r * 0.5, 0, -r)
                p.fillPath(c, rgba(clarear(cor, 0.82), 0.9))
                traco(p, 0, -r * 0.85, 0, r * 1.3, 0.8, rgba((120, 112, 100), 0.8))
            else:
                c = QPainterPath(QPointF(0, -r))
                c.quadTo(r * 0.8, 0, 0, r)
                c.quadTo(-r * 0.8, 0, 0, -r)
                p.fillPath(c, QColor(self.tom))
                escuro = QColor(self.tom).darker(150)
                traco(p, 0, -r * 0.8, 0, r * 1.25, 0.9, escuro)
            p.restore()
        elif t.get("chama"):
            chama(p, self.x, self.y, self.r * (0.45 + 0.55 * k), rgba(base, alfa * 0.9))
            miolo = (255, 250, 215) if t.get("fixa") else fogo_cor(min(1, k + 0.3))
            chama(p, self.x, self.y - self.r * 0.25, self.r * (0.25 + 0.3 * k),
                  rgba(miolo, alfa * 0.8))
        else:
            r = self.r * (1 + (1 - k) * 1.8) if t.get("cresce") else self.r * (0.35 + 0.65 * k)
            bolinha(p, self.x, self.y, r, rgba(base, alfa))


def jorro(n, vmin, vmax, g, rmin, rmax, vies=0.0):
    parts = []
    for _ in range(n):
        a, v = random.uniform(0, math.tau), random.uniform(vmin, vmax)
        parts.append({"x": 0.0, "y": 0.0, "vx": math.cos(a) * v, "vy": math.sin(a) * v + vies,
                      "r": random.uniform(rmin, rmax), "g": g, "s": random.random()})
    return parts


CONFETE = ["#ff3b47", "#ffb020", "#b4ff39", "#3ad6ff", "#8b5cff", "#ff4fd8", "#ffffff"]


def _tiro():
    p = jorro(14, 70, 220, 280, 1.0, 2.4)
    for _ in range(9):
        p.append({"x": 0.0, "y": 0.0, "vx": 0.0, "vy": 0.0, "g": 0, "r": 0, "s": 0,
                  "rachadura": True, "ang": random.uniform(0, math.tau),
                  "comp": 11 + random.random() * 26, "larg": 0.7 + random.random() * 1.7})
    return p


def _raio():
    """Três descargas: cada uma é uma poligonal quebrada, com galhos curtos."""
    descargas = []
    for _ in range(3):
        ang, pts = random.uniform(0, math.tau), [(0.0, 0.0)]
        n = 7 + random.randrange(4)
        passo = (90 + random.random() * 70) / n
        for _ in range(n):
            ang += (random.random() - 0.5) * 0.9 * 0.5
            x, y = pts[-1]
            pts.append((x + math.cos(ang) * passo, y + math.sin(ang) * passo))
        galhos = []
        for _ in range(2):
            o = pts[2 + random.randrange(len(pts) - 3)]
            ga, gl = random.uniform(0, math.tau), 14 + random.random() * 26
            galhos.append((o, (o[0] + math.cos(ga) * gl, o[1] + math.sin(ga) * gl)))
        descargas.append((pts, galhos))
    return [{"x": 0.0, "y": 0.0, "vx": 0.0, "vy": 0.0, "g": 0, "r": 0, "s": 0,
             "descargas": descargas}]


def _festa():
    parts = []
    for _ in range(30):
        a, v = random.uniform(0, math.tau), 50 + random.random() * 120
        parts.append({"x": 0.0, "y": 0.0, "vx": math.cos(a) * v, "vy": math.sin(a) * v - 70,
                      "g": 300, "r": 2 + random.random() * 2.5, "s": random.random(),
                      "confete": True, "cor": random.choice(CONFETE),
                      "rot": random.uniform(0, math.tau), "vrot": (random.random() - 0.5) * 14,
                      "prop": 1.4 + random.random() * 1.6, "fase": random.uniform(0, math.tau)})
    return parts


def _dinheiro():
    """Poucas notinhas que sobem um pouco e caem balançando."""
    parts = []
    for _ in range(7):
        a, v = random.uniform(-math.pi * 0.85, -math.pi * 0.15), 40 + random.random() * 60
        parts.append({"x": 0.0, "y": 0.0, "vx": math.cos(a) * v, "vy": math.sin(a) * v,
                      "g": 140, "r": 9 + random.random() * 2, "s": random.random(),
                      "confete": True, "rot": random.uniform(-0.6, 0.6),
                      "vrot": (random.random() - 0.5) * 5, "fase": random.uniform(0, math.tau)})
    return parts


# Fumaça, marca de tiro e festa são foscos de propósito: matéria, não brilho.
EFEITOS = {
    "nenhuma": {"nome": "Sem efeito"},
    "faiscas": {"nome": "Faíscas", "dur": 0.8, "aditivo": True, "arraste": 0.94,
                "criar": lambda: jorro(28, 120, 380, 300, 1.2, 3.0)},
    "anel": {"nome": "Anel", "dur": 0.55, "aditivo": True, "criar": lambda: []},
    "estrela": {"nome": "Estrela", "dur": 0.5, "aditivo": True, "criar": lambda: []},
    "poeira": {"nome": "Poeira", "dur": 1.5, "aditivo": True, "arraste": 0.96,
               "criar": lambda: jorro(46, 18, 73, 12, 1.0, 3.0)},
    "fumaca": {"nome": "Fumaça", "dur": 1.8, "aditivo": False, "arraste": 0.97,
               "criar": lambda: jorro(18, 15, 55, -30, 6.0, 14.0, -35)},
    "spray": {"nome": "Spray", "dur": 0.7, "aditivo": True, "arraste": 0.9,
              "criar": lambda: jorro(80, 60, 320, 180, 0.6, 1.4)},
    "faca": {"nome": "Risco de faca", "dur": 0.45, "aditivo": True, "criar": lambda: []},
    "tiro": {"nome": "Marca de tiro", "dur": 1.4, "aditivo": False, "arraste": 0.88,
             "criar": _tiro},
    "raio": {"nome": "Relâmpago", "dur": 0.42, "aditivo": True, "criar": _raio},
    "festa": {"nome": "Festa", "dur": 1.4, "aditivo": False, "arraste": 0.975,
              "criar": _festa},
    "dinheiro": {"nome": "Dinheiro", "dur": 1.3, "aditivo": False, "arraste": 0.97,
                 "criar": _dinheiro},
    "futebol": {"nome": "Bola de futebol na parede", "dur": 0.8, "aditivo": False,
                "criar": lambda: []},
    "basquete": {"nome": "Bola de basquete na parede", "dur": 0.8, "aditivo": False,
                 "criar": lambda: []},
    "cogumelo": {"nome": "Cogumelo pulando", "dur": 1.3, "aditivo": False, "criar": lambda: []},
    "curtir": {"nome": "Curtir (gostei)", "dur": 1.0, "aditivo": False,
               "criar": lambda: _curtir()},
    "coracoes": {"nome": "Corações de live", "dur": 2.0, "aditivo": False, "arraste": 1.0,
                 "criar": lambda: _coracoes()},
    "esfera": {"nome": "Esfera espiral", "dur": 0.9, "aditivo": True, "criar": lambda: _espiral()},
    "aura": {"nome": "Explosão de aura", "dur": 0.9, "aditivo": True, "arraste": 0.93,
             "criar": lambda: _aura()},
    "runas": {"nome": "Círculo de runas", "dur": 1.4, "aditivo": True,
              "criar": lambda: [{"x": 0.0, "y": 0.0, "vx": 0, "vy": 0, "g": 0,
                                 "runa": random.choice(RUNAS)} for _ in range(8)]},
}

CORES_CORACAO = ["#ff3b5c", "#ff6fa1", "#ff9f1a", "#b45cff", "#3ab8ff", "#ffd23a"]


def _coracoes():
    """Corações que sobem balançando, um atrás do outro, como os de live."""
    parts = []
    for i in range(7):
        v, atraso = 95 + random.random() * 55, i * 0.07 + random.random() * 0.05
        parts.append({"x": random.uniform(-16, 16), "y": v * atraso, "vx": 0, "vy": -v, "g": 0,
                      "atraso": atraso, "r": 9 + random.random() * 7,
                      "amp": 14 + random.random() * 18, "fase": random.uniform(0, math.tau),
                      "cor": random.choice(CORES_CORACAO)})
    return parts


def coracao(R):
    c = QPainterPath(QPointF(0, R * 0.9))
    c.cubicTo(-R * 1.3, R * 0.1, -R * 0.75, -R * 0.95, 0, -R * 0.4)
    c.cubicTo(R * 0.75, -R * 0.95, R * 1.3, R * 0.1, 0, R * 0.9)
    return c


def joinha(R):
    """Mão de polegar para cima (desenho próprio), centrada em 0,0."""
    c = QPainterPath()
    c.addRoundedRect(QRectF(-0.95 * R, -0.05 * R, 0.34 * R, 0.95 * R), 0.08 * R, 0.08 * R)
    c.addRoundedRect(QRectF(-0.52 * R, -0.12 * R, 1.3 * R, 1.02 * R), 0.26 * R, 0.26 * R)
    dedo = QPainterPath()
    dedo.addRoundedRect(QRectF(-0.24 * R, -1.0 * R, 0.46 * R, 1.05 * R), 0.22 * R, 0.22 * R)
    c = c.united(QTransform().translate(-0.1 * R, 0).rotate(14).map(dedo))
    return c.simplified()


def pintar_runa(p, x, y, r, runa, cor, opac, giro=0.0):
    """Runa inventada brilhando: halo largo + traço claro."""
    p.save()
    p.translate(x, y)
    p.rotate(giro)
    for c, a, w in ((cor, 0.35 * opac, r * 0.55), ((255, 240, 200), opac, r * 0.2)):
        p.setPen(QPen(rgba(c, a), max(0.6, w), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        for x1, y1, x2, y2 in runa:
            p.drawLine(QPointF(x1 * r, y1 * r), QPointF(x2 * r, y2 * r))
    p.restore()


# confete do curtir: cores vivas, como no botão de gostei das redes de vídeo
CORES_CURTIR = ["#3ea6ff", "#ff4e45", "#ffd60a", "#2bd67b", "#b36bff", "#ff7ac6"]


def _curtir():
    """Estouro em volta do joinha: pontos, tracinhos e papeizinhos, cada um numa direção."""
    parts = []
    for i in range(18):
        a = i / 18 * math.tau + random.uniform(-0.15, 0.15)
        parts.append({"x": 0.0, "y": 0.0, "vx": 0, "vy": 0, "g": 0, "a": a,
                      "dist": 34 + random.random() * 26, "r": 1.6 + random.random() * 1.8,
                      "tipo": i % 3, "cor": random.choice(CORES_CURTIR),
                      "rot": random.uniform(0, 360)})
    return parts


def _espiral():
    """Rajadas de vento girando em volta da esfera."""
    return [{"x": 0.0, "y": 0.0, "vx": 0, "vy": 0, "g": 0, "a": i / 7 * math.tau,
             "r": 16 + random.random() * 14, "larg": 0.8 + random.random() * 1.2}
            for i in range(7)]


def _aura():
    """Fagulhas douradas subindo."""
    return jorro(26, 40, 160, -260, 1.0, 2.4, -60)


def bola_futebol(p, R):
    p.setPen(QPen(QColor("#9a9a9a"), max(1.0, R * 0.07)))  # contorno claro: some no fundo escuro
    p.setBrush(QColor("#f4f4f4"))
    p.drawEllipse(QPointF(0, 0), R, R)
    roda = QPainterPath()
    roda.addEllipse(QPointF(0, 0), R, R)
    p.save()
    p.setClipPath(roda)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#222222"))
    def gomo(cx, cy, r, giro):
        p.drawPolygon(QPolygonF([QPointF(cx + r * math.cos(giro + i * math.tau / 5),
                                         cy + r * math.sin(giro + i * math.tau / 5))
                                 for i in range(5)]))
    gomo(0, 0, R * 0.36, -math.pi / 2)
    p.setPen(QPen(QColor("#222222"), max(1.0, R * 0.06)))
    for i in range(5):
        a = -math.pi / 2 + i * math.tau / 5
        p.drawLine(QPointF(math.cos(a) * R * 0.36, math.sin(a) * R * 0.36),
                   QPointF(math.cos(a) * R * 0.8, math.sin(a) * R * 0.8))
        gomo(math.cos(a) * R * 1.05, math.sin(a) * R * 1.05, R * 0.24, a + math.pi)
    p.restore()


def bola_basquete(p, R):
    g = QLinearGradient(-R, -R, R, R)
    g.setColorAt(0, QColor("#f39a4a"))
    g.setColorAt(1, QColor("#c95a18"))
    p.setPen(QPen(QColor("#2a160c"), max(1.0, R * 0.07)))
    p.setBrush(g)
    p.drawEllipse(QPointF(0, 0), R, R)
    roda = QPainterPath()
    roda.addEllipse(QPointF(0, 0), R, R)
    p.save()
    p.setClipPath(roda)
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor("#2a160c"), max(1.0, R * 0.06)))
    p.drawLine(QPointF(0, -R), QPointF(0, R))
    p.drawLine(QPointF(-R, 0), QPointF(R, 0))
    p.drawEllipse(QPointF(-R * 1.25, 0), R * 0.85, R * 1.15)
    p.drawEllipse(QPointF(R * 1.25, 0), R * 0.85, R * 1.15)
    p.restore()


# Cogumelo original (amanita do mato, sem rosto): não é o desenho de nenhum jogo.
PINTAS = [(-0.55, -0.35, 0.13), (-0.15, -0.62, 0.11), (0.3, -0.45, 0.15),
          (0.62, -0.18, 0.09), (-0.32, -0.12, 0.08), (0.08, -0.2, 0.07)]


def cogumelo(p, R):
    """Base do pé em (0, 0); o chapéu vai até -1,75 R."""
    p.setPen(QPen(QColor("#8a7a64"), max(0.8, R * 0.05)))
    p.setBrush(QColor("#f3ead8"))
    p.drawRoundedRect(QRectF(-R * 0.32, -R * 0.95, R * 0.64, R * 0.95), R * 0.2, R * 0.2)
    p.drawEllipse(QPointF(0, -R * 0.62), R * 0.4, R * 0.08)  # anel do pé
    chapeu = QPainterPath(QPointF(-R, -R * 0.8))
    chapeu.cubicTo(-R * 0.95, -R * 1.9, R * 0.95, -R * 1.9, R, -R * 0.8)
    chapeu.quadTo(0, -R * 0.95, -R, -R * 0.8)
    g = QLinearGradient(0, -R * 1.75, 0, -R * 0.8)
    g.setColorAt(0, QColor("#e8473b"))
    g.setColorAt(1, QColor("#a81f1a"))
    p.setPen(QPen(QColor("#6e1410"), max(0.8, R * 0.05)))
    p.setBrush(g)
    p.drawPath(chapeu)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor("#fbf6ea"))
    for px, py, pr in PINTAS:
        p.drawEllipse(QPointF(px * R, -R * 1.2 + py * R), pr * R * 1.2, pr * R)


class Explosao:
    """Efeito de um clique, centrado onde o botão foi apertado."""

    def __init__(self, tipo, x, y):
        self.tipo, self.d = tipo, EFEITOS[tipo]
        self.x, self.y, self.t = x, y, 0.0
        self.ang0 = random.uniform(0, math.tau)
        self.part = self.d["criar"]()

    def passo(self, dt):
        self.t += dt
        ar = self.d.get("arraste", 0.95)
        for q in self.part:
            if q.get("confete"):
                q["fase"] += dt * 6
                q["vx"] += math.sin(q["fase"]) * 26 * dt
                q["rot"] += q["vrot"] * dt
            q["x"] += q["vx"] * dt
            q["y"] += q["vy"] * dt
            q["vy"] += q["g"] * dt
            q["vx"] *= ar
            q["vy"] *= ar
        return self.t < self.d["dur"]

    def extremos(self):
        """Pontos que a repintura tem de cobrir; 170 px cobre faca, raio e anel."""
        yield self.x - 170, self.y - 170
        yield self.x + 170, self.y + 170
        for q in self.part:
            yield self.x + q["x"], self.y + q["y"]

    def pintar(self, p, base, nucleo):
        k = 1 - self.t / self.d["dur"]
        x, y, tipo = self.x, self.y, self.tipo
        plus, over = QPainter.CompositionMode_Plus, QPainter.CompositionMode_SourceOver
        p.setCompositionMode(plus if self.d["aditivo"] else over)
        if tipo == "anel":
            raio = 6 + (1 - k) * 90
            p.setBrush(Qt.NoBrush)
            for cor, a, w in ((base, k * 0.55, 7 * k), (nucleo, k * 0.7, 2.2 * k)):
                p.setPen(QPen(rgba(cor, a), max(1, w)))
                p.drawEllipse(QPointF(x, y), raio, raio)
        elif tipo == "estrela":
            dentro, fora = 5 + (1 - k) * 16, 10 + (1 - k) * 72
            for i in range(8):
                ang = self.ang0 + i / 8 * math.tau
                cx, cy = math.cos(ang), math.sin(ang)
                for cor, a, w in ((base, k * 0.5, 6 * k), (nucleo, k * 0.75, 2 * k)):
                    traco(p, x + cx * dentro, y + cy * dentro, x + cx * fora, y + cy * fora,
                          max(1, w), rgba(cor, a))
        elif tipo == "faca":
            for g in range(3):
                ag, comp = self.ang0 + g * 0.58, (1 - k) * 150
                dx, dy = math.cos(ag), math.sin(ag)
                ox = x - dx * comp / 2 + (g - 1) * 9 * dy
                oy = y - dy * comp / 2 - (g - 1) * 9 * dx
                for cor, a, w in ((base, k * 0.5, 5 * k), (nucleo, k * 0.95, 1.6 * k)):
                    traco(p, ox, oy, ox + dx * comp, oy + dy * comp, max(1, w), rgba(cor, a))
        elif tipo == "raio":
            fk = k ** 0.6
            bolinha(p, x, y, 26 * fk, rgba((200, 225, 255), fk * 0.35))
            for pts, galhos in self.part[0]["descargas"]:
                for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                    traco(p, x + x1, y + y1, x + x2, y + y2, 7 * fk, rgba((120, 170, 255), fk * 0.3))
                    traco(p, x + x1, y + y1, x + x2, y + y2, 2.4 * fk,
                          rgba((240, 248, 255), fk * 0.95))
                for (x1, y1), (x2, y2) in galhos:
                    traco(p, x + x1, y + y1, x + x2, y + y2, 1.6 * fk,
                          rgba((225, 238, 255), fk * 0.7))
        elif tipo == "festa":
            p.setPen(Qt.NoPen)
            for q in self.part:
                p.save()
                p.translate(x + q["x"], y + q["y"])
                p.rotate(math.degrees(q["rot"]))
                p.setOpacity(p.opacity() * min(1.0, k * 1.6))
                p.fillRect(QRectF(-q["r"] / 2, -q["r"] * q["prop"] / 2, q["r"], q["r"] * q["prop"]),
                           QColor(q["cor"]))
                p.restore()
        elif tipo == "dinheiro":
            for q in self.part:
                w, h = q["r"], q["r"] * 0.5
                p.save()
                p.translate(x + q["x"], y + q["y"])
                p.rotate(math.degrees(q["rot"]))
                p.setOpacity(p.opacity() * min(1.0, k * 1.5))
                p.setPen(QPen(QColor("#1f5c36"), 0.8))
                p.setBrush(QColor("#5fbf7f"))
                p.drawRect(QRectF(-w / 2, -h / 2, w, h))
                p.setBrush(QColor("#d9f2e0"))
                p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(0, 0), h * 0.28, h * 0.28)
                p.restore()
        elif tipo in ("futebol", "basquete"):
            # a bola vem de longe (cresce), amassa na tela e volta encolhendo
            u = self.t / self.d["dur"]
            R, sx, sy = 22.0, 1.0, 1.0
            if u < 0.35:
                R = 4 + 18 * (u / 0.35) ** 2
            elif u < 0.45:
                amassa = math.sin((u - 0.35) / 0.1 * math.pi)
                sx, sy = 1 + 0.25 * amassa, 1 - 0.22 * amassa
            else:
                R = 22 * (1 - 0.6 * (u - 0.45) / 0.55)
            p.save()
            p.translate(x, y)
            p.setOpacity(p.opacity() * min(1.0, (1 - u) / 0.3))
            if 0.35 <= u < 0.65:
                f = 1 - (u - 0.35) / 0.3
                for i in range(8):
                    a = self.ang0 + i * math.tau / 8
                    traco(p, math.cos(a) * (R + 5), math.sin(a) * (R + 5), math.cos(a) * (R + 5 + 10 * f),
                          math.sin(a) * (R + 5 + 10 * f), 1.6, rgba((255, 255, 255), 0.8 * f))
            p.scale(sx, sy)
            p.rotate(math.degrees(self.ang0) + u * 540)
            (bola_futebol if tipo == "futebol" else bola_basquete)(p, R)
            p.restore()
        elif tipo == "curtir":
            # como o "gostei": joinha vazado que se enche, sobe inclinado com mola e volta,
            # enquanto um anel de confete colorido estoura em volta
            u = self.t / self.d["dur"]
            cy = y - 34
            if u < 0.1:
                s, giro, sobe = 1 - 0.15 * u / 0.1, 0.0, 0.0           # afunda ao apertar
            else:
                v = (u - 0.1) / 0.9
                mola = math.exp(-6 * v) * math.cos(v * 14)
                s, giro, sobe = 1 + 0.3 * mola, -24 * mola, 8 * mola
            cheio = min(1.0, max(0.0, (u - 0.08) / 0.1))
            p.save()
            p.translate(x, cy - sobe)
            p.setOpacity(p.opacity() * min(1.0, (1 - u) / 0.25))
            p.rotate(giro)
            p.scale(s, s)
            mao = joinha(24)
            p.fillPath(mao, rgba((255, 255, 255), cheio))
            p.setPen(QPen(rgba((240, 240, 240), 1 - cheio * 0.6), 2.4, Qt.SolidLine, Qt.RoundCap,
                          Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            p.drawPath(mao)
            p.restore()
            if 0.1 < u < 0.75:
                f = (u - 0.1) / 0.65
                sai = 1 - (1 - f) ** 3
                p.setPen(Qt.NoPen)
                for q in self.part:
                    d = 20 + q["dist"] * sai
                    qx, qy = x + math.cos(q["a"]) * d, cy + math.sin(q["a"]) * d
                    cor = rgba(QColor(q["cor"]), 1 - f ** 2)
                    if q["tipo"] == 0:
                        bolinha(p, qx, qy, q["r"] * (1 - 0.5 * f), cor)
                    elif q["tipo"] == 1:
                        ex, ey = math.cos(q["a"]) * 6 * (1 - f), math.sin(q["a"]) * 6 * (1 - f)
                        traco(p, qx - ex, qy - ey, qx, qy, 2.0, cor)
                    else:
                        p.save()
                        p.translate(qx, qy)
                        p.rotate(q["rot"] + 400 * f)
                        p.fillRect(QRectF(-q["r"], -q["r"] * 0.6, q["r"] * 2, q["r"] * 1.2), cor)
                        p.restore()
        elif tipo == "esfera":
            # esfera de vento: cresce, gira rápido, some num clarão
            u = self.t / self.d["dur"]
            R = 20 * min(1.0, u / 0.15) * (1 if u < 0.8 else 1 + (u - 0.8) * 3)
            fk = 1.0 if u < 0.8 else 1 - (u - 0.8) / 0.2
            g = QRadialGradient(QPointF(x, y), R * 1.8)
            g.setColorAt(0, rgba((255, 255, 255), fk))
            g.setColorAt(0.35, rgba((140, 210, 255), 0.85 * fk))
            g.setColorAt(1, rgba((40, 110, 255), 0))
            bolinha(p, x, y, R * 1.8, QBrush(g))
            p.setBrush(Qt.NoBrush)
            for q in self.part:
                a0 = q["a"] + self.t * 22
                rr = q["r"] * min(1.0, u / 0.15)
                p.setPen(QPen(rgba((210, 240, 255), 0.8 * fk), q["larg"], Qt.SolidLine, Qt.RoundCap))
                p.drawArc(QRectF(x - rr, y - rr * 0.55, rr * 2, rr * 1.1),
                          int(-math.degrees(a0) * 16), 110 * 16)
        elif tipo == "aura":
            u = self.t / self.d["dur"]
            ouro, claro = (255, 196, 40), (255, 246, 200)
            raio = 8 + 80 * (1 - (1 - min(1.0, u / 0.5)) ** 2)
            p.setBrush(Qt.NoBrush)
            for cor, a, w in ((ouro, k * 0.6, 9 * k), (claro, k, 2.5 * k)):
                p.setPen(QPen(rgba(cor, a), max(1, w)))
                p.drawEllipse(QPointF(x, y), raio, raio * 0.45)
            for i in range(10):
                a = self.ang0 + i / 10 * math.tau
                base_x = x + math.cos(a) * 14
                alto = (30 + 25 * math.sin(i * 1.7)) * min(1.0, u / 0.2)
                traco(p, base_x, y, base_x, y - alto, 5 * k, rgba(ouro, k * 0.45))
                traco(p, base_x, y, base_x, y - alto * 0.8, 1.6 * k, rgba(claro, k * 0.9))
            for q in self.part:
                bolinha(p, x + q["x"], y + q["y"], q["r"] * (0.4 + 0.6 * k), rgba(claro, k * 0.9))
        elif tipo == "runas":
            # as runas acendem uma a uma num anel que gira; no fim o anel se abre e apaga
            u = self.t / self.d["dur"]
            fim = max(0.0, (u - 0.7) / 0.3)
            R = 34 + 20 * fim
            ouro = (255, 170, 60)
            p.setBrush(Qt.NoBrush)
            for cor, a, w in ((ouro, 0.35 * (1 - fim), 5), ((255, 236, 190), 0.9 * (1 - fim), 1.2)):
                p.setPen(QPen(rgba(cor, a * min(1.0, u / 0.15)), w))
                p.drawEllipse(QPointF(x, y), R - 10, R - 10)
                p.drawEllipse(QPointF(x, y), R + 10, R + 10)
            for i, q in enumerate(self.part):
                acende = min(1.0, max(0.0, (u - i * 0.05) / 0.1))
                a = self.ang0 + i / 8 * math.tau + u * 1.2
                pintar_runa(p, x + math.cos(a) * R, y + math.sin(a) * R, 6, q["runa"], ouro,
                            acende * (1 - fim), math.degrees(a) + 90)
        elif tipo == "coracoes":
            p.setPen(Qt.NoPen)
            for q in self.part:
                vivo = self.t - q["atraso"]
                if vivo < 0:
                    continue
                s = min(1.0, vivo / 0.15) * (1 + 0.25 * max(0.0, 1 - vivo / 0.3))
                p.save()
                p.translate(x + q["x"] + math.sin(vivo * 4 + q["fase"]) * q["amp"] * min(1.0, vivo),
                            y + q["y"])
                p.setOpacity(p.opacity() * min(1.0, (self.d["dur"] - self.t) / 0.7))
                p.scale(s, s)
                p.fillPath(coracao(q["r"]), QColor(q["cor"]))
                p.restore()
        elif tipo == "cogumelo":
            # dois pulinhos, o segundo mais baixo; amassa ao tocar o chão
            u = self.t / self.d["dur"]
            salto, fase = (0, u * 2) if u < 0.5 else (1, u * 2 - 1)
            h = (55, 32)[salto] * 4 * fase * (1 - fase)
            amassa = 1 - min(fase, 1 - fase) / 0.1 if min(fase, 1 - fase) < 0.1 else 0
            p.save()
            p.translate(x, y - h)
            p.setOpacity(p.opacity() * min(1.0, (1 - u) / 0.2))
            p.scale(1 + 0.15 * amassa, 1 - 0.18 * amassa)
            cogumelo(p, 13)
            p.restore()
        elif tipo == "tiro":
            if self.t < 0.14:
                fl = 1 - self.t / 0.14
                p.setCompositionMode(plus)
                bolinha(p, x, y, 10 + 28 * (1 - fl), rgba((255, 236, 190), fl * 0.9))
                p.setCompositionMode(over)
            op = min(1.0, k * 1.4)
            for q in self.part:
                if q.get("rachadura"):
                    cp = q["comp"] * min(1.0, self.t / 0.18)
                    traco(p, x, y, x + math.cos(q["ang"]) * cp, y + math.sin(q["ang"]) * cp,
                          q["larg"], rgba((26, 22, 20), op * 0.85))
                else:
                    bolinha(p, x + q["x"], y + q["y"], q["r"] * (0.4 + 0.6 * k),
                            rgba((62, 54, 48), op * 0.6))
            bolinha(p, x, y, 7.5, rgba((18, 15, 14), op * 0.95))
            bolinha(p, x, y, 4.2, rgba((0, 0, 0), op))
            p.setPen(QPen(rgba((120, 108, 98), op * 0.55), 1.6))
            p.setBrush(Qt.NoBrush)
            p.drawEllipse(QPointF(x, y), 9.5, 9.5)
        else:
            fosco = not self.d["aditivo"]
            for q in self.part:
                cor = (150, 158, 170) if tipo == "fumaca" else (nucleo if q["s"] > 0.5 else base)
                r = q["r"] * (1 + (1 - k) * 1.8) if tipo == "fumaca" else q["r"] * (0.4 + 0.6 * k)
                bolinha(p, x + q["x"], y + q["y"], r, rgba(cor, k * 0.42 if fosco else k * 0.85))


SONS_CLIQUE = {"nenhum": "Sem som", "suave": "Suave", "mecanico": "Mecânico", "estalo": "Estalo"}
_SONS = {}  # (tipo, volume) -> caminho do .wav já gerado


def som_clique(tipo, volume):
    """Sintetiza o som (desenho próprio) num .wav temporário: PlaySound assíncrono não toca da memória."""
    import array
    import tempfile
    import wave
    taxa, ruido = 44100, random.Random(7)  # semente fixa: o mesmo som toda vez

    def onda(t):
        if tipo == "suave":  # "pop" grave que cai de tom
            return math.sin(math.tau * (700 - 2500 * t) * t) * math.exp(-t * 70)
        if tipo == "mecanico":  # duas batidas, como tecla apertando e soltando
            soma = 0.0
            for t0, a in ((0.0, 1.0), (0.045, 0.55)):
                u = t - t0
                if u >= 0:
                    soma += a * (ruido.uniform(-1, 1) * 0.6 + math.sin(math.tau * 2200 * u) * 0.4) \
                        * math.exp(-u * 400)
            return soma
        return (ruido.uniform(-1, 1) * 0.5 + math.sin(math.tau * 4200 * t) * 0.5) * math.exp(-t * 250)

    dur = {"suave": 0.09, "mecanico": 0.08}.get(tipo, 0.05)
    ganho = 32767 * 0.8 * volume / 100
    amostras = array.array("h", (int(max(-1.0, min(1.0, onda(i / taxa))) * ganho)
                                 for i in range(int(dur * taxa))))
    caminho = Path(tempfile.gettempdir()) / f"curcomet_clique_{tipo}_{volume}.wav"
    with wave.open(str(caminho), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(taxa)
        w.writeframes(amostras.tobytes())
    return caminho


def tocar_clique(cfg):
    tipo, volume = cfg.get("somClique"), int(cfg.get("somVolume", 60))
    if tipo not in SONS_CLIQUE or tipo == "nenhum" or sys.platform != "win32":
        return
    try:
        import winsound
        if (tipo, volume) not in _SONS:
            _SONS[(tipo, volume)] = str(som_clique(tipo, volume))
        winsound.PlaySound(_SONS[(tipo, volume)],
                           winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_NODEFAULT)
    except Exception:
        pass  # sem placa de som ou %TEMP% sem escrita: o clique segue sem som


def botao_esquerdo_apertado():
    """Lê o botão na hora: a camada atravessável não recebe o clique."""
    if sys.platform != "win32":
        return False
    import ctypes
    # shortcut: VK_LBUTTON é o botão físico; com botões trocados (canhoto) seria o direito
    return bool(ctypes.windll.user32.GetAsyncKeyState(0x01) & 0x8000)


# --------------------------------------------------------------------------
# gestos com Ctrl: desenhe com o Ctrl apertado e solte
# --------------------------------------------------------------------------

GESTOS = {"horario": "Círculo no sentido horário",
          "antihorario": "Círculo no sentido anti-horário",
          "z": "Z"}


def tecla_apertada(vk):
    if sys.platform != "win32":
        return False
    import ctypes
    return bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)


def _simplificar(pts, eps):
    """Ramer–Douglas–Peucker: fica só com as quinas do traço."""
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    c = math.hypot(dx, dy) or 1e-9
    i, d = max(((i, abs(dy * (x - x1) - dx * (y - y1)) / c)
                for i, (x, y) in enumerate(pts[1:-1], 1)), key=lambda t: t[1])
    if d <= eps:
        return [pts[0], pts[-1]]
    return _simplificar(pts[:i + 1], eps)[:-1] + _simplificar(pts[i:], eps)


def reconhecer_gesto(pts):
    """'horario', 'antihorario', 'z' ou None. pts em coordenadas de tela (y para baixo)."""
    if len(pts) < 6:
        return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    larg, alt = max(xs) - min(xs), max(ys) - min(ys)
    if max(larg, alt) < 60:  # tremido ou movimento curto não é gesto
        return None
    # círculo/espiral: soma do ângulo percorrido em volta do centro do desenho
    cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
    total, ant = 0.0, None
    for x, y in pts:
        if math.hypot(x - cx, y - cy) < 8:
            continue  # perto do centro o ângulo pula à toa
        a = math.atan2(y - cy, x - cx)
        if ant is not None:
            total += (a - ant + math.pi) % math.tau - math.pi
        ant = a
    graus = math.degrees(total)
    if 320 <= abs(graus) <= 900 and min(larg, alt) > 0.4 * max(larg, alt):
        return "horario" if graus > 0 else "antihorario"  # y para baixo: positivo = horário
    # Z: três traços — direita, diagonal para baixo e esquerda, direita
    q = _simplificar(pts, 0.12 * max(larg, alt))
    if len(q) == 4:
        d = [(b[0] - a[0], b[1] - a[1]) for a, b in zip(q, q[1:])]
        reto = lambda v: v[0] > 0 and abs(v[1]) < 0.6 * v[0]
        if reto(d[0]) and reto(d[2]) and d[1][0] < 0 and d[1][1] > 0.4 * abs(d[1][0]):
            return "z"
    return None


TECLAS = {"left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28, "enter": 0x0D,
          "esc": 0x1B, "tab": 0x09, "space": 0x20, "backspace": 0x08, "del": 0x2E,
          "delete": 0x2E, "home": 0x24, "end": 0x23, "pgup": 0x21, "pgdown": 0x22,
          "voltar": 0xA6, "avançar": 0xA7, "avancar": 0xA7, "printscreen": 0x2C, "prtsc": 0x2C,
          "playpause": 0xB3, "nexttrack": 0xB0, "prevtrack": 0xB1, "mute": 0xAD,
          "volumeup": 0xAF, "volumedown": 0xAE}
MODIFICADORES = {"ctrl": 0x11, "alt": 0x12, "shift": 0x10, "win": 0x5B, "meta": 0x5B}
ESTENDIDAS = {0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27, 0x28, 0x2E, 0x5B,
              0xAD, 0xAE, 0xAF, 0xB0, 0xB1, 0xB3}


def partir_teclas(texto):
    """'Alt+Left' -> [0x12, 0x25]. None se alguma parte não for reconhecida."""
    vks = []
    for parte in [t.strip().lower() for t in str(texto).split("+") if t.strip()]:
        if parte in MODIFICADORES:
            vks.append(MODIFICADORES[parte])
        elif parte in TECLAS:
            vks.append(TECLAS[parte])
        elif len(parte) == 1 and parte.isalnum() and parte.isascii():
            vks.append(ord(parte.upper()))
        elif parte.startswith("f") and parte[1:].isdigit() and 1 <= int(parte[1:]) <= 24:
            vks.append(0x70 + int(parte[1:]) - 1)
        else:
            return None
    return vks or None


def executar_acao(texto):
    """Combinação de teclas ('F5', 'Alt+Left'), site (http…) ou programa/arquivo."""
    t = str(texto).strip()
    if not t or sys.platform != "win32":
        return False
    import ctypes
    import os
    vks = partir_teclas(t)
    if vks is None:
        try:
            os.startfile(t)  # o Windows abre site no navegador e programa/arquivo normalmente
            return True
        except OSError:
            return False
    u = ctypes.windll.user32
    for vk in vks:
        u.keybd_event(vk, 0, 1 if vk in ESTENDIDAS else 0, 0)
    for vk in reversed(vks):
        u.keybd_event(vk, 0, (1 if vk in ESTENDIDAS else 0) | 2, 0)  # 2 = KEYEVENTF_KEYUP
    return True


# --------------------------------------------------------------------------
# enfeites do cursor: ar/fogo de foguete e Zzz
# --------------------------------------------------------------------------

def lado_cursor():
    """Tamanho do cursor em px (SM_CXCURSOR, já com a escala da tela)."""
    if sys.platform != "win32":
        return 32
    import ctypes
    return max(32, min(256, ctypes.windll.user32.GetSystemMetrics(13)))


_ESPERA = []  # alças dos cursores de espera do sistema (ocupado e trabalhando)


def carregando():
    """True se o Windows está mostrando o cursor de espera: o efeito faz o papel do círculo."""
    if sys.platform != "win32":
        return False
    import ctypes
    u = ctypes.windll.user32
    if not _ESPERA:
        from ctypes import wintypes

        class Info(ctypes.Structure):
            _fields_ = [("cbSize", wintypes.DWORD), ("flags", wintypes.DWORD),
                        ("hCursor", ctypes.c_void_p), ("pt", wintypes.POINT)]
        ci = Info()
        ci.cbSize = ctypes.sizeof(Info)
        # a alça do cursor do sistema não muda com SetSystemCursor, só o desenho
        u.LoadCursorW.restype = ctypes.c_void_p
        u.LoadCursorW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        _ESPERA.extend([ci, {u.LoadCursorW(None, i) for i in (32514, 32650)}])
    ci, alcas = _ESPERA
    return bool(u.GetCursorInfo(ctypes.byref(ci))) and ci.hCursor in alcas


# Por formato de seta (unidades de 32, bico em 5,3): "traseiras" são as arestas de
# trás, de onde o ar sai; "base" é onde fica (ou ficaria) a perninha, de onde sai o fogo.
FORMAS = {
    "perna": {"traseiras": [((23, 17.2), (14.9, 18)), ((14.8, 27.5), (18.6, 25.7))],
              "base": ((14.8, 27.5), (18.6, 25.7))},
    "sem": {"traseiras": [((22.5, 17.2), (10.8, 18.9)), ((10.8, 18.9), (5, 24.5))],
            "base": ((5, 24.5), (10.8, 18.9))},
    "dardo": {"traseiras": [((26, 16.5), (15.5, 18.5)), ((15.5, 18.5), (12.5, 28))],
              "base": ((15.5, 18.5), (12.5, 28))},
    # shortcut: medida da seta padrão do Windows; esquema de cursor maior fica fora do lugar
    "windows": {"traseiras": [((16, 14), (11, 14)), ((12, 22), (14, 21))],
                "base": ((12, 22), (14, 21))},
}
# eixo da seta, do bico para trás: ar, fogo e fumaça saem nesta inclinação
EIXO = (0.445, 0.897)
EIXO_DARDO = (0.56, 0.83)
TIPOS_JATO = {"ar": "Ar", "fogo": "Fogo", "fumaca": "Fumaça",
              "esteira": "Esteira (ar pelo contorno, vira com o movimento)"}
JATOS_POR_S = {"ar": 20, "fogo": 60, "fumaca": 14, "esteira": 26}


def forma_cursor(chave):
    if chave == "sistema" or chave not in ESTILOS_CURSOR:
        return "windows"
    if chave.startswith("dardo"):
        return "dardo"
    return "sem" if chave.endswith("-s") else "perna"


class Jato:
    """Traço de ar, labareda ou 'z', em coordenadas de tela."""

    def __init__(self, tipo, x, y, vx, vy, vida, r):
        self.tipo, self.x, self.y, self.vx, self.vy, self.r = tipo, x, y, vx, vy, r
        self.vida = self.total = vida

    def passo(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.tipo == "z":
            self.vx = 14 + 10 * math.sin(self.vida * 3)  # sobe balançando
        elif self.tipo == "fumaca":  # freia e sobe um pouco, como fumaça
            self.vx *= 1 - 1.6 * dt
            self.vy = self.vy * (1 - 1.6 * dt) - 12 * dt
        self.vida -= dt
        return self.vida > 0

    def pintar(self, p, cor):
        k = self.vida / self.total
        if self.tipo == "ar":
            # meio translúcido, na cor do rastro/cursor
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            v = math.hypot(self.vx, self.vy) or 1
            traco(p, self.x, self.y, self.x - self.vx / v * self.r, self.y - self.vy / v * self.r,
                  max(1.2, self.r * 0.2), rgba(cor, 0.55 * min(1.0, k * 1.5)))
        elif self.tipo == "esteira":  # o ar da 2.3.0: claro, somado à tela
            p.setCompositionMode(QPainter.CompositionMode_Plus)
            v = math.hypot(self.vx, self.vy) or 1
            traco(p, self.x, self.y, self.x - self.vx / v * self.r, self.y - self.vy / v * self.r,
                  1.4, rgba(clarear(cor, 0.6), 0.8 * k))
        elif self.tipo == "fumaca":  # bolota cinza que cresce e some
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            cinza = QColor("#8d8f96")
            bolinha(p, self.x, self.y, self.r * (1 + 1.0 * (1 - k)), rgba(cinza, 0.3 * min(1.0, k * 1.4)))
        elif self.tipo == "fogo":
            p.setCompositionMode(QPainter.CompositionMode_Plus)
            r = self.r * (0.4 + 0.6 * k)
            bolinha(p, self.x, self.y, r * 1.8, rgba(fogo_cor(k * 0.6), 0.35 * k))  # brasa em volta
            bolinha(p, self.x, self.y, r, rgba(fogo_cor(k), 0.95 * k))
        else:
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            f = p.font()
            f.setFamilies(["Segoe UI", "Arial"])
            f.setBold(True)
            f.setPixelSize(max(1, round(self.r * (1.6 - 0.6 * k))))
            p.setFont(f)
            p.setPen(rgba(clarear(cor, 0.5), min(1.0, k * 2) * 0.9))
            p.drawText(QPointF(self.x, self.y), "z")


class Rastro(QWidget):
    """Camada transparente, sempre no topo e atravessável pelo clique."""

    def __init__(self, cfg):
        super().__init__(None)
        self.cfg = cfg
        self.pontos = deque(maxlen=400)
        self.restos = []          # partículas do rastro temático
        self.explosoes = []       # efeitos de clique em andamento
        self.apertado = False     # botão esquerdo no tique anterior
        self.cabeca = QPointF(*self._cursor())
        self.ultimo = None
        self.pintado = None       # região repintada no quadro anterior
        self.velocidade = 0.0     # px/s, suavizada
        self.t = time.monotonic()
        self.checagem = 0.0
        self.pausado = False
        self.gesto = None         # (início, pontos) enquanto o Ctrl está apertado
        self.jatos = []           # enfeites do cursor (ar, fogo, Zzz)
        self.parado_desde = self.t
        self.prox_z = 0.0
        self.acum = 0.0           # fração de jato ainda não solta
        self.vmov = (0.0, 0.0)    # velocidade do cursor em px/s, suavizada
        self.cur_ant = self._cursor()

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
        self.timer.start(self._intervalo())

    # -- plumbing ---------------------------------------------------------

    def _intervalo(self):
        return max(8, 1000 // max(20, int(self.cfg["fps"])))

    def testar_clique(self, x, y):
        """Efeito e som do clique em x, y (coordenadas da tela); também o botão Testar."""
        if self.cfg["explosao"] in EFEITOS and self.cfg["explosao"] != "nenhuma":
            self.explosoes.append(Explosao(self.cfg["explosao"], x, y))
        tocar_clique(self.cfg)

    def _cursor(self):
        p = QCursor.pos()
        return p.x(), p.y()

    def _cobrir_telas(self):
        r = None
        for tela in QGuiApplication.screens():
            g = tela.geometry()
            r = g if r is None else r.united(g)
        # 1 px a menos em cada borda: cobrindo o monitor inteiro, no topo, o Windows conta
        # a camada como app em tela cheia (QUNS_BUSY) e outros programas se escondem (WinGlass).
        # shortcut: monitor do meio sem tocar nenhuma borda do conjunto ainda fica coberto; aí, uma camada por monitor
        self.setGeometry(r.adjusted(1, 1, -1, -1))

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

    def _paleta(self):
        nome = self.cfg.get("paleta", "")
        if nome == PROPRIO:
            return list(self.cfg.get("degradeProprio") or [])[:2] or None
        return PALETAS.get(nome)

    def cores(self):
        """Cores da cauda, da ponta para a cabeça."""
        nomes = self._paleta()
        return [QColor(c) for c in nomes] if nomes else [self.cor()]

    def cor(self):
        """Cor única do resto do desenho (bola, partículas, cursor): a da cabeça."""
        nomes = self._paleta()
        if nomes:
            return QColor(nomes[-1])
        if self.cfg["corSistema"]:
            c = cor_do_sistema()
            if c:
                return QColor(c)
        return QColor(self.cfg["cor"])

    # -- ciclo ------------------------------------------------------------

    def _folga(self):
        halo = float(self.cfg["brilho"]) * float(self.cfg["halo"]) / 100.0
        return 8 + 3 * halo + float(self.cfg["largura"]) + float(self.cfg["ponta"])

    def _regiao(self):
        """Retângulo a repintar: só onde há cauda e faíscas, com folga para o brilho."""
        extra = [(s.x, s.y) for s in self.restos] + [(j.x, j.y) for j in self.jatos]
        for e in self.explosoes:
            extra.extend(e.extremos())
        xs = [q.x() for q, _ in self.pontos] + [x for x, _ in extra]
        if not xs:
            return None
        ys = [q.y() for q, _ in self.pontos] + [y for _, y in extra]
        o = self.geometry().topLeft()
        folga = self._folga() + (40 if self.restos or self.jatos else 0)  # notas e fumaça crescem até ~40 px
        return QRect(int(min(xs) - o.x() - folga), int(min(ys) - o.y() - folga),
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

    def _limpar(self):
        if self.pontos or self.restos or self.explosoes or self.jatos:
            self.pontos.clear()
            self.restos.clear()
            self.explosoes.clear()
            self.jatos.clear()
            self._repintar()

    def tique(self):
        agora = time.monotonic()
        dt = min(0.1, max(0.001, agora - self.t))
        self.t = agora

        if self.cfg["pausarTelaCheia"] and agora - self.checagem > 1.0:
            self.checagem = agora
            self.pausado = tela_cheia_ativa()

        # gesto funciona com o rastro desligado, mas não em tela cheia
        gesto = not self.pausado and self._gesto(agora)

        if not self.cfg["ligado"] or self.pausado:
            self._limpar()
            self.timer.setInterval(self._intervalo() if gesto else 200)
            return

        apertado = botao_esquerdo_apertado()
        if apertado and not self.apertado:
            self.testar_clique(*self._cursor())
        self.apertado = apertado

        alvo = QPointF(*self._cursor())
        enfeite = self._enfeites(agora, dt, alvo.x(), alvo.y())
        parado = (alvo - self.cabeca).manhattanLength() < 0.5
        # cauda já encolhida e cursor parado: nada muda, não repinta
        if (parado and not self.restos and not self.explosoes
                and len(self.pontos) <= 2):
            self.velocidade = 0.0
            if enfeite:  # ar, fogo ou Zzz continuam com o cursor parado, a 30 quadros
                self.timer.setInterval(max(self._intervalo(), 33))
                self._repintar()
                return
            self.timer.setInterval(self._intervalo() if gesto else 50)
            if not self.cfg["bolaParado"]:
                self._limpar()
            return
        self.timer.setInterval(self._intervalo())

        f = max(0.05, min(1.0, self.cfg["seguir"]))
        anterior = QPointF(self.cabeca)
        self.cabeca += (alvo - self.cabeca) * f

        d = math.hypot(self.cabeca.x() - anterior.x(), self.cabeca.y() - anterior.y())
        # média exponencial: sem ela a velocidade pisca a cada quadro
        self.velocidade += (d / dt - self.velocidade) * 0.25

        if self.ultimo is not None:
            tema = self.cfg["tema"] if self.cfg["tema"] in TEMAS else "neon"
            t = TEMAS[tema]
            if t.get("taxa") and d > t["taxa"] / 8 and len(self.restos) <= 420:
                for _ in range(min(4, max(1, int(d / t["taxa"])))):
                    self.restos.append(Particula(self.cabeca.x(), self.cabeca.y(), tema))
        self.ultimo = QPointF(self.cabeca)

        self.pontos.append((QPointF(self.cabeca), agora))
        # a cauda morre por dois limites: idade (Permanência) e contagem (Comprimento)
        limite = agora - max(0.05, float(self.cfg["permanencia"]))
        while self.pontos and self.pontos[0][1] < limite:
            self.pontos.popleft()
        while len(self.pontos) > max(2, int(self.cfg["comprimento"])):
            self.pontos.popleft()

        self.restos = [s for s in self.restos if s.passo(dt)]
        self.explosoes = [e for e in self.explosoes if e.passo(dt)]
        self._repintar()

    def _enfeites(self, agora, dt, x, y):
        """Atualiza ar/fogo/Zzz. True enquanto houver enfeite na tela."""
        ax, ay = self.cur_ant
        self.cur_ant = (x, y)
        vx, vy = (x - ax) / dt, (y - ay) / dt
        self.vmov = (self.vmov[0] * 0.7 + vx * 0.3, self.vmov[1] * 0.7 + vy * 0.3)
        if abs(x - ax) + abs(y - ay) > 0.5:
            self.parado_desde = agora
        e = lado_cursor() / 32
        if self.cfg["zzz"] and agora - self.parado_desde > float(self.cfg["zzzTempo"]):
            self.prox_z -= dt
            if self.prox_z <= 0:
                self.prox_z = 0.9
                self.jatos.append(Jato("z", x + 16 * e, y + 4 * e, 14, -24, 2.4, 14 * e))
        elif self.cfg["fluxo"] and (self.cfg["fluxoQualquer"] or (
                self.cfg["cursor"] in ESTILOS_CURSOR and self.cfg["cursor"] != "sistema")) and (
                self.cfg["fluxoSempre"] or carregando()):
            self._soltar_jatos(x, y, dt, e)
        self.jatos = [j for j in self.jatos if j.passo(dt)]
        return bool(self.jatos)

    def _soltar_jatos(self, x, y, dt, e):
        forma = forma_cursor(self.cfg["cursor"])
        tipo = self.cfg.get("fluxoTipo", "auto")
        if tipo not in TIPOS_JATO:
            tipo = "ar" if forma in ("perna", "windows") else "fogo"
        ux, uy = EIXO_DARDO if forma == "dardo" else EIXO  # sempre na inclinação da seta
        if tipo == "esteira":  # regra própria: andando, sai do lado contrário ao movimento
            rap = math.hypot(*self.vmov)
            if rap > 150:
                ux, uy = -self.vmov[0] / rap, -self.vmov[1] / rap
        geo = FORMAS[forma]
        self.acum += dt * JATOS_POR_S[tipo]
        while self.acum >= 1:
            self.acum -= 1
            if tipo in ("fogo", "fumaca"):  # sai de onde fica (ou ficaria) a perninha
                (x1, y1), (x2, y2) = geo["base"]
                t = random.random()
                # um pouco para fora: o Windows desenha a seta por cima da camada
                bx, by = x1 + (x2 - x1) * t + ux * 3, y1 + (y2 - y1) * t + uy * 3
                a = math.atan2(uy, ux) + random.uniform(-0.3, 0.3)
                if tipo == "fogo":
                    v, vida, r = 60 + random.random() * 70, 0.25 + random.random() * 0.25, 3 + 3 * random.random()
                else:
                    v, vida, r = 35 + random.random() * 30, 0.6 + random.random() * 0.3, 1.6 + 1.4 * random.random()
                self.jatos.append(Jato(tipo, x + (bx - 5) * e, y + (by - 3) * e,
                                       math.cos(a) * v, math.sin(a) * v, vida, r * e))
            elif tipo == "ar":  # traços curtos saindo das arestas de trás
                (x1, y1), (x2, y2) = random.choice(geo["traseiras"])
                t = random.random()
                px, py = x1 + (x2 - x1) * t + ux * 2, y1 + (y2 - y1) * t + uy * 2
                v = 50 + random.random() * 40
                self.jatos.append(Jato("ar", x + (px - 5) * e, y + (py - 3) * e, ux * v, uy * v,
                                       0.25 + random.random() * 0.2, (2.5 + 3 * random.random()) * e))
            else:  # esteira: ar passando rente ao contorno inteiro, um pouco para fora
                pol = {"sem": SETA_S, "dardo": DARDO}.get(forma, SETA)
                i = random.randrange(len(pol))
                (x1, y1), (x2, y2) = pol[i], pol[(i + 1) % len(pol)]
                cx = sum(q[0] for q in pol) / len(pol)
                cy = sum(q[1] for q in pol) / len(pol)
                t = random.random()
                px, py = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
                n = math.hypot(px - cx, py - cy) or 1
                px, py = px + (px - cx) / n * 1.8, py + (py - cy) / n * 1.8
                v = 90 + random.random() * 70
                self.jatos.append(Jato("esteira", x + (px - 5) * e, y + (py - 3) * e, ux * v, uy * v,
                                       0.3 + random.random() * 0.2, (4 + 5 * random.random()) * e))

    def _gesto(self, agora):
        """Junta o desenho enquanto o Ctrl está apertado; ao soltar, executa a ação."""
        if not self.cfg["gestosLigados"]:
            self.gesto = None
            return False
        if tecla_apertada(0x11):
            if self.gesto is None:
                self.gesto = (agora, [])
            ini, pts = self.gesto
            if pts is not None:
                # Ctrl+clique/arrastar ou Ctrl segurado por muito tempo não é gesto
                if agora - ini > 2.5 or any(tecla_apertada(b) for b in (0x01, 0x02, 0x04)):
                    self.gesto = (ini, None)
                else:
                    pts.append(self._cursor())
            return True
        if self.gesto is not None:
            pts, self.gesto = self.gesto[1], None
            g = reconhecer_gesto(pts) if pts else None
            acao = self.cfg["gestos"].get(g, "") if g else ""
            if acao:
                QTimer.singleShot(0, lambda: executar_acao(acao))
        return False

    # -- desenho ----------------------------------------------------------

    def _fator_velocidade(self):
        if not self.cfg["velocidade"]:
            return 1.0
        k = min(1.0, self.velocidade / 1500.0)
        return 1.0 + (float(self.cfg["velForca"]) / 100.0) * k

    def paintEvent(self, _):
        if not (self.pontos or self.restos or self.explosoes or self.jatos):
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        p.setOpacity(max(0.1, min(1.0, float(self.cfg["opacidade"]) / 100.0)))
        orig = QPointF(self.geometry().topLeft())
        cor = self.cor()

        pts = [q - orig for q, _ in self.pontos]
        if len(pts) >= 2 and TEMAS.get(self.cfg["tema"], TEMAS["neon"])["traco"]:
            self._cauda(p, pts, cor)
        if self.cfg["ponta"] > 0 and pts:
            self._bola(p, pts[-1], cor)

        if self.restos or self.explosoes or self.jatos:
            p.translate(-orig)  # partículas e explosões guardam coordenadas de tela
            for s in self.restos:
                s.pintar(p, cor)
            for j in self.jatos:
                j.pintar(p, cor)
            nucleo = clarear(cor, 0.75)
            for e in self.explosoes:
                e.pintar(p, cor, nucleo)
        p.end()

    def _cauda(self, p, pts, cor):
        cores = self.cores()
        v = self._fator_velocidade()
        largura = max(1.0, float(self.cfg["largura"])) * v
        halo = max(0.0, float(self.cfg["brilho"])) * float(self.cfg["halo"]) / 100.0
        afunil = max(0.0, min(0.98, self.cfg["afunilar"] / 100.0))

        voltas = int(round(min(3, float(self.cfg["suavizar"]) / 34.0)))
        suave = chaikin(pts, voltas) if voltas else pts
        n = len(suave)
        if n < 2:
            return

        # Degradê ao longo da cauda. Numa volta fechada a cabeça fica em cima da
        # ponta e o degradê não teria direção: aí a opacidade vira constante.
        reto = math.hypot(suave[-1].x() - suave[0].x(), suave[-1].y() - suave[0].y()) > 24

        def pintar(escala, alfa, cores):
            meias = []
            for i in range(n):
                t = i / (n - 1)
                meias.append(max(0.4, largura * (1.0 - afunil * (1.0 - t)) * escala / 2.0))
            cam = fita(suave, meias)
            if reto:
                g = QLinearGradient(suave[0], suave[-1])
                paradas = cores if len(cores) > 1 else cores * 2
                for j, c in enumerate(paradas):
                    pos = j / (len(paradas) - 1)
                    g.setColorAt(pos, rgba(c, alfa * pos))  # a opacidade sobe da ponta à cabeça
                p.fillPath(cam, g)
            else:
                p.fillPath(cam, rgba(cores[-1], alfa * 0.8))

        p.setCompositionMode(QPainter.CompositionMode_Plus)  # luz soma entre camadas
        if halo > 0.5:
            pintar(1.0 + halo * 2.2 / max(1.0, largura), 0.10, cores)
            pintar(1.0 + halo * 1.5 / max(1.0, largura), 0.16, cores)
        if min(c.lightness() for c in cores) < 70:
            # preto somado é invisível: com cor escura o corpo é pintado por cima
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        pintar(1.0, 0.75, cores)
        pintar(0.42, 0.85, [clarear(c, 0.75) for c in cores])

    def _bola(self, p, c, cor):
        if not self.cfg["bolaParado"] and self.velocidade < 20:
            return
        r = max(1.0, float(self.cfg["ponta"]) / 2.0)
        halo = max(0.0, float(self.cfg["brilho"])) * float(self.cfg["halo"]) / 100.0
        p.setCompositionMode(QPainter.CompositionMode_Plus)
        p.setPen(Qt.NoPen)
        if halo > 0.5:
            for mult, alfa in ((2.4, 0.10), (1.6, 0.16)):
                cc = QColor(cor)
                cc.setAlphaF(alfa)
                p.setBrush(cc)
                p.drawEllipse(c, r + halo * mult / 2, r + halo * mult / 2)
        cc = QColor(cor)
        cc.setAlphaF(0.85)
        p.setBrush(cc)
        p.drawEllipse(c, r, r)
        nu = clarear(cor, 0.8)
        nu.setAlphaF(0.95)
        p.setBrush(nu)
        p.drawEllipse(c, r * 0.45, r * 0.45)


# --------------------------------------------------------------------------
# menu radial: roda de atalhos que abre com o centro na ponta do cursor
# --------------------------------------------------------------------------

FONTE_ICONES = ["Segoe Fluent Icons", "Segoe MDL2 Assets"]  # vêm com o Windows 10/11
# chave: (nome, código na fonte de ícones do Windows). Conferidos numa imagem, um a um.
ICONES = {
    "camera": ("Câmera", 0xE722), "pasta": ("Pasta", 0xE8B7), "novapasta": ("Nova pasta", 0xE8F4),
    "documento": ("Documento", 0xE8A5), "globo": ("Navegador", 0xE774), "mundo": ("Mundo", 0xE909),
    "email": ("E-mail", 0xE715), "telefone": ("Telefone", 0xE717), "mensagem": ("Mensagem", 0xE8BD),
    "comentario": ("Comentário", 0xE70B), "imagem": ("Imagem", 0xE8B9), "foto": ("Foto", 0xE91B),
    "video": ("Vídeo", 0xE714), "musica": ("Música", 0xE8D6), "fones": ("Fones", 0xE7F6),
    "microfone": ("Microfone", 0xE720), "volume": ("Volume", 0xE767), "mudo": ("Mudo", 0xE74F),
    "tocar": ("Tocar", 0xE768), "pausa": ("Pausa", 0xE769), "proxima": ("Próxima", 0xE893),
    "anterior": ("Anterior", 0xE892), "aleatorio": ("Aleatório", 0xE8B1),
    "calculadora": ("Calculadora", 0xE8EF), "calendario": ("Calendário", 0xE787),
    "relogio": ("Relógio", 0xE823), "cronometro": ("Cronômetro", 0xE916),
    "historico": ("Histórico", 0xE81C), "energia": ("Energia", 0xE7E8), "cadeado": ("Cadeado", 0xE72E),
    "chave": ("Chave", 0xE8D7), "pessoa": ("Pessoa", 0xE77B), "pessoas": ("Pessoas", 0xE716),
    "estrela": ("Estrela", 0xE734), "coracao": ("Coração", 0xEB51), "curtir": ("Curtir", 0xE8E1),
    "raio": ("Raio", 0xE945), "sol": ("Sol", 0xE706), "lua": ("Lua", 0xE708), "nuvem": ("Nuvem", 0xE753),
    "lapis": ("Lápis", 0xE70F), "paleta": ("Paleta", 0xE790), "pincel": ("Pincel", 0xE771),
    "fonte": ("Texto", 0xE8D2), "teclado": ("Teclado", 0xE765), "mouse": ("Mouse", 0xE962),
    "monitor": ("Monitor", 0xE7F4), "notebook": ("Notebook", 0xE7F8), "celular": ("Celular", 0xE8EA),
    "jogo": ("Jogo", 0xE7FC), "wifi": ("Wi-Fi", 0xE701), "bluetooth": ("Bluetooth", 0xE702),
    "baixar": ("Baixar", 0xE896), "enviar": ("Enviar", 0xE898), "link": ("Link", 0xE71B),
    "lista": ("Lista", 0xE71D), "grade": ("Grade", 0xE80A), "janelas": ("Janelas", 0xE7C4),
    "abrir": ("Abrir fora", 0xE8A7), "casa": ("Casa", 0xE80F), "lupa": ("Lupa", 0xE721),
    "engrenagem": ("Engrenagem", 0xE713), "escola": ("Escola", 0xE7BE), "livros": ("Livros", 0xE8F1),
    "livro": ("Livro", 0xE82D), "presente": ("Presente", 0xE719), "carrinho": ("Carrinho", 0xE7BF),
    "cartao": ("Cartão", 0xE8C7), "banco": ("Banco", 0xE825), "predio": ("Prédio", 0xE731),
    "grafico": ("Gráfico", 0xE9F9), "copiar": ("Copiar", 0xE8C8), "colar": ("Colar", 0xE77F),
    "desfazer": ("Desfazer", 0xE7A7), "impressora": ("Impressora", 0xE749), "salvar": ("Salvar", 0xE74E),
    "lixeira": ("Lixeira", 0xE74D), "atualizar": ("Atualizar", 0xE72C), "trocar": ("Trocar", 0xE8AB),
    "info": ("Info", 0xE946), "ajuda": ("Ajuda", 0xE897), "alerta": ("Alerta", 0xE7BA),
    "confirmar": ("Confirmar", 0xE8FB), "fechar": ("Fechar", 0xE711), "mais": ("Mais", 0xE710),
    "olho": ("Olho", 0xE890), "codigo": ("Código", 0xE943), "terminal": ("Terminal", 0xE756),
    "saude": ("Saúde", 0xE95E), "cafe": ("Café", 0xEC32), "carro": ("Carro", 0xE804),
    "sino": ("Sino", 0xEA8F), "bandeira": ("Bandeira", 0xE7C1), "etiqueta": ("Etiqueta", 0xE8EC),
    "quebracabeca": ("Quebra-cabeça", 0xEA86),
}
# (nome, ação para executar_acao, ícone sugerido)
ACOES_PRONTAS = [
    ("Captura de tela (recorte)", "Win+Shift+S", "camera"),
    ("Print Screen", "PrintScreen", "foto"),
    ("Explorador de arquivos", "Win+E", "pasta"),
    ("Mostrar a área de trabalho", "Win+D", "monitor"),
    ("Bloquear o computador", "Win+L", "cadeado"),
    ("Gerenciador de tarefas", "Ctrl+Shift+Esc", "grafico"),
    ("Configurações do Windows", "ms-settings:", "engrenagem"),
    ("Calculadora", "calc", "calculadora"),
    ("Bloco de notas", "notepad", "documento"),
    ("Navegador (Google)", "https://www.google.com", "globo"),
    ("Tocar/pausar mídia", "PlayPause", "tocar"),
    ("Próxima faixa", "NextTrack", "proxima"),
    ("Faixa anterior", "PrevTrack", "anterior"),
    ("Mudo", "Mute", "mudo"),
    ("Aumentar o volume", "VolumeUp", "volume"),
    ("Diminuir o volume", "VolumeDown", "volume"),
    ("Copiar", "Ctrl+C", "copiar"),
    ("Colar", "Ctrl+V", "colar"),
    ("Desfazer", "Ctrl+Z", "desfazer"),
]


def nome_acao(acao):
    """Nome curto que aparece no meio da roda."""
    acao = str(acao).strip()
    for nome, a, _ in ACOES_PRONTAS:
        if a.lower() == acao.lower():
            return nome
    if not acao:
        return "Vazio"
    if acao.lower().startswith(("http://", "https://")):
        return acao.split("//", 1)[1].split("/")[0].removeprefix("www.")
    return Path(acao).stem or acao


def setor(c, r1, r2, a1, a2):
    """Pedaço de anel entre os ângulos a1 e a2 (graus de tela, sentido horário)."""
    fora = QRectF(c.x() - r2, c.y() - r2, 2 * r2, 2 * r2)
    dentro = QRectF(c.x() - r1, c.y() - r1, 2 * r1, 2 * r1)
    s = QPainterPath()
    s.arcMoveTo(fora, -a1)
    s.arcTo(fora, -a1, -(a2 - a1))  # o Qt mede ângulo no sentido anti-horário
    s.arcTo(dentro, -a2, a2 - a1)
    s.closeSubpath()
    return s


def contorno_neon(p, caminho, cor):
    """O neon puro do rastro: halo largo, halo médio, traço e núcleo branco somando luz."""
    p.save()
    p.fillPath(caminho, rgba(cor, 0.12))
    p.setCompositionMode(QPainter.CompositionMode_Plus)
    for w, a in ((16, 0.10), (9, 0.22), (3.6, 0.9)):
        p.strokePath(caminho, QPen(rgba(cor, a), w, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.strokePath(caminho, QPen(rgba(clarear(cor, 0.8), 0.95), 1.3))
    p.restore()


def secoes_radial(cfg):
    n = cfg.get("radialSecoes", 6)
    return n if n in (4, 5, 6) else 6


def pintar_radial(p, cfg, cor_rastro, c, destaque=None):
    """Desenha a roda com centro em c. destaque: índice da seção, "centro" ou None."""
    R = float(cfg["radialTamanho"])
    r = R * 0.38
    n = secoes_radial(cfg)
    passo = 360 / n
    p.setRenderHint(QPainter.Antialiasing, True)
    fundo = QColor(cfg["radialFundo"])
    fundo.setAlphaF(max(0.2, min(1.0, cfg["radialOpacidade"] / 100)))
    claro = fundo.lightness() > 140
    tinta = QColor("#1b1f27") if claro else QColor("#e8ebf2")
    disco = QPainterPath()
    disco.addEllipse(c, R, R)
    p.fillPath(disco, fundo)
    p.setPen(QPen(rgba(tinta, 0.14), 1.2))
    p.setBrush(Qt.NoBrush)
    p.drawEllipse(c, R, R)
    p.drawEllipse(c, r, r)
    for i in range(n):
        a = math.radians(-90 + (i + 0.5) * passo)
        p.drawLine(QPointF(c.x() + math.cos(a) * r, c.y() + math.sin(a) * r),
                   QPointF(c.x() + math.cos(a) * R, c.y() + math.sin(a) * R))
    if isinstance(destaque, int):
        contorno_neon(p, setor(c, r + 3, R - 3, -90 + (destaque - 0.5) * passo + 1.5,
                               -90 + (destaque + 0.5) * passo - 1.5), cor_rastro)
    elif destaque == "centro":
        meio = QPainterPath()
        meio.addEllipse(c, r - 3, r - 3)
        contorno_neon(p, meio, cor_rastro)
    f = QFont()
    f.setFamilies(FONTE_ICONES)
    itens = cfg["radialItens"]
    for i in range(n):
        item = itens[i]
        a = math.radians(-90 + i * passo)
        m = (r + R) / 2
        tam = R * 0.2 * (1.18 if destaque == i else 1.0)
        f.setPixelSize(max(1, round(tam)))
        p.setFont(f)
        p.setPen(cor_rastro if cfg["radialCorRastro"] else QColor(item.get("cor", "#ffffff")))
        p.drawText(QRectF(c.x() + math.cos(a) * m - tam, c.y() + math.sin(a) * m - tam, 2 * tam, 2 * tam),
                   Qt.AlignCenter, chr(ICONES.get(item.get("icone"), ICONES["estrela"])[1]))
    # meio: engrenagem (abre os ajustes) e o nome do que está sob o cursor
    tam = R * 0.13
    f.setPixelSize(max(1, round(tam)))
    p.setFont(f)
    p.setPen(tinta)
    p.drawText(QRectF(c.x() - tam, c.y() - tam * 1.7, 2 * tam, 2 * tam), Qt.AlignCenter,
               chr(ICONES["engrenagem"][1]))
    texto = nome_acao(itens[destaque].get("acao", "")) if isinstance(destaque, int) else "Ajustes"
    g = QFont("Segoe UI")
    g.setPixelSize(max(1, round(R * 0.085)))
    p.setFont(g)
    caixa = QRectF(c.x() - r * 0.85, c.y() + tam * 0.35, r * 1.7, R * 0.22)  # até duas linhas
    p.drawText(caixa, Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, texto)


class MenuRadial(QWidget):
    """A roda na tela. Não toma o foco: as teclas enviadas vão para o programa que estava em uso."""
    MARGEM = 30  # espaço para o brilho neon por fora da roda

    def __init__(self, cfg, rastro, abrir_ajustes):
        super().__init__(None)
        self.cfg, self.rastro, self.abrir_ajustes = cfg, rastro, abrir_ajustes
        self.destaque = None
        self.botoes = False   # botão do mouse apertado no tique anterior
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
                            | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.vigia = QTimer(self)
        self.vigia.timeout.connect(self._vigiar)
        self.gatilho = None     # tecla ou botão que abriu a roda, para o modo segurar
        self.aberta_em = 0.0
        self.mouse_antes = False
        self.direito_em, self.direito_pos = 0.0, None
        # botões do mouse são lidos por polling, como o clique do rastro: sem gancho de mouse
        self.olho = QTimer(self)
        self.olho.timeout.connect(self._olhar_mouse)
        self.olho.start(30)

    def alternar(self, gatilho=None):
        if self.isVisible():
            return self.fechar()
        if not self.cfg["radialLigado"]:
            return
        if gatilho is None:
            gatilho = partir_atalho(self.cfg["atalhos"].get("radial", ""))[1] or None
        self.abrir(gatilho=gatilho)

    def abrir(self, gatilho=None, pos=None):
        R = int(self.cfg["radialTamanho"])
        lado = 2 * (R + self.MARGEM)
        self.resize(lado, lado)
        pos = pos or QCursor.pos()
        tela = QGuiApplication.screenAt(pos) or QGuiApplication.primaryScreen()
        g = tela.geometry()
        if self.cfg["radialPosicao"] == "centro":
            pos = g.center()
        # perto da borda a roda entra na tela em vez de ficar cortada
        x = min(max(pos.x(), g.left() + R + 4), g.right() - R - 4)
        y = min(max(pos.y(), g.top() + R + 4), g.bottom() - R - 4)
        self.move(x - lado // 2, y - lado // 2)
        self.gatilho, self.aberta_em = gatilho, time.monotonic()
        self.destaque = "centro"
        self.botoes = True  # o botão que já estava apertado não fecha a roda
        self.show()
        if sys.platform == "win32":
            import ctypes
            u = ctypes.windll.user32
            get = getattr(u, "GetWindowLongPtrW", u.GetWindowLongW)
            setw = getattr(u, "SetWindowLongPtrW", u.SetWindowLongW)
            h = int(self.winId())
            setw(h, -20, get(h, -20) | 0x08000000 | 0x80)  # WS_EX_NOACTIVATE | WS_EX_TOOLWINDOW
        ocultar_de_capturas(self, self.cfg["ocultarCaptura"])
        self.vigia.start(30)

    def fechar(self):
        self.vigia.stop()
        self.hide()

    def _alvo(self, pt):
        """Seção (índice), "centro" ou None para um ponto da janela."""
        c = QPointF(self.width() / 2, self.height() / 2)
        dx, dy = pt.x() - c.x(), pt.y() - c.y()
        d, R = math.hypot(dx, dy), float(self.cfg["radialTamanho"])
        if d <= R * 0.38:
            return "centro"
        if d > R:
            return None
        passo = 360 / secoes_radial(self.cfg)
        return round((math.degrees(math.atan2(dy, dx)) + 90) / passo) % secoes_radial(self.cfg)

    def _vigiar(self):
        alvo = self._alvo(QPointF(self.mapFromGlobal(QCursor.pos())))
        if alvo != self.destaque and alvo is not None:
            self.destaque = alvo
            self.update()
        modo = self.cfg["radialModo"]
        if self.gatilho and not tecla_apertada(self.gatilho):
            # soltou o que abriu a roda: segurar executa; no automático, só se segurou um pouco
            segurou = time.monotonic() - self.aberta_em > 0.35
            self.gatilho = None
            if modo == "segurar" or (modo == "auto" and segurou):
                self.fechar()
                if isinstance(alvo, int):
                    self._executar(alvo)
                return
        # sem foco, Esc e clique fora são lidos direto do teclado e do mouse
        botoes = tecla_apertada(0x01) or tecla_apertada(0x02)
        if tecla_apertada(0x1B) or (botoes and not self.botoes and alvo is None):
            self.fechar()
        self.botoes = botoes

    def _executar(self, i):
        acao = self.cfg["radialItens"][i].get("acao", "")
        if acao:
            QTimer.singleShot(60, lambda: executar_acao(acao))

    def _olhar_mouse(self):
        modo = self.cfg["radialMouse"]
        vk = {"x1": 0x05, "x2": 0x06, "duplo": 0x02}.get(modo)
        if not vk or not self.cfg["radialLigado"]:
            return
        apertado = tecla_apertada(vk)
        borda, self.mouse_antes = apertado and not self.mouse_antes, apertado
        if not borda or self.isVisible():
            return
        if modo != "duplo":
            return self.alternar(vk)
        agora, pos = time.monotonic(), QCursor.pos()
        if (self.direito_pos is not None and agora - self.direito_em < 0.4
                and (pos - self.direito_pos).manhattanLength() < 12):
            self.direito_pos = None
            self._depois_do_duplo()
        else:
            self.direito_em, self.direito_pos = agora, pos

    def _depois_do_duplo(self):
        # o segundo clique abre o menu de contexto do programa ao soltar; um Esc o fecha
        if tecla_apertada(0x02):
            return QTimer.singleShot(20, self._depois_do_duplo)
        QTimer.singleShot(90, lambda: (executar_acao("Esc"),
                                       QTimer.singleShot(60, lambda: self.abrir())))

    def mousePressEvent(self, e):
        alvo = self._alvo(e.position())
        self.fechar()
        if alvo == "centro":
            self.abrir_ajustes()
        elif isinstance(alvo, int):
            self._executar(alvo)

    def paintEvent(self, e):
        p = QPainter(self)
        pintar_radial(p, self.cfg, self.rastro.cor(), QPointF(self.width() / 2, self.height() / 2),
                      self.destaque)
        p.end()


# --------------------------------------------------------------------------
# snippets: um gatilho digitado (;email) vira o texto guardado
# --------------------------------------------------------------------------

VARIAVEL = re.compile(r"\{\{(date|time|datetime|clipboard)(?:-tz\(([^)]+)\))?(?::([^}]*))?\}\}")
FORMATO_VARIAVEL = {"date": "dd/MM/yyyy", "time": "HH:mm", "datetime": "dd/MM/yyyy HH:mm"}


def expandir_variaveis(texto, agora=None):
    """{{date}}, {{time}}, {{datetime}} e {{clipboard}}; formato do Qt depois de ':' e fuso em
    -tz(America/New_York). Fuso desconhecido fica o do Windows."""
    def troca(m):
        nome, fuso, fmt = m.groups()
        if nome == "clipboard":
            return QGuiApplication.clipboard().text()
        dt = agora or QDateTime.currentDateTime()
        if fuso:
            z = QTimeZone(fuso.strip().encode())
            if z.isValid():
                dt = dt.toTimeZone(z)
        return dt.toString(fmt or FORMATO_VARIAVEL[nome])
    return VARIAVEL.sub(troca, texto)


def digitar(texto, apagar=0, tecla_final=0):
    """Apaga n caracteres, digita o texto (Unicode, não depende do layout) e uma tecla no fim."""
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes as wt

    class Teclado(ctypes.Structure):
        _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                    ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class Mouse(ctypes.Structure):  # só para a união ter o tamanho certo
        _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD),
                    ("dwFlags", wt.DWORD), ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

    class Uniao(ctypes.Union):
        _fields_ = [("ki", Teclado), ("mi", Mouse)]

    class Entrada(ctypes.Structure):
        _fields_ = [("type", wt.DWORD), ("u", Uniao)]

    lista = []

    def tecla(vk=0, scan=0, flags=0):
        for solta in (0, 0x0002):  # KEYEVENTF_KEYUP
            e = Entrada(type=1)
            e.u.ki = Teclado(vk, scan, flags | solta, 0, 0)
            lista.append(e)

    for _ in range(apagar):
        tecla(0x08)
    for ch in texto.replace("\r\n", "\n"):
        if ch == "\n":
            tecla(0x0D)
        else:
            dados = ch.encode("utf-16-le")  # fora do BMP vira par substituto: duas entradas
            for i in range(0, len(dados), 2):
                tecla(0, int.from_bytes(dados[i:i + 2], "little"), 0x0004)  # KEYEVENTF_UNICODE
    if tecla_final:
        tecla(tecla_final)
    if lista:
        arr = (Entrada * len(lista))(*lista)
        ctypes.windll.user32.SendInput(len(lista), arr, ctypes.sizeof(Entrada))


class Snippets(QObject):
    """Gancho de teclado (WH_KEYBOARD_LL) numa thread própria, ligado só se houver snippet.
    O gancho só anota e engole o delimitador; a troca do texto é feita na thread do Qt."""
    achou = Signal(int, int)  # índice do snippet, tecla delimitadora (0 = imediato)

    DELIMITADORES = (0x20, 0x09, 0x0D)

    def __init__(self, cfg):
        super().__init__()
        self.cfg = cfg
        self.thread = None
        self.tid = 0
        self.buffer = ""
        self.janela = 0
        self.achou.connect(self._expandir)

    def atualizar(self):
        """Liga ou desliga o gancho conforme a configuração."""
        quer = (sys.platform == "win32" and self.cfg["snippetsLigados"]
                and any(s["gatilho"] for s in self.cfg["snippets"]))
        if quer and not self.thread:
            self.thread = threading.Thread(target=self._laco, daemon=True)
            self.thread.start()
        elif not quer and self.thread:
            self.parar()

    def parar(self):
        if self.thread and self.tid:
            import ctypes
            ctypes.windll.user32.PostThreadMessageW(self.tid, 0x0012, 0, 0)  # WM_QUIT
            self.thread.join(1)
        self.thread, self.tid = None, 0

    def _laco(self):
        import ctypes
        from ctypes import wintypes as wt
        u, k = ctypes.windll.user32, ctypes.windll.kernel32

        class Kbd(ctypes.Structure):
            _fields_ = [("vkCode", wt.DWORD), ("scanCode", wt.DWORD), ("flags", wt.DWORD),
                        ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]

        PROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wt.WPARAM, wt.LPARAM)
        u.CallNextHookEx.argtypes = (ctypes.c_void_p, ctypes.c_int, wt.WPARAM, wt.LPARAM)
        u.CallNextHookEx.restype = ctypes.c_ssize_t
        u.SetWindowsHookExW.argtypes = (ctypes.c_int, PROC, wt.HINSTANCE, wt.DWORD)
        u.SetWindowsHookExW.restype = ctypes.c_void_p
        u.ToUnicodeEx.argtypes = (wt.UINT, wt.UINT, ctypes.c_char_p, wt.LPWSTR, ctypes.c_int,
                                  wt.UINT, ctypes.c_void_p)
        u.GetKeyboardLayout.restype = ctypes.c_void_p
        estado = ctypes.create_string_buffer(256)
        saida = ctypes.create_unicode_buffer(8)

        def caractere(vk, scan):
            for t in (0x10, 0x11, 0x12):  # shift, ctrl, alt: lidos agora, não da fila desta thread
                estado[t] = b"\x80" if u.GetAsyncKeyState(t) & 0x8000 else b"\x00"
            estado[0x14] = b"\x01" if u.GetKeyState(0x14) & 1 else b"\x00"  # caps lock
            h = u.GetForegroundWindow()
            layout = u.GetKeyboardLayout(u.GetWindowThreadProcessId(h, None))
            # flag 4: não mexe no estado de acento do Windows (senão ´ + a deixaria de dar á)
            n = u.ToUnicodeEx(vk, scan, estado, saida, 8, 4, layout)
            return h, (saida.value[:n] if n > 0 else "")

        def gancho(n, wparam, lparam):
            try:
                if n == 0 and wparam in (0x0100, 0x0104):  # WM_KEYDOWN, WM_SYSKEYDOWN
                    e = Kbd.from_address(lparam)
                    if not e.flags & 0x10 and self._tecla(e.vkCode, e.scanCode, caractere):
                        return 1  # engole o delimitador: a troca manda ele de novo depois
            except Exception:
                pass  # o gancho nunca pode derrubar o teclado
            return u.CallNextHookEx(None, n, wparam, lparam)

        self._proc = PROC(gancho)  # guardado: se o coletor de lixo levar, o Windows chama lixo
        self.tid = k.GetCurrentThreadId()
        h = u.SetWindowsHookExW(13, self._proc, None, 0)
        msg = wt.MSG()
        while u.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            pass
        if h:
            u.UnhookWindowsHookEx(ctypes.c_void_p(h))

    def _tecla(self, vk, scan, caractere):
        """Devolve True para engolir a tecla. Roda dentro do gancho: tem de ser rápido."""
        ctrl, alt = tecla_apertada(0x11), tecla_apertada(0x12)
        if ctrl != alt:  # atalho com Ctrl ou Alt não é texto; os dois juntos são o AltGr
            self.buffer = ""
            return False
        if vk == 0x08:
            self.buffer = self.buffer[:-1]
            return False
        if vk in self.DELIMITADORES:
            i = self._procurar(imediato=False)
            self.buffer = ""
            if i is not None:
                self.achou.emit(i, vk)
                return True
            return False
        janela, ch = caractere(vk, scan)
        if janela != self.janela:
            self.buffer, self.janela = "", janela
        if not ch or not ch.isprintable():
            if vk not in (0x10, 0xA0, 0xA1, 0x14):  # shift e caps não interrompem a palavra
                self.buffer = ""
            return False
        self.buffer = (self.buffer + ch)[-64:]
        i = self._procurar(imediato=True)
        if i is not None:
            self.buffer = ""
            self.achou.emit(i, 0)
            return True  # a última letra do gatilho nem chega ao programa
        return False

    def _procurar(self, imediato):
        for i, s in enumerate(self.cfg["snippets"]):
            g = s["gatilho"]
            if not g or bool(s["imediato"]) != imediato:
                continue
            fim = self.buffer[-len(g):]
            if fim == g or (s["ignorarCaixa"] and fim.lower() == g.lower()):
                return i
        return None

    def _expandir(self, i, delimitador):
        s = self.cfg["snippets"][i]
        apagar = len(s["gatilho"]) - (1 if delimitador == 0 else 0)
        digitar(expandir_variaveis(s["texto"]), apagar, delimitador)
        if self.cfg["snippetsSom"]:
            import winsound
            winsound.MessageBeep(0)


class MenuSnippets(QWidget):
    """Menu rápido: busca e insere um snippet onde está o cursor de texto."""

    def __init__(self, cfg):
        super().__init__(None)
        self.cfg = cfg
        self.anterior = 0
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setStyleSheet("QWidget{background:#1c1f27;color:#e8ebf2;font-size:13px}"
                           "QLineEdit{border:1px solid #3a3f4c;border-radius:6px;padding:6px}"
                           "QListWidget{border:none}"
                           "QListWidget::item{padding:6px;border-radius:6px}"
                           "QListWidget::item:selected{background:#2f3542}")
        v = QVBoxLayout(self)
        v.setContentsMargins(8, 8, 8, 8)
        self.busca = QLineEdit()
        self.busca.setPlaceholderText("Buscar snippet…")
        self.busca.textChanged.connect(self._filtrar)
        self.busca.returnPressed.connect(self._escolher)
        self.lista = QListWidget()
        self.lista.itemActivated.connect(lambda _: self._escolher())
        v.addWidget(self.busca)
        v.addWidget(self.lista)
        self.resize(360, 320)
        self.busca.installEventFilter(self)

    def alternar(self):
        if self.isVisible():
            return self.hide()
        if not self.cfg["snippetsMenu"]:
            return
        if sys.platform == "win32":
            import ctypes
            self.anterior = ctypes.windll.user32.GetForegroundWindow()
        self.busca.clear()
        self._filtrar("")
        pos = QCursor.pos()
        g = (QGuiApplication.screenAt(pos) or QGuiApplication.primaryScreen()).availableGeometry()
        self.move(min(pos.x(), g.right() - self.width()), min(pos.y(), g.bottom() - self.height()))
        self.show()
        self.raise_()
        self.activateWindow()
        self.busca.setFocus()

    def _filtrar(self, texto):
        self.lista.clear()
        t = texto.strip().lower()
        for i, s in enumerate(self.cfg["snippets"]):
            if not s["menu"]:
                continue
            junto = " ".join((s["nome"], s["gatilho"], s["pasta"], s["texto"])).lower()
            if t and t not in junto:
                continue
            rotulo = (f"{s['pasta']} / " if s["pasta"] else "") + (s["nome"] or s["gatilho"])
            item = QListWidgetItem(f"{rotulo}    {s['gatilho']}")
            item.setData(Qt.UserRole, i)
            item.setToolTip(s["texto"][:300])
            self.lista.addItem(item)
        if self.lista.count():
            self.lista.setCurrentRow(0)

    def _escolher(self):
        item = self.lista.currentItem()
        self.hide()
        if not item:
            return
        texto = expandir_variaveis(self.cfg["snippets"][item.data(Qt.UserRole)]["texto"])
        if sys.platform == "win32" and self.anterior:
            import ctypes
            ctypes.windll.user32.SetForegroundWindow(self.anterior)
        QTimer.singleShot(120, lambda: digitar(texto))

    def eventFilter(self, obj, e):
        # setas e Esc na busca andam pela lista / fecham
        if e.type() == QEvent.KeyPress:
            if e.key() == Qt.Key_Escape:
                self.hide()
                return True
            if e.key() in (Qt.Key_Down, Qt.Key_Up):
                r = self.lista.currentRow() + (1 if e.key() == Qt.Key_Down else -1)
                self.lista.setCurrentRow(max(0, min(self.lista.count() - 1, r)))
                return True
        return False

    def changeEvent(self, e):
        if e.type() == QEvent.ActivationChange and not self.isActiveWindow():
            self.hide()  # clicou fora
        super().changeEvent(e)


# --------------------------------------------------------------------------
# atalhos globais (Windows)
# --------------------------------------------------------------------------

# --------------------------------------------------------------------------
# estilos de cursor — desenhos originais do protótipo, ponto quente no bico
# --------------------------------------------------------------------------

ESTILOS_CURSOR = {
    "sistema": "Do Windows (não mexe)",
    "flat": "Flat", "contorno": "Contorno", "duotone": "Duotone", "relevo": "Relevo",
    "neon": "Neon",
    "flat-s": "Flat sem perninha", "contorno-s": "Contorno sem perninha",
    "duotone-s": "Duotone sem perninha", "relevo-s": "Relevo sem perninha",
    "dardo": "Dardo", "dardo-claro": "Dardo de borda clara",
    "mac": "Estilo Mac", "mac-s": "Estilo Mac sem perninha",
    "mac-preto": "Estilo Mac, borda preta", "mac-preto-s": "Mac sem perninha, borda preta",
    "linux": "Estilo Linux escuro", "linux-claro": "Estilo Linux claro",
}
DARDO = [(5, 3), (26, 16.5), (15.5, 18.5), (12.5, 28)]
SETA = [(5, 3), (5, 25), (11, 19.5), (14.8, 27.5), (18.6, 25.7), (14.9, 18), (23, 17.2)]
RABO = [(5, 14.5), (5, 25), (11, 19.5)]
SETA_S = [(5, 3), (5, 24.5), (10.8, 18.9), (22.5, 17.2)]
RABO_S = [(5, 14), (5, 24.5), (10.8, 18.9)]
# papel: (OCR_* do Windows, ponto quente em unidades de 32). Mão de link e alfinete ficam os
# do Windows; espera e trabalhando são a própria seta, o efeito do cursor faz o papel do círculo.
PAPEIS = {
    "seta": (32512, (5, 3)), "texto": (32513, (16, 16)), "espera": (32514, (5, 3)),
    "mira": (32515, (16, 16)), "cima": (32516, (16, 3)), "caneta": (32631, (5, 27)),
    "nwse": (32642, (16, 16)), "nesw": (32643, (16, 16)), "we": (32644, (16, 16)),
    "ns": (32645, (16, 16)), "tudo": (32646, (16, 16)), "proibido": (32648, (5, 3)),
    "trabalhando": (32650, (5, 3)), "ajuda": (32651, (5, 3)),
}
COM_SETA = ("seta", "espera", "trabalhando", "ajuda", "proibido")
ESCURO, CLARO = QColor("#1b1f27"), QColor("#f2f5fa")
JUNTA = (Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)


def _caminho(pontos):
    c = QPainterPath()
    c.addPolygon(QPolygonF([QPointF(*q) for q in pontos]))
    c.closeSubpath()
    return c


def _engrossar(c, largura):
    """Linha vira forma cheia, para levar contorno como as setas."""
    s = QPainterPathStroker()
    s.setWidth(largura)
    s.setCapStyle(Qt.RoundCap)
    s.setJoinStyle(Qt.RoundJoin)
    return s.createStroke(c).simplified()


def _seta_dupla(comprimento=24, haste=2.6, cabeca=9.5, ponta=6.5, angulo=0):
    m, h, H = comprimento / 2, haste / 2, cabeca / 2
    c = _caminho([(16 - m, 16), (16 - m + ponta, 16 - H), (16 - m + ponta, 16 - h),
                  (16 + m - ponta, 16 - h), (16 + m - ponta, 16 - H), (16 + m, 16),
                  (16 + m - ponta, 16 + H), (16 + m - ponta, 16 + h), (16 - m + ponta, 16 + h),
                  (16 - m + ponta, 16 + H)])
    return QTransform().translate(16, 16).rotate(angulo).translate(-16, -16).map(c)


def simbolo(papel):
    """Forma de cada papel sem seta, em unidades de 32, no traço das imagens de referência."""
    if papel in ("we", "ns", "nwse", "nesw"):
        ang = {"we": 0, "ns": 90, "nwse": 45, "nesw": -45}[papel]
        return _seta_dupla(26 if ang % 90 else 24, angulo=ang)
    if papel == "tudo":
        return _seta_dupla(25, 2.4, 8, 5.5).united(_seta_dupla(25, 2.4, 8, 5.5, 90)).simplified()
    if papel == "cima":
        return _caminho([(16, 3), (24, 11.5), (18.2, 11.5), (18.2, 28), (13.8, 28),
                         (13.8, 11.5), (8, 11.5)])
    if papel == "texto":  # I com as pontas curvas
        c = QPainterPath(QPointF(16, 8))
        c.lineTo(16, 24)
        for y, dy in ((5.5, 2.5), (26.5, -2.5)):
            c.moveTo(12, y)
            c.quadTo(16, y, 16, y + dy)
            c.quadTo(16, y, 20, y)
        return _engrossar(c, 1.5)
    if papel == "mira":
        c = QPainterPath(QPointF(16, 5))
        c.lineTo(16, 27)
        c.moveTo(5, 16)
        c.lineTo(27, 16)
        return _engrossar(c, 1.5)
    if papel == "caneta":  # lápis deitado na diagonal, ponta no ponto quente
        c = _caminho([(0, 0), (6, -2.8), (24, -2.8), (26.5, -1.5), (26.5, 1.5), (24, 2.8), (6, 2.8)])
        return QTransform().translate(5, 27).rotate(-45).map(c)
    raise KeyError(papel)


def _selo(papel):
    """Selo no canto da seta: ? de ajuda ou sinal de proibido."""
    roda = QPainterPath()
    roda.addEllipse(QPointF(23.5, 23.5), 6.5, 6.5)
    if papel == "ajuda":
        f = QFont("Segoe UI")
        f.setBold(True)
        f.setPixelSize(10)
        g = QPainterPath()
        g.addText(0, 0, f, "?")
        r = g.boundingRect()
        return roda, g.translated(23.5 - r.center().x(), 23.5 - r.center().y())
    anel = QPainterPath()
    anel.addEllipse(QPointF(23.5, 23.5), 4.6, 4.6)
    barra = QTransform().translate(23.5, 23.5).rotate(45).map(_caminho(
        [(-4.8, -0.9), (4.8, -0.9), (4.8, 0.9), (-4.8, 0.9)]))
    return roda, roda.subtracted(anel).united(barra).simplified()


def _tintas(estilo, c):
    """(borda, recheio, largura da borda) dos estilos cheios."""
    if estilo == "relevo":
        g = QLinearGradient(5, 3, 27, 29)
        g.setColorAt(0, CLARO)
        g.setColorAt(1, QColor("#9aa4b4"))
        return ESCURO, g, 1.0
    return {"flat": (ESCURO, c, 1.2), "duotone": (CLARO, ESCURO, 1.3),
            "dardo": (QColor("#2b2b2e"), c, 1.4), "dardo-claro": (CLARO, c, 1.4),
            "mac": (CLARO, c, 1.3), "mac-preto": (QColor("#000000"), c, 1.3),
            "linux": (CLARO, QColor("#111316"), 1.2),
            "linux-claro": (QColor("#111316"), CLARO, 1.2)}.get(estilo, (ESCURO, c, 1.2))


def _sombra(p, c):
    """Sombra projetada: camadas deslocadas no lugar do feDropShadow do SVG."""
    for dx, dy, a in ((1.0, 1.5, 0.22), (1.4, 2.0, 0.14), (0.6, 1.0, 0.18)):
        p.fillPath(c.translated(dx, dy), rgba((0, 0, 0), a))


def _pintar_forma(p, c, estilo, cor, sombra):
    if estilo == "contorno":
        p.strokePath(c, QPen(cor, 2, *JUNTA))
        return
    if estilo == "neon":
        for w, a in ((6, 0.15), (4, 0.3), (2.2, 1.0)):
            p.strokePath(c, QPen(rgba(cor, a), w, *JUNTA))
        p.strokePath(c, QPen(QColor("#ffffff"), 0.9, *JUNTA))
        return
    if sombra:
        _sombra(p, c)
    borda, recheio, w = _tintas(estilo, cor)
    if estilo == "mac":  # borda escura fina por fora do branco
        p.strokePath(c, QPen(rgba((0, 0, 0), 0.55), (w + 0.8) * 2, *JUNTA))
    p.strokePath(c, QPen(borda, w * 2, *JUNTA))  # metade fica por baixo do recheio
    p.fillPath(c, recheio)


def _pintar_seta(p, sp, estilo, c):
    dardo = estilo.startswith("dardo")
    seta = QPolygonF([QPointF(*q) for q in (DARDO if dardo else SETA_S if sp else SETA)])
    rabo = QPolygonF([QPointF(*q) for q in (RABO_S if sp else RABO)])
    if sp or dardo or estilo in ("relevo", "mac", "mac-preto", "linux", "linux-claro"):
        p.setPen(Qt.NoPen)
        for dx, dy, a in ((1.0, 1.5, 0.22), (1.4, 2.0, 0.14), (0.6, 1.0, 0.18)):
            p.setBrush(rgba((0, 0, 0), a))
            p.drawPolygon(seta.translated(dx, dy))
    if dardo:
        # duas faces, como papel dobrado: clara em cima, escura embaixo
        cima = QPolygonF([QPointF(*q) for q in (DARDO[0], DARDO[1], DARDO[2])])
        baixo = QPolygonF([QPointF(*q) for q in (DARDO[0], DARDO[2], DARDO[3])])
        p.setPen(Qt.NoPen)
        p.setBrush(clarear(c, 0.22))
        p.drawPolygon(cima)
        p.setBrush(c.darker(118))
        p.drawPolygon(baixo)
        p.setPen(QPen(CLARO if estilo == "dardo-claro" else QColor("#2b2b2e"), 2.2, *JUNTA))
        p.setBrush(Qt.NoBrush)
        p.drawPolygon(seta)
    elif estilo == "mac":
        p.setBrush(c)
        p.setPen(QPen(rgba((0, 0, 0), 0.55), 3.4, *JUNTA))  # borda escura fina por fora
        p.drawPolygon(seta)
        p.setPen(QPen(CLARO, 1.9, *JUNTA))
        p.drawPolygon(seta)
    elif estilo in ("mac-preto", "linux", "linux-claro"):
        borda, recheio, _ = _tintas(estilo, c)
        p.setBrush(recheio)
        p.setPen(QPen(borda, 2.0 if estilo == "mac-preto" else 1.7, *JUNTA))
        p.drawPolygon(seta)
    elif estilo == "flat":
        p.setPen(QPen(ESCURO, 1.2, *JUNTA))
        p.setBrush(c)
        p.drawPolygon(seta)
    elif estilo == "contorno":
        p.setPen(QPen(c, 2, *JUNTA))
        p.setBrush(Qt.NoBrush)
        p.drawPolygon(seta)
    elif estilo == "duotone":
        p.setPen(QPen(CLARO, 1.3, *JUNTA))
        p.setBrush(ESCURO)
        p.drawPolygon(seta)
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawPolygon(rabo)
    elif estilo == "relevo":
        g = QLinearGradient(5, 3, 16, 27.5)
        g.setColorAt(0, CLARO)
        g.setColorAt(1, QColor("#9aa4b4"))
        p.setPen(QPen(ESCURO, 1, *JUNTA))
        p.setBrush(g)
        p.drawPolygon(seta)
        g2 = QLinearGradient(5, 14.5, 11, 25)
        g2.setColorAt(0, c)
        g2.setColorAt(1, rgba(c, 0.45))
        p.setPen(Qt.NoPen)
        p.setBrush(g2)
        p.drawPolygon(rabo)
    else:  # neon: halo largo e fraco no lugar do feGaussianBlur
        p.setBrush(Qt.NoBrush)
        for w, a in ((6, 0.15), (4, 0.3), (2.2, 1.0)):
            p.setPen(QPen(rgba(c, a), w, *JUNTA))
            p.drawPolygon(seta)
        p.setPen(QPen(QColor("#ffffff"), 0.9, *JUNTA))
        p.drawPolygon(seta)


def imagem_cursor(chave, cor, lado, papel="seta"):
    """Cursor de 32×32 unidades desenhado em lado×lado px, num dos papéis de PAPEIS."""
    sp = chave.endswith("-s")
    estilo = chave[:-2] if sp else chave
    c = QColor(cor)
    img = QImage(lado, lado, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.scale(lado / 32, lado / 32)
    sombra = sp or estilo.startswith("dardo") or estilo in (
        "relevo", "mac", "mac-preto", "linux", "linux-claro")
    if papel in COM_SETA:
        _pintar_seta(p, sp, estilo, c)
        if papel in ("ajuda", "proibido"):
            roda, glifo = _selo(papel)
            if papel == "ajuda":
                _pintar_forma(p, roda, estilo, c, sombra)
                borda = _tintas(estilo, c)[0] if estilo not in ("contorno", "neon") else c
                p.fillPath(glifo, borda)
            else:
                _pintar_forma(p, glifo, estilo, c, sombra)
    else:
        _pintar_forma(p, simbolo(papel), estilo, c, sombra)
    p.end()
    return img


def seta_do_windows():
    """Arquivo da seta que o usuário usa hoje, para a prévia. None se não houver."""
    if sys.platform != "win32":
        return None
    try:
        import os
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Control Panel\Cursors") as k:
            v, _ = winreg.QueryValueEx(k, "Arrow")
        v = os.path.expandvars(v)
        return v if v and Path(v).exists() else None
    except Exception:
        return None  # esquema padrão do Windows não grava caminho


def restaurar_cursor():
    """Recarrega o esquema de cursores do usuário (desfaz qualquer SetSystemCursor)."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.SystemParametersInfoW(0x0057, 0, None, 0)  # SPI_SETCURSORS


def aplicar_cursor(chave, cor):
    """Troca os cursores do Windows (PAPEIS) pelo estilo escolhido. True se conseguiu."""
    if sys.platform != "win32":
        return False
    if chave not in ESTILOS_CURSOR or chave == "sistema":
        restaurar_cursor()
        return True
    try:
        import ctypes
        import struct
        import tempfile
        from PySide6.QtCore import QBuffer, QByteArray, QIODevice
        u = ctypes.windll.user32
        lado = lado_cursor()
        u.LoadCursorFromFileW.restype = ctypes.c_void_p
        u.SetSystemCursor.argtypes = [ctypes.c_void_p, ctypes.c_uint]
        q = lado % 256  # no .cur, 256 se escreve 0
        ok = True
        for papel, (ocr, (hx, hy)) in PAPEIS.items():
            dados = QByteArray()
            buf = QBuffer(dados)
            buf.open(QIODevice.WriteOnly)
            imagem_cursor(chave, cor, lado, papel).save(buf, "PNG")
            png = bytes(dados)
            quente = round(hx * lado / 32), round(hy * lado / 32)
            cur = struct.pack("<HHHBBBBHHII", 0, 2, 1, q, q, 0, 0, *quente, len(png), 22) + png
            arq = Path(tempfile.gettempdir()) / f"curcomet_{papel}.cur"
            arq.write_bytes(cur)
            h = u.LoadCursorFromFileW(str(arq))
            ok = bool(h) and bool(u.SetSystemCursor(h, ocr)) and ok  # o Windows fica com h
        return ok
    except Exception:
        return False


def assinatura_seta():
    """Desenho atual da seta do Windows, para notar se outro programa a trocou.

    None se a leitura falhou ou se a seta está invisível: quem a esconde de propósito
    (o "Achar o cursor" do WinGlass) desenha outra por cima e depois a devolve."""
    if sys.platform != "win32":
        return None
    import ctypes
    from ctypes import wintypes

    class Icone(ctypes.Structure):
        _fields_ = [("fIcon", wintypes.BOOL), ("x", wintypes.DWORD), ("y", wintypes.DWORD),
                    ("mascara", ctypes.c_void_p), ("cor", ctypes.c_void_p)]

    class Bitmap(ctypes.Structure):
        _fields_ = [("tipo", wintypes.LONG), ("w", wintypes.LONG), ("h", wintypes.LONG),
                    ("linha", wintypes.LONG), ("planos", wintypes.WORD),
                    ("bits", wintypes.WORD), ("dados", ctypes.c_void_p)]
    u, g = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
    u.LoadCursorW.restype = ctypes.c_void_p
    u.LoadCursorW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    u.GetIconInfo.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
    g.GetObjectW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p]
    g.GetBitmapBits.argtypes = [ctypes.c_void_p, wintypes.LONG, ctypes.c_void_p]
    g.DeleteObject.argtypes = [ctypes.c_void_p]
    i = Icone()
    if not u.GetIconInfo(u.LoadCursorW(None, 32512), ctypes.byref(i)):
        return None
    b = Bitmap()
    g.GetObjectW(i.cor or i.mascara, ctypes.sizeof(b), ctypes.byref(b))
    dados = ctypes.create_string_buffer(max(1, b.linha * b.h))
    lidos = g.GetBitmapBits(i.cor or i.mascara, len(dados), dados)
    for h in (i.cor, i.mascara):
        if h:
            g.DeleteObject(h)
    # sem cor, a 1ª metade é a máscara e a 2ª o desenho: tudo 1 e tudo 0 não pinta nada
    meio = len(dados) // 2
    invisivel = not i.cor and dados.raw == b"\xff" * meio + b"\0" * meio
    return None if not lidos or invisivel else (i.x, i.y, b.w, b.h, dados.raw)


MODS = {"ctrl": 0x0002, "alt": 0x0001, "shift": 0x0004, "meta": 0x0008}
WM_HOTKEY = 0x0312


def partir_atalho(texto):
    """'Ctrl+Alt+C' -> (modificadores, código da tecla). (0, 0) se não der."""
    mods, vk = 0, 0
    for parte in [t.strip().lower() for t in str(texto).split("+") if t.strip()]:
        if parte in MODS:
            mods |= MODS[parte]
        elif len(parte) == 1:
            vk = ord(parte.upper())
        elif parte == "space":
            vk = 0x20
        elif parte.startswith("f") and parte[1:].isdigit() and 1 <= int(parte[1:]) <= 24:
            vk = 0x70 + int(parte[1:]) - 1
    return (mods, vk) if (mods and vk) else (0, 0)


class Atalhos(QAbstractNativeEventFilter):
    """Registra combinações no Windows e chama de volta quando são apertadas."""

    def __init__(self, acoes):
        super().__init__()
        self.acoes = acoes            # nome -> função
        self.ids = {}                 # id numérico -> nome
        self.disponivel = sys.platform == "win32"

    def registrar(self, atalhos):
        if not self.disponivel:
            return []
        import ctypes
        u = ctypes.windll.user32
        for ident in list(self.ids):
            u.UnregisterHotKey(None, ident)
        self.ids.clear()
        falhas = []
        for i, (nome, texto) in enumerate(sorted(atalhos.items()), start=1):
            if nome not in self.acoes or not texto:
                continue
            mods, vk = partir_atalho(texto)
            if not vk:
                falhas.append(nome)
                continue
            if u.RegisterHotKey(None, i, mods | 0x4000, vk):  # MOD_NOREPEAT
                self.ids[i] = nome
            else:
                falhas.append(nome)   # outro programa já usa a combinação
        return falhas

    def nativeEventFilter(self, tipo, mensagem):
        if self.disponivel and self.ids:
            try:
                import ctypes.wintypes
                m = ctypes.wintypes.MSG.from_address(int(mensagem))
                if m.message == WM_HOTKEY:
                    nome = self.ids.get(int(m.wParam))
                    if nome:
                        self.acoes[nome]()
                        return True, 0
            except Exception:
                pass  # qualquer tropeço aqui não pode derrubar o laço de eventos
        return False, 0


class BotaoAtalho(QPushButton):
    """Clique e aperte a combinação. Esc cancela, Backspace apaga."""

    def __init__(self, texto, ao_mudar):
        super().__init__(texto or "— nenhum —")
        self.valor = texto or ""
        self.ao_mudar = ao_mudar
        self.capturando = False
        self.clicked.connect(self._capturar)

    def _capturar(self):
        self.capturando = True
        self.setText("aperte a combinação…")
        self.grabKeyboard()

    def _parar(self):
        self.capturando = False
        self.releaseKeyboard()
        self.setText(self.valor or "— nenhum —")

    def keyPressEvent(self, e):
        if not self.capturando:
            return super().keyPressEvent(e)
        k = e.key()
        if k in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta):
            return
        if k == Qt.Key_Escape:
            return self._parar()
        if k == Qt.Key_Backspace:
            self.valor = ""
            self._parar()
            return self.ao_mudar("")
        try:
            texto = QKeySequence(e.keyCombination()).toString()
        except Exception:
            texto = QKeySequence(k).toString()
        if not any(m in texto for m in ("Ctrl", "Alt", "Meta")):
            self.setText("precisa de Ctrl, Alt ou Win")
            QTimer.singleShot(1200, self._parar)
            return
        self.valor = texto
        self._parar()
        self.ao_mudar(texto)


# --------------------------------------------------------------------------
# janelas
# --------------------------------------------------------------------------

SOBRE = f"""<h3 style="margin-bottom:2px">{APP} {VERSAO}</h3>
<p style="margin-top:0;color:#888">Rastro luminoso que acompanha o cursor do mouse.</p>
<p>Os ajustes ficam em <code>{CONFIG}</code>.</p>
<p style="color:#888;font-size:11px">Feito com Qt por meio do PySide6, distribuído
pelo Qt Project sob a licença LGPL v3. Qt é marca da The Qt Company.</p>
"""


class EditorSnippet(QDialog):
    """Novo snippet / editar snippet."""

    def __init__(self, pai, atual, pastas, outros_gatilhos):
        super().__init__(pai)
        self.setWindowTitle("Snippet")
        self.outros = outros_gatilhos
        self.valor = None
        g = QGridLayout(self)
        self.nome = QLineEdit(atual["nome"])
        self.nome.setPlaceholderText("Meu e-mail")
        self.gatilho = QLineEdit(atual["gatilho"])
        self.gatilho.setPlaceholderText(";email")
        self.quando = QComboBox()
        self.quando.addItem("Após espaço, Tab ou Enter", False)
        self.quando.addItem("Imediatamente", True)
        self.quando.setCurrentIndex(1 if atual["imediato"] else 0)
        self.caixa = QCheckBox("Ignorar maiúsculas e minúsculas")
        self.caixa.setChecked(bool(atual["ignorarCaixa"]))
        self.pasta = QComboBox()
        self.pasta.setEditable(True)
        self.pasta.addItems([""] + pastas)
        self.pasta.setCurrentText(atual["pasta"])
        self.menu = QCheckBox("Mostrar no menu rápido")
        self.menu.setChecked(bool(atual["menu"]))
        self.texto = QPlainTextEdit(atual["texto"])
        self.texto.setMinimumHeight(140)
        inserir = QToolButton()
        inserir.setText("Inserir data/hora")
        inserir.setPopupMode(QToolButton.InstantPopup)
        m = QMenu(inserir)
        for rotulo, var in (("Data", "{{date}}"), ("Hora", "{{time}}"), ("Data e hora", "{{datetime}}"),
                            ("Data ISO (2026-12-31)", "{{date:yyyy-MM-dd}}"),
                            ("Dia da semana", "{{date:dddd}}"),
                            ("Hora em Nova York", "{{time-tz(America/New_York):HH:mm}}"),
                            ("Área de transferência", "{{clipboard}}")):
            m.addAction(f"{rotulo}    {var}", lambda var=var: self.texto.insertPlainText(var))
        inserir.setMenu(m)
        self.aviso = QLabel("")
        self.aviso.setStyleSheet("color:#c87")
        linhas = (("Nome", self.nome), ("Gatilho", self.gatilho), ("Expandir", self.quando),
                  ("", self.caixa), ("Pasta", self.pasta), ("", self.menu))
        for r, (rotulo, wd) in enumerate(linhas):
            g.addWidget(QLabel(rotulo), r, 0)
            g.addWidget(wd, r, 1)
        r = len(linhas)
        topo = QHBoxLayout()
        topo.addWidget(QLabel("Texto"))
        topo.addStretch(1)
        topo.addWidget(inserir)
        g.addLayout(topo, r, 0, 1, 2)
        g.addWidget(self.texto, r + 1, 0, 1, 2)
        g.addWidget(self.aviso, r + 2, 0, 1, 2)
        botoes = QHBoxLayout()
        botoes.addStretch(1)
        cancelar, ok = QPushButton("Cancelar"), QPushButton("Salvar")
        ok.setDefault(True)
        cancelar.clicked.connect(self.reject)
        ok.clicked.connect(self._salvar)
        botoes.addWidget(cancelar)
        botoes.addWidget(ok)
        g.addLayout(botoes, r + 3, 0, 1, 2)
        self.resize(460, 480)

    def _salvar(self):
        gatilho = self.gatilho.text().strip()
        if not gatilho or any(ch.isspace() for ch in gatilho):
            return self.aviso.setText("O gatilho precisa de pelo menos um caractere e não pode ter espaço.")
        if gatilho.lower() in self.outros:
            return self.aviso.setText("Outro snippet já usa esse gatilho.")
        if not self.texto.toPlainText():
            return self.aviso.setText("Escreva o texto do snippet.")
        self.valor = {"nome": self.nome.text().strip(), "gatilho": gatilho,
                      "imediato": bool(self.quando.currentData()),
                      "ignorarCaixa": self.caixa.isChecked(), "pasta": self.pasta.currentText().strip(),
                      "menu": self.menu.isChecked(), "texto": self.texto.toPlainText()}
        self.accept()


class Sobre(QDialog):
    def __init__(self, pai):
        super().__init__(pai)
        self.setWindowTitle(f"Sobre o {APP}")
        self.setFixedSize(420, 260)
        v = QVBoxLayout(self)
        t = QTextBrowser()
        t.setOpenExternalLinks(True)
        t.setHtml(SOBRE + f"<p style='color:#888;font-size:11px'>Python "
                          f"{sys.version.split()[0]} · Qt {qt_versao()}</p>")
        v.addWidget(t)
        b = QPushButton("Fechar")
        b.clicked.connect(self.accept)
        linha = QHBoxLayout()
        linha.addStretch(1)
        linha.addWidget(b)
        v.addLayout(linha)


def qt_versao():
    try:
        from PySide6.QtCore import qVersion
        return qVersion()
    except Exception:
        return "?"


ESCALAS = {
    "largura": (1, 30, 1, "{} px", "Largura"),
    "comprimento": (4, 80, 1, "{}", "Comprimento"),
    "brilho": (0, 40, 1, "{} px", "Brilho"),
    "halo": (0, 300, 1, "{} %", "Halo"),
    "permanencia": (5, 150, 100, "{:.2f} s", "Permanência"),
    "afunilar": (0, 98, 1, "{} %", "Afunilamento"),
    "seguir": (5, 100, 100, "{:.2f}", "Perseguição"),
    "suavizar": (0, 100, 1, "{} %", "Suavização"),
    "ponta": (0, 40, 1, "{} px", "Bola da ponta"),
    "velForca": (0, 150, 1, "{} %", "Força da velocidade"),
    "fps": (20, 60, 1, "{} /s", "Quadros por segundo"),
    "opacidade": (10, 100, 1, "{} %", "Opacidade"),
    "zzzTempo": (5, 600, 1, "{} s", "Dormir depois de"),
    "somVolume": (5, 100, 1, "{} %", "Volume"),
    "radialTamanho": (90, 220, 1, "{} px", "Tamanho (raio)"),
    "radialOpacidade": (20, 100, 1, "{} %", "Opacidade do fundo"),
}

TEMAS_APP = {"sistema": "Do Windows", "claro": "Claro", "escuro": "Escuro",
             "vidro-claro": "Claro translúcido", "vidro-escuro": "Escuro translúcido",
             "colorido": "Escuro com botões em degradê"}


def estilo_app(nome, a="#b4ff39", b="#3ad6ff"):
    """Folha de estilo da janela de ajustes. a e b: cores dos botões em degradê."""
    if nome not in TEMAS_APP or nome == "sistema":
        return ""
    claro = nome in ("claro", "vidro-claro")
    fundo, texto, campo, borda = (("#f4f5f8", "#1b1f27", "#ffffff", "#c9ced8") if claro
                                  else ("#16181f", "#e8ebf2", "#232733", "#3a4050"))
    # vidro: cartões e coluna lateral meio transparentes sobre as manchas de cor do fundo
    cartao, linha, leve, forte, sutil = (
        ("rgba(255,255,255,0.62)", "rgba(0,0,0,0.08)", "rgba(0,0,0,0.05)",
         "rgba(255,255,255,0.85)", "#5b6170") if claro else
        ("rgba(255,255,255,0.055)", "rgba(255,255,255,0.10)", "rgba(255,255,255,0.06)",
         "rgba(255,255,255,0.13)", "#a4abba"))
    degrade = f"qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 {a},stop:1 {b})"
    if nome == "colorido":
        botao = f"background:{degrade};color:#101218;font-weight:600;border:none;"
        marcado = f"background:{degrade};color:#101218;"
    else:
        botao = f"background:{campo};color:{texto};border:1px solid {borda};"
        marcado = f"background:{forte};color:{texto};border:1px solid {linha};"
    return f"""
QWidget {{ background:transparent; color:{texto}; }}
QDialog, QMenu, QToolTip, QComboBox QFrame {{ background:{fundo}; }}
QGroupBox {{ background:{cartao}; border:1px solid {linha}; border-radius:14px;
            margin-top:24px; padding:14px 12px 10px 12px; font-weight:600; }}
QGroupBox::title {{ subcontrol-origin:margin; left:6px; padding:0 4px; color:{sutil}; }}
QFrame#nav {{ background:{cartao}; border:1px solid {linha}; border-radius:24px; }}
QToolButton#item {{ border:1px solid transparent; border-radius:16px; padding:6px 2px;
                   color:{sutil}; }}
QToolButton#item:hover {{ background:{leve}; }}
QToolButton#item:checked {{ {marcado} }}
QLabel#subtitulo {{ color:{sutil}; }}
QPushButton {{ {botao} border-radius:10px; padding:6px 14px; }}
QLineEdit, QComboBox {{ background:{campo}; border:1px solid {borda}; border-radius:8px;
                       padding:4px 8px; }}
QComboBox QAbstractItemView {{ background:{campo}; color:{texto}; }}
QPlainTextEdit, QListWidget {{ background:{campo}; border:1px solid {borda}; border-radius:8px; }}
QCheckBox::indicator {{ width:16px; height:16px; border:1px solid {borda}; border-radius:5px;
                       background:{campo}; }}
QCheckBox::indicator:checked {{ background:{degrade}; border:1px solid {a}; }}
QScrollBar:vertical {{ width:8px; background:transparent; margin:2px; }}
QScrollBar::handle:vertical {{ background:{forte}; border-radius:3px; min-height:30px; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page
    {{ background:none; height:0; }}
"""


def degrade_css(cores, altura=22):
    paradas = ", ".join(f"stop:{j / (len(cores) - 1):.2f} {c}" for j, c in enumerate(cores))
    return (f"border:2px solid #444;border-radius:{altura // 2}px;"
            f"background:qlineargradient(x1:0,y1:0,x2:1,y2:0,{paradas});")


# --------------------------------------------------------------------------
# atualização pelo app (Releases do GitHub)
# --------------------------------------------------------------------------

def versao_tupla(texto):
    return tuple(int(n) for n in re.findall(r"\d+", str(texto))[:3])


def ultima_versao():
    """(tag, url do .exe ou None, página do release). Levanta exceção sem internet."""
    import urllib.request
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/latest",
                                 headers={"Accept": "application/vnd.github+json",
                                          "User-Agent": APP})
    with urllib.request.urlopen(req, timeout=10) as r:
        d = json.load(r)
    exes = [a for a in d.get("assets", []) if a.get("name", "").lower().endswith(".exe")]
    exe = next((a for a in exes if "windows" in a["name"].lower()), exes[0] if exes else None)
    return d.get("tag_name", ""), exe and exe.get("browser_download_url"), d.get("html_url", "")


def pode_se_trocar():
    """Só o .exe compilado no Windows troca a si mesmo; rodando o .py, abre a página."""
    return sys.platform == "win32" and getattr(sys, "frozen", False)


def trocar_e_reiniciar(novo):
    """Um .exe não se sobrescreve aberto: um .bat espera o CurComet fechar, troca e reabre."""
    import os
    import subprocess
    import tempfile
    exe = Path(sys.executable)
    bat = Path(tempfile.gettempdir()) / "curcomet_atualizar.bat"
    # tenta por até ~30 s: no --onefile o processo pai ainda segura o .exe por um instante
    bat.write_text(f"""@echo off
chcp 65001 >nul
set n=0
:tenta
ping -n 2 127.0.0.1 >nul
set /a n+=1
move /y "{novo}" "{exe}" >nul 2>&1 && goto pronto
if %n% lss 30 goto tenta
:pronto
start "" "{exe}"
del "%~f0"
""", encoding="utf-8")
    # sem isto o .exe novo herda as variáveis do --onefile atual e procura o python312.dll
    # na pasta _MEI dele, que some quando este fecha ("Failed to load Python DLL")
    env = {k: v for k, v in os.environ.items() if not k.startswith(("_PYI", "_MEIPASS"))}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    subprocess.Popen(["cmd", "/c", str(bat)], creationflags=0x08000000,  # CREATE_NO_WINDOW
                     close_fds=True, cwd=os.path.dirname(exe), env=env)
    QApplication.instance().quit()


class Atualizador(QObject):
    """Consulta e download fora da linha da janela, para ela não congelar."""
    achou = Signal(object)    # (tag, url, página) ou Exception
    baixou = Signal(object)   # Path do .exe novo ou Exception

    def procurar(self):
        def trabalho():
            try:
                self.achou.emit(ultima_versao())
            except Exception as e:
                self.achou.emit(e)
        threading.Thread(target=trabalho, daemon=True).start()

    def baixar(self, url):
        def trabalho():
            import urllib.request
            exe = Path(sys.executable)
            novo = exe.with_name(exe.stem + ".novo.exe")
            try:
                urllib.request.urlretrieve(url, novo)
                if novo.stat().st_size < 1_000_000:  # página de erro no lugar do programa
                    raise OSError("arquivo baixado pequeno demais")
                with open(novo, "rb") as f:
                    if f.read(2) != b"MZ":  # todo .exe do Windows começa assim
                        raise OSError("o arquivo baixado não é um programa do Windows")
                self.baixou.emit(novo)
            except Exception as e:
                try:
                    novo.unlink()
                except OSError:
                    pass
                self.baixou.emit(e)
        threading.Thread(target=trabalho, daemon=True).start()


class Ajustes(QWidget):
    def __init__(self, cfg, rastro, atalhos, aplicar):
        super().__init__()
        self.cfg, self.rastro, self.atalhos, self.aplicar = cfg, rastro, atalhos, aplicar
        self.setWindowTitle(APP)
        self.setMinimumWidth(560)
        self.setMinimumHeight(560)
        self.rotulos = {}
        self.controles = {}
        self.estilo0 = QApplication.style().name()  # para voltar ao visual do Windows
        self.atualizador = Atualizador()
        self.atualizador.achou.connect(self._achou)
        self.atualizador.baixou.connect(self._baixou)
        self.manual = False
        self.radial = None    # MenuRadial e Snippets, ligados pelo main depois de criados
        self.snippets = None

        # coluna de botões à esquerda e uma página por vez, como o painel do WinGlass
        raiz = QHBoxLayout(self)
        raiz.setContentsMargins(12, 12, 12, 12)
        raiz.setSpacing(14)
        nav = QFrame()
        nav.setObjectName("nav")
        nav.setFixedWidth(92)
        lista = QVBoxLayout(nav)
        lista.setContentsMargins(7, 8, 7, 8)
        lista.setSpacing(6)
        self.paginas = QStackedWidget()
        self.itens_nav = []
        grupo = QButtonGroup(self)
        for i, (glifo, rotulo, titulo, sub, pagina) in enumerate((
                ("\ue771", "Rastro", "Rastro", "Cor, traço e movimento do rastro que segue o cursor.",
                 self._aba_rastro()),
                ("\ue945", "Efeitos", "Efeitos", "Rastros temáticos, efeito do clique e estilos de cursor.",
                 self._aba_efeitos()),
                ("\ue765", "Atalhos", "Atalhos e gestos",
                 "Teclas e desenhos com o mouse que comandam o CurComet.", self._aba_atalhos_gestos()),
                ("\uf0e2", "Radial", "Menu radial",
                 "Uma roda de atalhos que abre em volta do cursor com uma combinação de teclas.",
                 self._aba_radial()),
                ("\ue8d2", "Snippets", "Snippets",
                 "Textos prontos que entram no lugar de um gatilho digitado.", self._aba_snippets()),
                ("\ue713", "Sistema", "Sistema", "Aparência, inicialização, atualizações e perfis.",
                 self._aba_sistema()))):
            self.paginas.addWidget(self._rolagem(self._pagina(titulo, sub, pagina)))
            b = self._item_nav(glifo, rotulo)
            grupo.addButton(b, i)
            lista.addWidget(b)
        grupo.idClicked.connect(self.paginas.setCurrentIndex)
        self.grupo_nav = grupo
        grupo.button(0).setChecked(True)
        lista.addStretch(1)
        sobre = self._item_nav("\ue946", "Sobre")
        sobre.setCheckable(False)
        sobre.clicked.connect(lambda: Sobre(self).exec())
        lista.addWidget(sobre)
        raiz.addWidget(nav)

        direita = QVBoxLayout()
        direita.addWidget(self.paginas, 1)
        rodape = QHBoxLayout()
        rodape.addStretch(1)
        reset = QPushButton("Restaurar padrão")
        reset.clicked.connect(self._restaurar)
        rodape.addWidget(reset)
        direita.addLayout(rodape)
        raiz.addLayout(direita, 1)
        self.resize(660, 760)

    # -- abas -------------------------------------------------------------

    def _aba_rastro(self):
        w = QWidget()
        v = QVBoxLayout(w)

        self.chave = QCheckBox("Rastro ligado")
        self.chave.setChecked(self.cfg["ligado"])
        self.chave.toggled.connect(lambda b: self._set("ligado", b))
        v.addWidget(self.chave)

        c = self._grupo(v, "Cor do rastro")
        linha = QHBoxLayout()
        for hexa in PALETA:
            b = QPushButton()
            b.setFixedSize(30, 30)
            b.setStyleSheet(f"background:{hexa};border:2px solid #444;border-radius:15px;")
            b.clicked.connect(lambda _=False, h=hexa: self._cor_unica(h))
            linha.addWidget(b)
        outra = QPushButton("Outra…")
        outra.clicked.connect(self._escolher_cor)
        linha.addWidget(outra)
        linha.addStretch(1)
        c.addLayout(linha)
        self.controles["corSistema"] = cx = QCheckBox("Usar a cor de destaque do Windows")
        cx.setChecked(bool(self.cfg["corSistema"]))
        cx.toggled.connect(lambda b: self._set("corSistema", b))
        c.addWidget(cx)

        c.addWidget(QLabel("Degradê"))
        g = QGridLayout()
        for i, (nome, cores) in enumerate(PALETAS.items()):
            b = QPushButton()
            b.setFixedSize(46, 22)
            b.setToolTip(nome)
            b.setStyleSheet(degrade_css(cores))
            b.clicked.connect(lambda _=False, n=nome: self._set("paleta", n))
            g.addWidget(b, i // 6, i % 6)
        self.botao_proprio = QPushButton("Personalizado…")
        self.botao_proprio.setToolTip("Escolha duas cores para o degradê")
        self.botao_proprio.setStyleSheet(degrade_css(self.cfg["degradeProprio"]) + "color:#101218;")
        self.botao_proprio.clicked.connect(self._degrade_proprio)
        g.addWidget(self.botao_proprio, len(PALETAS) // 6 + 1, 0, 1, 3)
        g.setColumnStretch(6, 1)
        c.addLayout(g)
        c.addLayout(self._grade(["opacidade"]))

        t = self._grupo(v, "Traço")
        t.addLayout(self._grade(["largura", "brilho", "halo", "afunilar", "suavizar", "ponta"]))
        self.controles["bolaParado"] = self._caixa(t, "bolaParado",
                                                   "Manter a bola com o cursor parado")

        m = self._grupo(v, "Movimento")
        m.addLayout(self._grade(["comprimento", "permanencia", "seguir"]))
        self.controles["velocidade"] = self._caixa(m, "velocidade",
                                                   "Rastro reage à velocidade")
        m.addLayout(self._grade(["velForca"]))
        v.addStretch(1)
        return w

    def _aba_atalhos_gestos(self):
        w = QWidget()
        v = QVBoxLayout(w)
        for titulo, sub in (("Atalhos de teclado", self._aba_atalhos()),
                            ("Gestos com o mouse", self._aba_gestos())):
            self._grupo(v, titulo).addWidget(sub)
        v.addStretch(1)
        return w

    def _aba_atalhos(self):
        w = QWidget()
        v = QVBoxLayout(w)
        nota = QLabel("Funcionam com qualquer janela em foco. Clique e aperte a "
                           "combinação; Esc cancela, Backspace apaga.")
        nota.setWordWrap(True)
        v.addWidget(nota)
        g = QGridLayout()
        for r, (nome, rotulo) in enumerate((n, t) for n, t in ACOES.items() if n == "ligar"):
            g.addWidget(QLabel(rotulo), r, 0)
            b = BotaoAtalho(self.cfg["atalhos"].get(nome, ""),
                            lambda t, n=nome: self._set_atalho(n, t))
            g.addWidget(b, r, 1)
        v.addLayout(g)
        self.aviso = QLabel("")
        self.aviso.setStyleSheet("color:#c87")
        self.aviso.setWordWrap(True)
        v.addWidget(self.aviso)
        if not self.atalhos.disponivel:
            self.aviso.setText("Atalhos globais só funcionam no Windows por enquanto.")
        v.addStretch(1)
        return w

    def _aba_gestos(self):
        w = QWidget()
        v = QVBoxLayout(w)
        self.controles["gestosLigados"] = self._caixa(
            v, "gestosLigados", "Gestos com Ctrl ligados")
        nota = QLabel("Segure o Ctrl, desenhe com o mouse e solte o Ctrl. O círculo "
                           "precisa de uma volta inteira (até uma volta e meia).")
        nota.setWordWrap(True)
        v.addWidget(nota)
        g = QGridLayout()
        for r, (nome, rotulo) in enumerate(GESTOS.items()):
            g.addWidget(QLabel(rotulo), r, 0)
            e = QLineEdit(self.cfg["gestos"].get(nome, ""))
            e.setPlaceholderText("nada")
            e.editingFinished.connect(lambda n=nome, e=e: self._set_gesto(n, e.text()))
            g.addWidget(e, r, 1)
        v.addLayout(g)
        nota = QLabel("Escreva teclas (F5, Alt+Left, Ctrl+Shift+T, Voltar), um site "
                      "(https://…) ou o caminho de um programa. Vazio não faz nada.")
        nota.setWordWrap(True)
        v.addWidget(nota)
        v.addStretch(1)
        return w

    def _set_gesto(self, nome, texto):
        self.cfg["gestos"][nome] = texto.strip()
        salvar(self.cfg)

    def _aba_efeitos(self):
        w = QWidget()
        g = QGridLayout(w)
        for r, (chave, rotulo, tabela) in enumerate((
                ("tema", "Rastro temático", {k: v["nome"] for k, v in TEMAS.items()}),
                ("explosao", "Efeito do clique esquerdo",
                 {k: v["nome"] for k, v in EFEITOS.items()}),
                ("cursor", "Estilo do cursor", ESTILOS_CURSOR))):
            c = QComboBox()
            for k, nome in tabela.items():
                c.addItem(nome, k)
            c.setCurrentIndex(max(0, c.findData(self.cfg[chave])))
            c.currentIndexChanged.connect(lambda _, k=chave, c=c: self._set(k, c.currentData()))
            self.controles[chave] = c
            if chave == "cursor":
                # nome longo de estilo não pode alargar a aba (rolagem de lado)
                c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
                c.setMinimumContentsLength(16)
                c.setIconSize(QSize(32, 32))
                self._icones_cursor()
            g.addWidget(QLabel(rotulo), r, 0)
            if chave == "explosao":
                linha = QHBoxLayout()
                linha.addWidget(c, 1)
                teste = QPushButton("Testar")
                teste.setToolTip("Mostra o efeito e toca o som aqui, em cima do botão")
                teste.clicked.connect(lambda _=False, b=teste: self.rastro.testar_clique(
                    b.mapToGlobal(b.rect().center()).x(), b.mapToGlobal(b.rect().center()).y()))
                linha.addWidget(teste)
                g.addLayout(linha, r, 1)
                continue
            g.addWidget(c, r, 1)
        self.previa_papeis = QLabel()
        g.addWidget(self.previa_papeis, 3, 1)
        self._icones_cursor()
        nota = QLabel("Neon é só o traço; os outros temas somam partículas. Fumaça, marca de "
                      "tiro e festa são foscos de propósito. O estilo de cursor troca a seta "
                      "do Windows enquanto o CurComet roda e segue a cor do rastro; ao sair, "
                      "volta o seu.")
        nota.setWordWrap(True)
        nota.setStyleSheet("color:#888")
        g.addWidget(nota, 4, 0, 1, 2)
        caixa = QGroupBox("Enfeites do cursor")
        e = QVBoxLayout(caixa)
        self.controles["fluxo"] = self._caixa(
            e, "fluxo", "Efeito de carregamento no cursor (no lugar do círculo de espera)")
        linha = QHBoxLayout()
        linha.addWidget(QLabel("Efeito"))
        c = QComboBox()
        c.addItem("Automático (ar com perninha, fogo sem)", "auto")
        for k, nome in TIPOS_JATO.items():
            c.addItem(nome, k)
        c.setCurrentIndex(max(0, c.findData(self.cfg["fluxoTipo"])))
        c.currentIndexChanged.connect(lambda _, c=c: self._set("fluxoTipo", c.currentData()))
        self.controles["fluxoTipo"] = c
        linha.addWidget(c, 1)
        e.addLayout(linha)
        self.controles["fluxoSempre"] = self._caixa(
            e, "fluxoSempre", "Mostrar sempre, não só enquanto o Windows está carregando")
        self.controles["fluxoQualquer"] = self._caixa(
            e, "fluxoQualquer", "Também com a seta do Windows (qualquer estilo de cursor)")
        self.controles["zzz"] = self._caixa(e, "zzz", "Zzz quando o cursor fica parado")
        e.addLayout(self._grade(["zzzTempo"]))
        n2 = QLabel("O efeito para quando o Zzz começa.")
        n2.setWordWrap(True)
        n2.setStyleSheet("color:#888")
        e.addWidget(n2)
        g.addWidget(caixa, 5, 0, 1, 2)
        som = QGroupBox("Som do clique")
        sv = QVBoxLayout(som)
        c = QComboBox()
        for k, nome in SONS_CLIQUE.items():
            c.addItem(nome, k)
        c.setCurrentIndex(max(0, c.findData(self.cfg["somClique"])))
        c.currentIndexChanged.connect(lambda _, c=c: self._set("somClique", c.currentData()))
        self.controles["somClique"] = c
        self._opcao(sv, "Som", "Toca a cada clique esquerdo; ao escolher, você ouve uma vez.", c)
        sv.addLayout(self._grade(["somVolume"]))
        g.addWidget(som, 6, 0, 1, 2)
        g.setRowStretch(7, 1)
        return w

    def _opcao(self, v, titulo, descricao, controle):
        """Linha no jeito dos ajustes do Windows: título e descrição à esquerda, controle à direita."""
        linha = QHBoxLayout()
        textos = QVBoxLayout()
        textos.setSpacing(1)
        t = QLabel(titulo)
        t.setStyleSheet("font-weight:600")
        textos.addWidget(t)
        if descricao:
            d = QLabel(descricao)
            d.setWordWrap(True)
            d.setStyleSheet("color:#888")
            textos.addWidget(d)
        linha.addLayout(textos, 1)
        linha.addWidget(controle, 0, Qt.AlignVCenter)
        v.addLayout(linha)
        return controle

    def _combo(self, chave, opcoes):
        c = QComboBox()
        for k, nome in opcoes:
            c.addItem(nome, k)
        c.setCurrentIndex(max(0, c.findData(self.cfg[chave])))
        c.currentIndexChanged.connect(lambda _, k=chave, c=c: self._set(k, c.currentData()))
        self.controles[chave] = c
        return c

    def _aba_radial(self):
        w = QWidget()
        v = QVBoxLayout(w)
        m = self._grupo(v, "Abrir")
        lig = QCheckBox()
        lig.setChecked(bool(self.cfg["radialLigado"]))
        lig.toggled.connect(lambda b: self._set("radialLigado", b))
        self.controles["radialLigado"] = lig
        self._opcao(m, "Usar o menu radial",
                    "Uma roda de ações em volta do cursor, aberta por um atalho ou botão do mouse.", lig)
        self._opcao(m, "Atalho de teclado", "Clique e aperte a combinação. Backspace apaga.",
                    BotaoAtalho(self.cfg["atalhos"].get("radial", ""),
                                lambda t: self._set_atalho("radial", t)))
        self._opcao(m, "Botão do mouse",
                    "Os botões laterais continuam fazendo voltar/avançar no navegador.",
                    self._combo("radialMouse", (("nenhum", "Nenhum"),
                                                ("x1", "Botão lateral de trás"),
                                                ("x2", "Botão lateral da frente"),
                                                ("duplo", "Dois cliques rápidos no direito"))))
        self._opcao(m, "Comportamento de abertura",
                    "Apertar deixa a roda aberta para clicar. Segurar executa a seção sob o "
                    "cursor ao soltar.",
                    self._combo("radialModo", (("auto", "Apertar ou segurar"),
                                               ("pressionar", "Apertar"), ("segurar", "Segurar"))))
        self._opcao(m, "Abre", "",
                    self._combo("radialPosicao", (("ponteiro", "No ponteiro"),
                                                  ("centro", "No centro da tela"))))
        teste = QPushButton("Experimentar")
        teste.clicked.connect(lambda: self.radial and self.radial.abrir())
        self._opcao(m, "Testar agora", "Abre a roda aqui. Esc ou um clique fora fecha.", teste)

        a = self._grupo(v, "Aparência")
        c = QComboBox()
        for n in (4, 5, 6):
            c.addItem(f"{n} seções", n)
        c.setCurrentIndex(max(0, c.findData(secoes_radial(self.cfg))))
        c.currentIndexChanged.connect(lambda _: self._set("radialSecoes", c.currentData()))
        self.controles["radialSecoes"] = c
        self._opcao(a, "Seções", "", c)
        a.addLayout(self._grade(["radialTamanho", "radialOpacidade"]))
        self.botao_fundo_radial = QPushButton()
        self.botao_fundo_radial.setFixedSize(30, 30)
        self.botao_fundo_radial.clicked.connect(self._fundo_radial)
        self._opcao(a, "Cor do fundo", "", self.botao_fundo_radial)
        self.controles["radialCorRastro"] = self._caixa(
            a, "radialCorRastro", "Usar a cor do rastro em todos os ícones")
        self.previa_radial = QLabel()
        self.previa_radial.setAlignment(Qt.AlignCenter)
        a.addWidget(self.previa_radial)

        s = self._grupo(v, "Ações")
        topo = QHBoxLayout()
        dica = QLabel("A seção 1 fica no alto; as outras seguem no sentido do relógio. "
                      "O meio da roda abre esta página.")
        dica.setWordWrap(True)
        dica.setStyleSheet("color:#888")
        topo.addWidget(dica, 1)
        redefinir = QPushButton("Redefinir")
        redefinir.setToolTip("Volta as seis seções para as ações de fábrica")
        redefinir.clicked.connect(self._redefinir_radial)
        topo.addWidget(redefinir, 0, Qt.AlignTop)
        s.addLayout(topo)
        g = QGridLayout()
        g.setHorizontalSpacing(8)
        for col, titulo in enumerate(("Seção", "Ícone", "Cor", "Ação ao clicar")):
            t = QLabel(titulo)
            t.setStyleSheet("color:#888;font-size:11px")
            g.addWidget(t, 0, col, 1, 3 if col == 3 else 1)
        self.linhas_radial = []
        for i in range(6):
            item = self.cfg["radialItens"][i]
            ic = QToolButton()
            ic.setIconSize(QSize(24, 24))
            ic.setFixedSize(40, 34)
            ic.setPopupMode(QToolButton.InstantPopup)
            ic.setMenu(self._grade_icones(i, ic))
            cor = QPushButton()
            cor.setFixedSize(26, 26)
            cor.setToolTip("Cor do ícone")
            cor.clicked.connect(lambda _=False, i=i: self._cor_item(i))
            acao = QLineEdit(item["acao"])
            acao.setPlaceholderText("Win+Shift+S, https://… ou programa")
            acao.editingFinished.connect(lambda i=i, a=acao: self._set_item(i, "acao", a.text().strip()))
            comuns = QToolButton()
            comuns.setText("Ações comuns")
            comuns.setToolTip("Ações do Windows já prontas")
            comuns.setPopupMode(QToolButton.InstantPopup)
            menu = QMenu(comuns)
            for nome, a_, icone in ACOES_PRONTAS:
                menu.addAction(self._icone_lista(icone), nome,
                               lambda i=i, a_=a_, icone=icone, ed=acao: (
                                   ed.setText(a_), self._set_item(i, "acao", a_),
                                   self._set_item(i, "icone", icone)))
            comuns.setMenu(menu)
            prog = QToolButton()
            prog.setText("Programa…")
            prog.setToolTip("Escolher um programa ou atalho (.exe, .lnk)")
            prog.clicked.connect(lambda _=False, i=i, ed=acao: self._programa_item(i, ed))
            num = QLabel(str(i + 1))
            num.setAlignment(Qt.AlignCenter)
            widgets = (num, ic, cor, acao, comuns, prog)
            for col, wd in enumerate(widgets):
                g.addWidget(wd, i + 1, col)
            self.linhas_radial.append((widgets, cor, ic, acao))
        g.setColumnStretch(3, 1)
        s.addLayout(g)
        nota = QLabel("Ação: teclas (Win+Shift+S, PrintScreen, PlayPause), um site (https://…) "
                      "ou o caminho de um programa. Teclas vão para a janela que estava em uso. "
                      "Touchpad: nos ajustes de touchpad do Windows, um gesto de quatro dedos "
                      "pode mandar o atalho desta página.")
        nota.setWordWrap(True)
        nota.setStyleSheet("color:#888")
        s.addWidget(nota)
        v.addStretch(1)
        self._atualizar_radial()
        return w

    def _grade_icones(self, i, botao):
        """Todos os ícones numa grade, em vez de uma lista comprida."""
        menu = QMenu(botao)
        caixa = QWidget()
        g = QGridLayout(caixa)
        g.setSpacing(2)
        g.setContentsMargins(6, 6, 6, 6)
        for n, (k, (nome, _)) in enumerate(ICONES.items()):
            b = QToolButton()
            b.setAutoRaise(True)
            b.setIcon(self._icone_lista(k))
            b.setIconSize(QSize(22, 22))
            b.setFixedSize(34, 34)
            b.setToolTip(nome)
            b.clicked.connect(lambda _=False, k=k: (menu.close(), self._set_item(i, "icone", k)))
            g.addWidget(b, n // 10, n % 10)
        acao = QWidgetAction(menu)
        acao.setDefaultWidget(caixa)
        menu.addAction(acao)
        return menu

    def _redefinir_radial(self):
        self.cfg["radialItens"] = json.loads(json.dumps(PADRAO["radialItens"]))
        for i, (_, _, _, acao) in enumerate(self.linhas_radial):
            acao.setText(self.cfg["radialItens"][i]["acao"])
        salvar(self.cfg)
        self._atualizar_radial()

    def _aba_snippets(self):
        w = QWidget()
        v = QVBoxLayout(w)
        e = self._grupo(v, "Expansão")
        for chave, titulo, desc in (
                ("snippetsLigados", "Expandir snippets enquanto digita",
                 "Digite o gatilho (por exemplo ;email) e o texto entra no lugar."),
                ("snippetsSom", "Tocar um som ao expandir", "")):
            c = QCheckBox()
            c.setChecked(bool(self.cfg[chave]))
            c.toggled.connect(lambda b, k=chave: self._set(k, b))
            self.controles[chave] = c
            self._opcao(e, titulo, desc, c)
        r = self._grupo(v, "Menu rápido de snippets")
        c = QCheckBox()
        c.setChecked(bool(self.cfg["snippetsMenu"]))
        c.toggled.connect(lambda b: self._set("snippetsMenu", b))
        self.controles["snippetsMenu"] = c
        self._opcao(r, "Abrir snippets por um menu",
                    "O atalho abre uma lista com busca; o escolhido é digitado onde está o "
                    "cursor de texto.", c)
        self._opcao(r, "Atalho do menu", "",
                    BotaoAtalho(self.cfg["atalhos"].get("snippets", ""),
                                lambda t: self._set_atalho("snippets", t)))
        s = self._grupo(v, "Snippets")
        self.lista_snippets = QListWidget()
        self.lista_snippets.setMinimumHeight(180)
        self.lista_snippets.itemDoubleClicked.connect(lambda _: self._editar_snippet())
        s.addWidget(self.lista_snippets)
        linha = QHBoxLayout()
        for texto, f in (("+ Adicionar snippet", lambda: self._editar_snippet(novo=True)),
                         ("Editar", self._editar_snippet), ("Excluir", self._apagar_snippet)):
            b = QPushButton(texto)
            b.clicked.connect(f)
            linha.addWidget(b)
        linha.addStretch(1)
        s.addLayout(linha)
        nota = QLabel("Variáveis no texto: {{date}}, {{time}}, {{datetime}} e {{clipboard}}. "
                      "Formato depois de dois-pontos: {{date:yyyy-MM-dd}}. Outro fuso: "
                      "{{date-tz(America/New_York):yyyy-MM-dd}}. Não funciona em janelas abertas "
                      "como administrador.")
        nota.setWordWrap(True)
        nota.setStyleSheet("color:#888")
        s.addWidget(nota)
        v.addStretch(1)
        self._listar_snippets()
        return w

    def _listar_snippets(self):
        self.lista_snippets.clear()
        for s in self.cfg["snippets"]:
            pasta = f"{s['pasta']} / " if s["pasta"] else ""
            self.lista_snippets.addItem(f"{pasta}{s['nome'] or '(sem nome)'}    {s['gatilho']}")

    def _editar_snippet(self, novo=False):
        i = self.lista_snippets.currentRow()
        if not novo and i < 0:
            return
        atual = dict(CAMPOS_SNIPPET) if novo else self.cfg["snippets"][i]
        pastas = sorted({s["pasta"] for s in self.cfg["snippets"] if s["pasta"]})
        outros = [s["gatilho"].lower() for j, s in enumerate(self.cfg["snippets"]) if novo or j != i]
        d = EditorSnippet(self, atual, pastas, outros)
        if d.exec() != QDialog.Accepted:
            return
        if novo:
            self.cfg["snippets"].append(d.valor)
        else:
            self.cfg["snippets"][i] = d.valor
        salvar(self.cfg)
        self._listar_snippets()
        if self.snippets:
            self.snippets.atualizar()

    def _apagar_snippet(self):
        i = self.lista_snippets.currentRow()
        if i < 0:
            return
        s = self.cfg["snippets"][i]
        if QMessageBox.question(self, APP, f"Excluir o snippet {s['nome'] or s['gatilho']}?") \
                != QMessageBox.Yes:
            return
        del self.cfg["snippets"][i]
        salvar(self.cfg)
        self._listar_snippets()
        if self.snippets:
            self.snippets.atualizar()

    def _icone_lista(self, chave):
        """Ícone da lista em cinza médio, que aparece no tema claro e no escuro."""
        pm = QPixmap(32, 32)
        pm.fill(Qt.transparent)
        p = QPainter(pm)
        f = QFont()
        f.setFamilies(FONTE_ICONES)
        f.setPixelSize(24)
        p.setFont(f)
        p.setPen(QColor("#8a90a0"))
        p.drawText(pm.rect(), Qt.AlignCenter, chr(ICONES[chave][1]))
        p.end()
        return QIcon(pm)

    def _set_item(self, i, campo, valor):
        self.cfg["radialItens"][i][campo] = valor
        salvar(self.cfg)
        self._atualizar_radial()

    def _cor_item(self, i):
        c = QColorDialog.getColor(QColor(self.cfg["radialItens"][i]["cor"]), self, "Cor do ícone")
        if c.isValid():
            self._set_item(i, "cor", c.name())

    def _fundo_radial(self):
        c = QColorDialog.getColor(QColor(self.cfg["radialFundo"]), self, "Cor do fundo da roda")
        if c.isValid():
            self._set("radialFundo", c.name())

    def _programa_item(self, i, campo):
        arq, _ = QFileDialog.getOpenFileName(self, "Escolher programa", "",
                                             "Programas (*.exe *.lnk *.bat *.cmd);;Todos (*)")
        if arq:
            arq = str(Path(arq))  # barras do Windows
            campo.setText(arq)
            self._set_item(i, "acao", arq)

    def _atualizar_radial(self):
        if not hasattr(self, "previa_radial"):
            return
        n = secoes_radial(self.cfg)
        for i, (widgets, cor, ic, _) in enumerate(self.linhas_radial):
            for wd in widgets:
                wd.setVisible(i < n)
            ic.setIcon(self._icone_lista(self.cfg["radialItens"][i]["icone"]))
            ic.setToolTip(ICONES.get(self.cfg["radialItens"][i]["icone"], ("",))[0])
            cor.setStyleSheet(f"background:{self.cfg['radialItens'][i]['cor']};"
                              "border:2px solid #444;border-radius:13px;")
            cor.setEnabled(not self.cfg["radialCorRastro"])
        self.botao_fundo_radial.setStyleSheet(f"background:{self.cfg['radialFundo']};"
                                              "border:2px solid #888;border-radius:15px;")
        # prévia do tamanho real, reduzida, com a seção 1 destacada
        R = int(self.cfg["radialTamanho"])
        lado = 2 * (R + MenuRadial.MARGEM)
        img = QImage(lado, lado, QImage.Format_ARGB32_Premultiplied)
        img.fill(Qt.transparent)
        p = QPainter(img)
        pintar_radial(p, self.cfg, self.rastro.cor(), QPointF(lado / 2, lado / 2), 0)
        p.end()
        self.previa_radial.setPixmap(QPixmap.fromImage(img).scaled(
            220, 220, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def ir_para(self, i):
        self.grupo_nav.button(i).setChecked(True)
        self.paginas.setCurrentIndex(i)

    def _aba_sistema(self):
        w = QWidget()
        v = QVBoxLayout(w)
        a = self._grupo(v, "Aparência do aplicativo")
        c = QComboBox()
        for k, nome in TEMAS_APP.items():
            c.addItem(nome, k)
        c.setCurrentIndex(max(0, c.findData(self.cfg["temaApp"])))
        c.currentIndexChanged.connect(lambda _: self._set("temaApp", c.currentData()))
        self.controles["temaApp"] = c
        a.addWidget(c)

        s = self._grupo(v, "Sistema")
        self.controles["iniciarComWindows"] = self._caixa(
            s, "iniciarComWindows", "Iniciar junto com o Windows")
        self.controles["pausarTelaCheia"] = self._caixa(
            s, "pausarTelaCheia", "Pausar em jogos e apresentações em tela cheia")
        self.controles["ocultarCaptura"] = self._caixa(
            s, "ocultarCaptura", "Esconder o rastro de prints e gravações de tela")
        s.addLayout(self._grade(["fps"]))
        nota = QLabel("Menos quadros por segundo gasta menos processador, "
                      "em troca de um rastro menos fluido. Esconder de prints vale para "
                      "ShareX, Ferramenta de Captura, OBS e reuniões; na tela ele continua.")
        nota.setWordWrap(True)
        s.addWidget(nota)

        u = self._grupo(v, "Atualizações")
        self.estado_atualizacao = QLabel(f"Você está na versão {VERSAO}.")
        u.addWidget(self.estado_atualizacao)
        linha = QHBoxLayout()
        self.botao_atualizar = QPushButton("Procurar atualização")
        self.botao_atualizar.clicked.connect(lambda: self.procurar_atualizacao(True))
        linha.addWidget(self.botao_atualizar)
        linha.addStretch(1)
        u.addLayout(linha)
        self.controles["procurarAtualizacao"] = self._caixa(
            u, "procurarAtualizacao", "Procurar sozinho ao abrir")

        v = self._grupo(v, "Perfis")
        linha = QHBoxLayout()
        self.combo = QComboBox()
        self.combo.addItems(self._nomes_perfis())
        self.combo.setMinimumWidth(160)
        linha.addWidget(self.combo)
        usar = QPushButton("Usar")
        usar.clicked.connect(self._usar_perfil)
        guardar = QPushButton("Salvar atual…")
        guardar.clicked.connect(self._salvar_perfil)
        apagar = QPushButton("Excluir")
        apagar.clicked.connect(self._apagar_perfil)
        for b in (usar, guardar, apagar):
            linha.addWidget(b)
        linha.addStretch(1)
        v.addLayout(linha)
        w.layout().addStretch(1)
        return w

    # -- peças ------------------------------------------------------------

    def _item_nav(self, glifo, rotulo):
        b = QToolButton()
        b.setObjectName("item")
        b.setText(rotulo)
        b.setProperty("glifo", glifo)
        b.setCheckable(True)
        b.setAutoRaise(True)
        b.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
        b.setIconSize(QSize(24, 24))
        b.setFixedSize(76, 66)
        self.itens_nav.append(b)
        return b

    def _pagina(self, titulo, sub, conteudo):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(14, 4, 14, 8)
        t = QLabel(titulo)
        f = t.font()
        f.setPixelSize(32)
        f.setWeight(QFont.DemiBold)
        t.setFont(f)
        s = QLabel(sub)
        s.setObjectName("subtitulo")
        s.setWordWrap(True)
        v.addWidget(t)
        v.addWidget(s)
        v.addWidget(conteudo, 1)
        return w

    def paintEvent(self, e):
        """Fundo com manchas de luz nas cores do rastro, no lugar do vidro do WinGlass."""
        nome = self.cfg.get("temaApp", "sistema")
        if nome not in TEMAS_APP or nome == "sistema":
            return super().paintEvent(e)
        claro = nome in ("claro", "vidro-claro")
        p = QPainter(self)
        p.fillRect(self.rect(), QColor("#f4f5f8" if claro else "#16181f"))
        cs = self.rastro.cores()
        w, h = self.width(), self.height()
        for (fx, fy, fr), cor in zip(((0.18, 0.12, 0.6), (0.62, 0.42, 0.5), (1.0, 0.1, 0.45),
                                      (0.35, 1.0, 0.55)),
                                     (cs[0], cs[-1], QColor("#ff9f1a"), cs[len(cs) // 2])):
            g = QRadialGradient(QPointF(fx * w, fy * h), fr * max(w, h))
            g.setColorAt(0, rgba(cor, 0.2 if claro else 0.24))
            g.setColorAt(1, rgba(cor, 0))
            p.fillRect(self.rect(), g)
        p.end()

    def _grupo(self, v, titulo):
        g = QGroupBox(titulo)
        v.addWidget(g)
        return QVBoxLayout(g)

    def _rolagem(self, w):
        r = QScrollArea()
        r.setWidgetResizable(True)
        r.setFrameShape(QFrame.NoFrame)
        r.setWidget(w)
        return r

    def _grade(self, chaves):
        g = QGridLayout()
        for r, chave in enumerate(chaves):
            lo, hi, div, fmt, nome = ESCALAS[chave]
            s = QSlider(Qt.Horizontal)
            s.setRange(lo, hi)
            s.setValue(int(round(self.cfg[chave] * div)))
            s.valueChanged.connect(
                lambda val, k=chave, d=div: self._set(k, val / d if d > 1 else val))
            lab = QLabel(fmt.format(self.cfg[chave]))
            lab.setMinimumWidth(70)
            lab.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
            self.rotulos[chave] = (lab, fmt)
            self.controles[chave] = s
            g.addWidget(QLabel(nome), r, 0)
            g.addWidget(s, r, 1)
            g.addWidget(lab, r, 2)
        return g

    def _caixa(self, v, chave, rotulo):
        c = QCheckBox(rotulo)
        c.setChecked(bool(self.cfg[chave]))
        c.toggled.connect(lambda b, k=chave: self._set(k, b))
        v.addWidget(c)
        return c

    # -- ações ------------------------------------------------------------

    def _set(self, chave, valor):
        self.cfg[chave] = valor
        if chave in self.rotulos:
            lab, fmt = self.rotulos[chave]
            lab.setText(fmt.format(valor))
        if chave == "iniciarComWindows" and not iniciar_com_windows(bool(valor)):
            self.cfg[chave] = False
            c = self.controles.get("iniciarComWindows")
            if c:
                c.blockSignals(True)
                c.setChecked(False)
                c.blockSignals(False)
            QMessageBox.warning(self, APP, "Não consegui gravar a inicialização "
                                           "automática no registro do Windows.")
        # degradê e cor do Windows se excluem
        if chave == "paleta" and valor:
            self.cfg["corSistema"] = False
            self._recarregar_controles()
        if chave == "corSistema" and valor:
            self.cfg["paleta"] = ""
        if chave in ("cor", "corSistema", "paleta", "cursor"):
            self._icones_cursor()
        if chave in ("cor", "corSistema", "paleta", "temaApp"):
            self.aplicar_tema()
        if chave.startswith("radial") or chave in ("cor", "corSistema", "paleta"):
            self._atualizar_radial()
        if chave in ("somClique", "somVolume"):
            tocar_clique(self.cfg)  # ouvir na hora o que escolheu
        if chave.startswith("snippets") and self.snippets:
            self.snippets.atualizar()
        salvar(self.cfg)
        self.aplicar()

    def aplicar_tema(self):
        nome = self.cfg.get("temaApp", "sistema")
        cs = self.rastro.cores()
        a, b = (cs[0], cs[-1]) if len(cs) > 1 else (cs[0], clarear(cs[0], 0.55))
        QApplication.setStyle(self.estilo0 if nome not in TEMAS_APP or nome == "sistema"
                              else "Fusion")
        self.setStyleSheet(estilo_app(nome, a.name(), b.name()))
        self.setWindowOpacity(0.9 if nome.startswith("vidro") else 1.0)
        # ícones da coluna lateral desenhados com a fonte de ícones do Windows, na cor do texto
        cor = (QColor("#1b1f27") if nome in ("claro", "vidro-claro") else QColor("#e8ebf2")
               if nome in TEMAS_APP and nome != "sistema" else self.palette().windowText().color())
        f = QFont()
        f.setFamilies(["Segoe Fluent Icons", "Segoe MDL2 Assets"])
        f.setPixelSize(36)
        for b in self.itens_nav:
            pm = QPixmap(48, 48)
            pm.fill(Qt.transparent)
            p = QPainter(pm)
            p.setFont(f)
            p.setPen(cor)
            p.drawText(pm.rect(), Qt.AlignCenter, b.property("glifo"))
            p.end()
            b.setIcon(QIcon(pm))
        self.update()

    def _degrade_proprio(self):
        a = QColorDialog.getColor(QColor(self.cfg["degradeProprio"][0]), self,
                                  "Primeira cor (ponta da cauda)")
        if not a.isValid():
            return
        b = QColorDialog.getColor(QColor(self.cfg["degradeProprio"][-1]), self,
                                  "Segunda cor (junto do cursor)")
        if not b.isValid():
            return
        self.cfg["degradeProprio"] = [a.name(), b.name()]
        self.botao_proprio.setStyleSheet(degrade_css(self.cfg["degradeProprio"]) + "color:#101218;")
        self._set("paleta", PROPRIO)

    # -- atualização ------------------------------------------------------

    def procurar_atualizacao(self, manual):
        self.manual = manual
        self.botao_atualizar.setEnabled(False)
        self.estado_atualizacao.setText("Procurando…")
        self.atualizador.procurar()

    def _achou(self, res):
        self.botao_atualizar.setEnabled(True)
        self.estado_atualizacao.setText(f"Você está na versão {VERSAO}.")
        if isinstance(res, Exception):
            if self.manual:
                QMessageBox.warning(self, APP, "Não consegui consultar as versões (sem "
                                               "internet?). Tente de novo mais tarde.")
            return
        tag, url, pagina = res
        if versao_tupla(tag) <= versao_tupla(VERSAO):
            if self.manual:
                QMessageBox.information(self, APP, f"Você já está na versão mais nova ({VERSAO}).")
            return
        self.estado_atualizacao.setText(f"Versão {tag.lstrip('v')} disponível.")
        if not pode_se_trocar() or not url:
            if QMessageBox.question(self, APP, f"A versão {tag.lstrip('v')} está disponível. "
                                               "Abrir a página de download?") == QMessageBox.Yes:
                import webbrowser
                webbrowser.open(pagina)
            return
        if QMessageBox.question(
                self, APP, f"A versão {tag.lstrip('v')} está disponível (você tem {VERSAO}).\n"
                           "Baixar e instalar agora? O CurComet fecha e abre de novo "
                           "sozinho.") == QMessageBox.Yes:
            self.pagina = pagina
            self.botao_atualizar.setEnabled(False)
            self.estado_atualizacao.setText("Baixando a versão nova…")
            self.atualizador.baixar(url)

    def _baixou(self, res):
        if isinstance(res, Exception):
            self.botao_atualizar.setEnabled(True)
            self.estado_atualizacao.setText(f"Você está na versão {VERSAO}.")
            # pasta sem permissão de escrita (Arquivos de Programas) ou rede caiu
            if QMessageBox.question(self, APP, "Não consegui baixar a atualização aqui. "
                                               "Abrir a página de download?") == QMessageBox.Yes:
                import webbrowser
                webbrowser.open(self.pagina)
            return
        trocar_e_reiniciar(res)

    def _icones_cursor(self):
        """Prévia de cada estilo na própria lista, já com a cor do rastro."""
        c = self.controles.get("cursor")
        if not c:
            return
        cor = self.rastro.cor().name()
        for i in range(c.count()):
            k = c.itemData(i)
            if k == "sistema":
                img = QImage(seta_do_windows() or "")
            else:
                img = imagem_cursor(k, cor, 64)
            c.setItemIcon(i, QIcon(QPixmap.fromImage(img)))
        rotulo = getattr(self, "previa_papeis", None)
        if rotulo is None:
            return
        k = c.currentData()
        if k not in ESTILOS_CURSOR or k == "sistema":
            rotulo.clear()
            return
        # todos os cursores do estilo lado a lado, para ver o conjunto
        lado, papeis = 22, [q for q in PAPEIS if q not in ("espera", "trabalhando")]
        tira = QImage(lado * len(papeis), lado, QImage.Format_ARGB32_Premultiplied)
        tira.fill(Qt.transparent)
        p = QPainter(tira)
        for i, papel in enumerate(papeis):
            p.drawImage(i * lado, 0, imagem_cursor(k, cor, lado, papel))
        p.end()
        rotulo.setPixmap(QPixmap.fromImage(tira))

    def _set_atalho(self, nome, texto):
        self.cfg["atalhos"][nome] = texto
        salvar(self.cfg)
        falhas = self.atalhos.registrar(self.cfg["atalhos"])
        self.aviso.setText(
            "Combinação recusada pelo Windows (outro programa já usa): "
            + ", ".join(ACOES[f] for f in falhas) if falhas else "")

    def _cor_unica(self, hexa):
        self.cfg["paleta"] = ""  # escolher uma cor sai do degradê
        self._set("cor", hexa)

    def _escolher_cor(self):
        c = QColorDialog.getColor(QColor(self.cfg["cor"]), self, "Cor do rastro")
        if c.isValid():
            self._cor_unica(c.name())

    def _recarregar_controles(self):
        for chave, (lab, fmt) in self.rotulos.items():
            lab.setText(fmt.format(self.cfg[chave]))
        for chave, c in self.controles.items():
            c.blockSignals(True)
            if isinstance(c, QSlider):
                _, _, div, _, _ = ESCALAS[chave]
                c.setValue(int(round(self.cfg[chave] * div)))
            elif isinstance(c, QComboBox):
                c.setCurrentIndex(max(0, c.findData(self.cfg[chave])))
            else:
                c.setChecked(bool(self.cfg[chave]))
            c.blockSignals(False)
        self.chave.blockSignals(True)
        self.chave.setChecked(self.cfg["ligado"])
        self.chave.blockSignals(False)
        self._atualizar_radial()

    def _restaurar(self):
        guardados = self.cfg["perfis"]
        atalhos, gestos = dict(self.cfg["atalhos"]), dict(self.cfg["gestos"])
        itens = self.cfg["radialItens"]  # seções do menu: o usuário escreveu, como os gestos
        snippets = self.cfg["snippets"]
        self.cfg.update(json.loads(json.dumps(PADRAO)))
        self.cfg["radialItens"] = itens
        self.cfg["snippets"] = snippets
        self.cfg["perfis"] = guardados
        self.cfg["atalhos"] = atalhos
        self.cfg["gestos"] = gestos  # como os atalhos: o usuário escreveu, não é aparência
        self.aplicar_tema()
        iniciar_com_windows(False)  # o padrão é desligado: tira do registro também
        salvar(self.cfg)
        self._recarregar_controles()
        self.aplicar()

    # -- perfis -----------------------------------------------------------

    def _nomes_perfis(self):
        return list(PERFIS_FIXOS) + sorted(n for n in self.cfg["perfis"] if n not in PERFIS_FIXOS)

    def _salvar_perfil(self):
        nome, ok = QInputDialog.getText(self, "Salvar perfil", "Nome do perfil:")
        if not ok or not nome.strip():
            return
        nome = nome.strip()
        self.cfg["perfis"][nome] = {k: self.cfg[k] for k in PADRAO
                                    if k not in ("perfis", "atalhos", "gestosLigados", "gestos",
                                                 "temaApp", "procurarAtualizacao", "ocultarCaptura")
                                    and not k.startswith(("radial", "snippets"))}
        salvar(self.cfg)
        self.combo.clear()
        self.combo.addItems(self._nomes_perfis())
        self.combo.setCurrentText(nome)

    def _usar_perfil(self):
        nome = self.combo.currentText()
        dados = self.cfg["perfis"].get(nome) or PERFIS_FIXOS.get(nome)
        if not dados:
            return
        self.cfg.update(dados)
        salvar(self.cfg)
        self._recarregar_controles()
        self.aplicar()

    def _apagar_perfil(self):
        nome = self.combo.currentText()
        if nome in PERFIS_FIXOS and nome not in self.cfg["perfis"]:
            QMessageBox.information(self, APP, f"{nome} é um perfil fixo e não pode ser excluído.")
            return
        if self.cfg["perfis"].pop(nome, None) is not None:
            salvar(self.cfg)
            self.combo.clear()
            self.combo.addItems(self._nomes_perfis())


# --------------------------------------------------------------------------

def icone(cor="#b4ff39"):
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    c = QColor(cor)
    for w, a in ((22, 0.25), (12, 0.55), (5, 1.0)):
        cc = QColor(c)
        cc.setAlphaF(a)
        p.setPen(QPen(cc, w, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPoint(12, 50), QPoint(50, 14))
    p.end()
    return QIcon(pm)


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP)
    app.setQuitOnLastWindowClosed(False)

    if sys.platform == "win32":
        try:
            import ctypes
            # sem isto o Windows agrupa a janela sob o ícone do Python
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                f"curcomet.{APP}.{VERSAO}")
        except Exception:
            pass

    cfg = carregar()
    ic = icone(cfg["cor"])
    app.setWindowIcon(ic)

    rastro = Rastro(cfg)
    restaurar_cursor()  # se uma execução anterior caiu com o cursor trocado, desfaz
    app.aboutToQuit.connect(restaurar_cursor)
    cursor_atual = [("sistema", None)]
    seta_nossa = [None]  # assinatura da seta logo depois de aplicada

    def aplicar():
        while len(rastro.pontos) > max(2, int(cfg["comprimento"])):
            rastro.pontos.popleft()
        rastro.timer.setInterval(rastro._intervalo())
        ocultar_de_capturas(rastro, cfg["ocultarCaptura"])
        # só regrava o cursor quando estilo ou cor mudam, não a cada movimento de controle
        desejado = (cfg["cursor"], rastro.cor().name())
        if desejado != cursor_atual[0]:
            cursor_atual[0] = desejado
            aplicar_cursor(*desejado)
            seta_nossa[0] = assinatura_seta()

    aplicar()

    def vigiar_cursor():
        # outro programa ou o próprio Windows pode recarregar o esquema e apagar o nosso
        if cursor_atual[0][0] != "sistema" and assinatura_seta() not in (None, seta_nossa[0]):
            aplicar_cursor(*cursor_atual[0])
            seta_nossa[0] = assinatura_seta()

    vigia_cursor = QTimer()
    vigia_cursor.timeout.connect(vigiar_cursor)
    vigia_cursor.start(500)

    def alternar():
        cfg["ligado"] = not cfg["ligado"]
        salvar(cfg)
        janela.chave.setChecked(cfg["ligado"])
        a_lig.setChecked(cfg["ligado"])

    radial = MenuRadial(cfg, rastro, lambda: (janela.ir_para(3), janela.show(), janela.raise_(),
                                              janela.activateWindow()))
    menu_snippets = MenuSnippets(cfg)
    atalhos = Atalhos({"ligar": alternar, "radial": radial.alternar,
                       "snippets": menu_snippets.alternar})
    app.installNativeEventFilter(atalhos)
    snippets = Snippets(cfg)
    snippets.atualizar()
    app.aboutToQuit.connect(snippets.parar)

    janela = Ajustes(cfg, rastro, atalhos, aplicar)
    janela.radial, janela.snippets = radial, snippets
    janela.setWindowIcon(ic)
    janela.aplicar_tema()
    janela.show()
    if cfg["procurarAtualizacao"]:
        QTimer.singleShot(4000, lambda: janela.procurar_atualizacao(False))

    falhas = atalhos.registrar(cfg["atalhos"])
    if falhas and atalhos.disponivel:
        janela.aviso.setText("Combinação recusada pelo Windows (outro programa já "
                             "usa): " + ", ".join(ACOES[f] for f in falhas))

    bandeja = QSystemTrayIcon(ic, app)
    bandeja.setToolTip(APP)
    menu = QMenu()
    a_ajustes = QAction("Ajustes…", app)
    a_ajustes.triggered.connect(
        lambda: (janela.show(), janela.raise_(), janela.activateWindow()))
    a_lig = QAction("Rastro ligado", app, checkable=True, checked=cfg["ligado"])
    a_lig.toggled.connect(lambda b: (cfg.__setitem__("ligado", b),
                                     janela.chave.setChecked(b), salvar(cfg)))
    a_sobre = QAction("Sobre…", app)
    a_sobre.triggered.connect(lambda: Sobre(janela).exec())
    a_sair = QAction("Sair", app)
    a_sair.triggered.connect(app.quit)
    for a in (a_ajustes, a_lig, a_sobre, a_sair):
        menu.addAction(a)
    bandeja.setContextMenu(menu)
    bandeja.activated.connect(
        lambda r: janela.show() if r == QSystemTrayIcon.Trigger else None)
    bandeja.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
