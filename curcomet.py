"""CurComet — rastro luminoso que acompanha o cursor do mouse.

Uso:  pip install PySide6   e depois   pythonw curcomet.py
Fechar a janela de ajustes deixa o rastro rodando; o ícone fica na bandeja.
"""

import json
import math
import random
import sys
import time
from collections import deque
from pathlib import Path

from PySide6.QtCore import (QAbstractNativeEventFilter, QPoint, QPointF, QRect,
                            Qt, QTimer)
from PySide6.QtGui import (QAction, QColor, QCursor, QGuiApplication, QIcon,
                           QKeySequence, QLinearGradient, QPainter, QPainterPath,
                           QPen, QPixmap, QPolygonF)
from PySide6.QtWidgets import (QApplication, QCheckBox, QColorDialog, QComboBox,
                               QDialog, QGridLayout, QHBoxLayout, QInputDialog,
                               QLabel, QMenu, QMessageBox, QPushButton, QSlider,
                               QSystemTrayIcon, QTabWidget, QTextBrowser,
                               QVBoxLayout, QWidget)

APP = "CurComet"
VERSAO = "2.0.1"
CONFIG = Path.home() / ".curcomet.json"

PALETA = ["#b4ff39", "#3ad6ff", "#ff4fd8", "#ffb020", "#8b5cff", "#ff3b47", "#ffffff"]

PADRAO = {
    "cor": "#b4ff39",
    "corSistema": False,    # usa a cor de destaque do Windows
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
    "faiscas": True,
    "pausarTelaCheia": True,
    "fps": 60,
    "ligado": True,
    "iniciarComWindows": False,
    "atalhos": {"ligar": "Ctrl+Alt+C"},
    "perfis": {},
}

ACOES = {"ligar": "Ligar/desligar o rastro"}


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
        if k in ("atalhos", "perfis") and isinstance(v, dict):
            s[k].update(v)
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
        return janela_em_foco_cobre_monitor()
    except Exception:
        return False


def janela_em_foco_cobre_monitor():
    """Jogo sem borda, vídeo em F11: a janela em foco ocupa o monitor inteiro."""
    import ctypes
    import ctypes.wintypes as wt
    u = ctypes.windll.user32
    h = u.GetForegroundWindow()
    if not h:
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


# --------------------------------------------------------------------------
# camada do rastro
# --------------------------------------------------------------------------

class Rastro(QWidget):
    """Camada transparente, sempre no topo e atravessável pelo clique."""

    def __init__(self, cfg):
        super().__init__(None)
        self.cfg = cfg
        self.pontos = deque(maxlen=400)
        self.faiscas = []
        self.cabeca = QPointF(*self._cursor())
        self.ultimo = None
        self.pintado = None       # região repintada no quadro anterior
        self.velocidade = 0.0     # px/s, suavizada
        self.t = time.monotonic()
        self.checagem = 0.0
        self.pausado = False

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

    def cor(self):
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
        xs = [q.x() for q, _ in self.pontos] + [s.x for s in self.faiscas]
        if not xs:
            return None
        ys = [q.y() for q, _ in self.pontos] + [s.y for s in self.faiscas]
        o = self.geometry().topLeft()
        folga = self._folga()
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
        if self.pontos or self.faiscas:
            self.pontos.clear()
            self.faiscas.clear()
            self._repintar()

    def tique(self):
        agora = time.monotonic()
        dt = min(0.1, max(0.001, agora - self.t))
        self.t = agora

        if self.cfg["pausarTelaCheia"] and agora - self.checagem > 1.0:
            self.checagem = agora
            self.pausado = tela_cheia_ativa()

        if not self.cfg["ligado"] or self.pausado:
            self._limpar()
            self.timer.setInterval(200)
            return

        alvo = QPointF(*self._cursor())
        parado = (alvo - self.cabeca).manhattanLength() < 0.5
        # cauda já encolhida e cursor parado: nada muda, não repinta
        if parado and not self.faiscas and len(self.pontos) <= 2:
            self.velocidade = 0.0
            self.timer.setInterval(50)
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

        if self.ultimo is not None and self.cfg["faiscas"]:
            dd = math.hypot(self.cabeca.x() - self.ultimo.x(), self.cabeca.y() - self.ultimo.y())
            if dd > 14 and len(self.faiscas) < 120:
                for _ in range(min(3, int(dd / 14))):
                    ang = random.uniform(0, math.tau)
                    vel = random.uniform(30, 150)
                    self.faiscas.append(Faisca(
                        self.cabeca.x(), self.cabeca.y(),
                        math.cos(ang) * vel, math.sin(ang) * vel - 40,
                        random.uniform(0.25, 0.6)))
        self.ultimo = QPointF(self.cabeca)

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

    def _fator_velocidade(self):
        if not self.cfg["velocidade"]:
            return 1.0
        k = min(1.0, self.velocidade / 1500.0)
        return 1.0 + (float(self.cfg["velForca"]) / 100.0) * k

    def paintEvent(self, _):
        if not self.pontos and not self.faiscas:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing, True)
        orig = QPointF(self.geometry().topLeft())
        cor = self.cor()

        pts = [q - orig for q, _ in self.pontos]
        if len(pts) >= 2:
            self._cauda(p, pts, cor)
        if self.cfg["ponta"] > 0 and pts:
            self._bola(p, pts[-1], cor)

        p.setCompositionMode(QPainter.CompositionMode_Plus)
        p.setPen(Qt.NoPen)
        for s in self.faiscas:
            k = s.vida / s.total
            c = clarear(cor, 0.5)
            c.setAlphaF(k * 0.9)
            p.setBrush(c)
            r = 1.0 + 1.8 * k
            p.drawEllipse(QPointF(s.x - orig.x(), s.y - orig.y()), r, r)
        p.end()

    def _cauda(self, p, pts, cor):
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

        def pintar(escala, alfa, c0):
            meias = []
            for i in range(n):
                t = i / (n - 1)
                meias.append(max(0.4, largura * (1.0 - afunil * (1.0 - t)) * escala / 2.0))
            cam = fita(suave, meias)
            if reto:
                g = QLinearGradient(suave[0], suave[-1])
                a = QColor(c0)
                a.setAlphaF(0.0)
                b = QColor(c0)
                b.setAlphaF(alfa)
                g.setColorAt(0.0, a)
                g.setColorAt(1.0, b)
                p.fillPath(cam, g)
            else:
                c = QColor(c0)
                c.setAlphaF(alfa * 0.8)
                p.fillPath(cam, c)

        p.setCompositionMode(QPainter.CompositionMode_Plus)  # luz soma entre camadas
        if halo > 0.5:
            pintar(1.0 + halo * 2.2 / max(1.0, largura), 0.10, cor)
            pintar(1.0 + halo * 1.5 / max(1.0, largura), 0.16, cor)
        pintar(1.0, 0.75, cor)
        pintar(0.42, 0.85, clarear(cor, 0.75))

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
# atalhos globais (Windows)
# --------------------------------------------------------------------------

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
            if u.RegisterHotKey(None, i, mods, vk):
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
}


class Ajustes(QWidget):
    def __init__(self, cfg, rastro, atalhos, aplicar):
        super().__init__()
        self.cfg, self.rastro, self.atalhos, self.aplicar = cfg, rastro, atalhos, aplicar
        self.setWindowTitle(APP)
        self.setMinimumWidth(420)
        self.rotulos = {}
        self.controles = {}

        v = QVBoxLayout(self)
        abas = QTabWidget()
        abas.addTab(self._aba_rastro(), "Rastro")
        abas.addTab(self._aba_atalhos(), "Atalhos")
        abas.addTab(self._aba_sistema(), "Sistema")
        v.addWidget(abas)

        rodape = QHBoxLayout()
        sobre = QPushButton("Sobre")
        sobre.clicked.connect(lambda: Sobre(self).exec())
        rodape.addWidget(sobre)
        rodape.addStretch(1)
        reset = QPushButton("Restaurar padrão")
        reset.clicked.connect(self._restaurar)
        rodape.addWidget(reset)
        v.addLayout(rodape)

    # -- abas -------------------------------------------------------------

    def _aba_rastro(self):
        w = QWidget()
        v = QVBoxLayout(w)

        self.chave = QCheckBox("Rastro ligado")
        self.chave.setChecked(self.cfg["ligado"])
        self.chave.toggled.connect(lambda b: self._set("ligado", b))
        v.addWidget(self.chave)

        v.addWidget(QLabel("Cor"))
        linha = QHBoxLayout()
        for hexa in PALETA:
            b = QPushButton()
            b.setFixedSize(30, 30)
            b.setStyleSheet(f"background:{hexa};border:2px solid #444;border-radius:15px;")
            b.clicked.connect(lambda _=False, h=hexa: self._set("cor", h))
            linha.addWidget(b)
        outra = QPushButton("Outra…")
        outra.clicked.connect(self._escolher_cor)
        linha.addWidget(outra)
        linha.addStretch(1)
        v.addLayout(linha)

        v.addLayout(self._grade(["largura", "comprimento", "brilho", "halo",
                                 "permanencia", "afunilar", "seguir", "suavizar",
                                 "ponta"]))

        self.controles["bolaParado"] = self._caixa(v, "bolaParado",
                                                   "Manter a bola com o cursor parado")
        self.controles["faiscas"] = self._caixa(v, "faiscas", "Faíscas")
        self.controles["velocidade"] = self._caixa(v, "velocidade",
                                                   "Rastro reage à velocidade")
        v.addLayout(self._grade(["velForca"]))
        v.addStretch(1)
        return w

    def _aba_atalhos(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.addWidget(QLabel("Funcionam com qualquer janela em foco. Clique e aperte a "
                           "combinação; Esc cancela, Backspace apaga."))
        g = QGridLayout()
        for r, (nome, rotulo) in enumerate(ACOES.items()):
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

    def _aba_sistema(self):
        w = QWidget()
        v = QVBoxLayout(w)
        self.controles["iniciarComWindows"] = self._caixa(
            v, "iniciarComWindows", "Iniciar junto com o Windows")
        self.controles["pausarTelaCheia"] = self._caixa(
            v, "pausarTelaCheia", "Pausar em jogos e apresentações em tela cheia")
        self.controles["corSistema"] = self._caixa(
            v, "corSistema", "Usar a cor de destaque do Windows")
        v.addLayout(self._grade(["fps"]))
        v.addWidget(QLabel("Menos quadros por segundo gasta menos processador, "
                           "em troca de um rastro menos fluido."))

        v.addWidget(QLabel("<b>Perfis</b>"))
        linha = QHBoxLayout()
        self.combo = QComboBox()
        self.combo.addItems(sorted(self.cfg["perfis"]))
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
        v.addStretch(1)
        return w

    # -- peças ------------------------------------------------------------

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
        salvar(self.cfg)
        self.aplicar()

    def _set_atalho(self, nome, texto):
        self.cfg["atalhos"][nome] = texto
        salvar(self.cfg)
        falhas = self.atalhos.registrar(self.cfg["atalhos"])
        self.aviso.setText(
            "Combinação recusada pelo Windows (outro programa já usa): "
            + ", ".join(ACOES[f] for f in falhas) if falhas else "")

    def _escolher_cor(self):
        c = QColorDialog.getColor(QColor(self.cfg["cor"]), self, "Cor do rastro")
        if c.isValid():
            self._set("cor", c.name())

    def _recarregar_controles(self):
        for chave, (lab, fmt) in self.rotulos.items():
            lab.setText(fmt.format(self.cfg[chave]))
        for chave, c in self.controles.items():
            c.blockSignals(True)
            if isinstance(c, QSlider):
                _, _, div, _, _ = ESCALAS[chave]
                c.setValue(int(round(self.cfg[chave] * div)))
            else:
                c.setChecked(bool(self.cfg[chave]))
            c.blockSignals(False)
        self.chave.blockSignals(True)
        self.chave.setChecked(self.cfg["ligado"])
        self.chave.blockSignals(False)

    def _restaurar(self):
        guardados = self.cfg["perfis"]
        atalhos = dict(self.cfg["atalhos"])
        self.cfg.update(json.loads(json.dumps(PADRAO)))
        self.cfg["perfis"] = guardados
        self.cfg["atalhos"] = atalhos
        iniciar_com_windows(False)  # o padrão é desligado: tira do registro também
        salvar(self.cfg)
        self._recarregar_controles()
        self.aplicar()

    # -- perfis -----------------------------------------------------------

    def _salvar_perfil(self):
        nome, ok = QInputDialog.getText(self, "Salvar perfil", "Nome do perfil:")
        if not ok or not nome.strip():
            return
        nome = nome.strip()
        self.cfg["perfis"][nome] = {k: self.cfg[k] for k in PADRAO
                                    if k not in ("perfis", "atalhos")}
        salvar(self.cfg)
        self.combo.clear()
        self.combo.addItems(sorted(self.cfg["perfis"]))
        self.combo.setCurrentText(nome)

    def _usar_perfil(self):
        nome = self.combo.currentText()
        dados = self.cfg["perfis"].get(nome)
        if not dados:
            return
        self.cfg.update(dados)
        salvar(self.cfg)
        self._recarregar_controles()
        self.aplicar()

    def _apagar_perfil(self):
        nome = self.combo.currentText()
        if self.cfg["perfis"].pop(nome, None) is not None:
            salvar(self.cfg)
            self.combo.clear()
            self.combo.addItems(sorted(self.cfg["perfis"]))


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

    def aplicar():
        while len(rastro.pontos) > max(2, int(cfg["comprimento"])):
            rastro.pontos.popleft()
        rastro.timer.setInterval(rastro._intervalo())

    def alternar():
        cfg["ligado"] = not cfg["ligado"]
        salvar(cfg)
        janela.chave.setChecked(cfg["ligado"])
        a_lig.setChecked(cfg["ligado"])

    atalhos = Atalhos({"ligar": alternar})
    app.installNativeEventFilter(atalhos)

    janela = Ajustes(cfg, rastro, atalhos, aplicar)
    janela.setWindowIcon(ic)
    janela.show()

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
