"""
NOVA Studio - animated intro (logo or name) rendered frame by frame with Qt, piped into ffmpeg.

render_intro() draws every frame: a background (the video's own first frame blurred, a NOVA
night sky, or black), the logo / name with the chosen entrance animation, a short settle,
and a quick exit, plus an optional whoosh. The clip is then put in front of the export.
"""
from __future__ import annotations

import math
import random
import subprocess

from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QImage, QPainter, QColor, QLinearGradient, QRadialGradient, QBrush, QTransform

ANIMS = [
    ("zoom_punch", "💥 زووم قوي"),
    ("pop", "🎈 بوب"),
    ("fade", "🌫️ ظهور ناعم"),
    ("slide_up", "⬆️ طلوع من تحت"),
    ("slide_side", "➡️ دخول من الجنب"),
    ("bounce", "🏀 نطّة"),
    ("spin", "🌀 لف"),
    ("glitch", "👾 قلتش"),
    ("shake", "📳 هزة"),
    ("flash", "⚡ فلاش"),
    ("sweep", "✨ لمعة"),
    ("reveal", "🪄 كشف تدريجي"),
    ("blur_in", "🔍 من بلور لوضوح"),
    ("split", "✂️ انقسام"),
    ("neon", "💡 نيون يرمش"),
    ("cinematic", "🎬 سينمائي هادي"),
]
ANIM_KEYS = [k for k, _ in ANIMS]
_NOWIN = 0x08000000 if __import__("os").name == "nt" else 0


# ---------------------------------------------------------------- easing
def _c(x):
    return max(0.0, min(1.0, x))


def ease_out_cubic(x):
    x = _c(x)
    return 1 - (1 - x) ** 3


def ease_out_expo(x):
    x = _c(x)
    return 1.0 if x >= 1 else 1 - 2 ** (-10 * x)


def ease_out_back(x, k=1.9):
    x = _c(x)
    return 1 + (k + 1) * (x - 1) ** 3 + k * (x - 1) ** 2


def ease_out_bounce(x):
    x = _c(x)
    n, d = 7.5625, 2.75
    if x < 1 / d:
        return n * x * x
    if x < 2 / d:
        x -= 1.5 / d
        return n * x * x + 0.75
    if x < 2.5 / d:
        x -= 2.25 / d
        return n * x * x + 0.9375
    x -= 2.625 / d
    return n * x * x + 0.984375


# ---------------------------------------------------------------- helpers
def _tinted(img: QImage, color: QColor) -> QImage:
    out = QImage(img.size(), QImage.Format_ARGB32_Premultiplied)
    out.fill(0)
    p = QPainter(out)
    p.drawImage(0, 0, img)
    p.setCompositionMode(QPainter.CompositionMode_SourceIn)
    p.fillRect(out.rect(), color)
    p.end()
    return out


def _blurred(img: QImage, amount: float) -> QImage:
    """Cheap blur: shrink, then scale back up smoothly."""
    if amount < 0.02:
        return img
    f = max(0.03, 1.0 - amount * 0.96)
    w, h = max(1, int(img.width() * f)), max(1, int(img.height() * f))
    small = img.scaled(w, h, Qt.IgnoreAspectRatio, Qt.SmoothTransformation)
    return small.scaled(img.width(), img.height(), Qt.IgnoreAspectRatio, Qt.SmoothTransformation)


def make_background(kind: str, W: int, H: int, frame: QImage | None) -> QImage:
    bg = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
    bg.fill(QColor("#000000"))
    p = QPainter(bg)
    p.setRenderHint(QPainter.Antialiasing)
    if kind == "blur" and frame is not None and not frame.isNull():
        f = frame.scaled(W, H, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
        f = f.copy((f.width() - W) // 2, (f.height() - H) // 2, W, H)
        p.drawImage(0, 0, _blurred(_blurred(f, 0.93), 0.6))
        p.fillRect(bg.rect(), QColor(3, 8, 18, 150))
    elif kind in ("night", "blur"):
        g = QLinearGradient(0, 0, 0, H)
        g.setColorAt(0, QColor("#0B1E3A"))
        g.setColorAt(1, QColor("#03070F"))
        p.fillRect(bg.rect(), QBrush(g))
        rnd = random.Random(11)
        p.setPen(Qt.NoPen)
        for _ in range(int(W * H / 9000)):
            p.setBrush(QColor(200, 235, 255, rnd.randint(30, 140)))
            r = rnd.choice((0.8, 1.2, 1.8, 2.4)) * W / 1080
            p.drawEllipse(QPointF(rnd.random() * W, rnd.random() * H), r, r)
        rg = QRadialGradient(W * 0.5, H * 0.5, max(W, H) * 0.55)
        rg.setColorAt(0, QColor(56, 189, 248, 70))
        rg.setColorAt(1, QColor(56, 189, 248, 0))
        p.fillRect(bg.rect(), QBrush(rg))
    vg = QRadialGradient(W / 2, H / 2, max(W, H) * 0.75)
    vg.setColorAt(0.55, QColor(0, 0, 0, 0))
    vg.setColorAt(1.0, QColor(0, 0, 0, 170))
    p.fillRect(bg.rect(), QBrush(vg))
    p.end()
    return bg


def fit_element(img: QImage, W: int, H: int, max_w=0.72, max_h=0.40) -> QImage:
    if img.isNull():
        return img
    k = min(W * max_w / img.width(), H * max_h / img.height())
    return img.scaled(max(1, int(img.width() * k)), max(1, int(img.height() * k)),
                      Qt.KeepAspectRatio, Qt.SmoothTransformation)


# ---------------------------------------------------------------- one frame
class IntroPainter:
    def __init__(self, anim: str, W: int, H: int, dur: float, bg: QImage, el: QImage, glow: str):
        self.anim = anim if anim in ANIM_KEYS else "zoom_punch"
        self.W, self.H, self.D = W, H, max(1.0, dur)
        self.bg, self.el = bg, el.convertToFormat(QImage.Format_ARGB32_Premultiplied)
        self.glow_col = QColor(glow or "#38BDF8")
        pad = int(max(self.el.width(), self.el.height()) * 0.18)
        big = QImage(self.el.width() + 2 * pad, self.el.height() + 2 * pad, QImage.Format_ARGB32_Premultiplied)
        big.fill(0)
        gp = QPainter(big)
        gp.drawImage(pad, pad, self.el)
        gp.end()
        self.glow = _tinted(_blurred(_blurred(big, 0.93), 0.85), self.glow_col)
        self.red = _tinted(self.el, QColor(255, 40, 80, 200))
        self.cyan = _tinted(self.el, QColor(40, 220, 255, 200))
        self.rnd = random.Random(5)
        self.ain = 0.9 if self.anim not in ("cinematic", "reveal") else 1.4
        self.aout = 0.32

    def frame(self, t: float) -> QImage:
        W, H, D = self.W, self.H, self.D
        img = QImage(W, H, QImage.Format_ARGB32_Premultiplied)
        p = QPainter(img)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        # background with a slow push-in
        z = 1.0 + 0.06 * (t / D)
        p.save()
        p.translate(W / 2, H / 2)
        p.scale(z, z)
        p.translate(-W / 2, -H / 2)
        p.drawImage(0, 0, self.bg)
        p.restore()

        a = self.anim
        x = t / self.ain                      # 0..1 entrance
        sc, rot, dx, dy, op = 1.0, 0.0, 0.0, 0.0, 1.0
        blur, clip_frac, glitch, glow_k, split = 0.0, 1.0, 0.0, 0.35, 0.0
        if a == "zoom_punch":
            e = ease_out_expo(x)
            sc = 2.6 - 1.6 * e
            op = _c(x * 3)
            if 0.18 < x < 0.6:
                k = (0.6 - x) * 26 * W / 1080
                dx, dy = self.rnd.uniform(-k, k), self.rnd.uniform(-k, k)
        elif a == "pop":
            sc = max(0.0, ease_out_back(x, 2.4))
        elif a == "fade":
            op = ease_out_cubic(x)
            sc = 0.94 + 0.06 * ease_out_cubic(x)
        elif a == "slide_up":
            e = ease_out_cubic(x)
            dy = (1 - e) * H * 0.35
            op = _c(x * 2)
        elif a == "slide_side":
            e = ease_out_expo(x)
            dx = -(1 - e) * W * 0.9
            op = _c(x * 2.5)
        elif a == "bounce":
            dy = -(1 - ease_out_bounce(x)) * H * 0.55
        elif a == "spin":
            e = ease_out_cubic(x)
            rot = -300 * (1 - e)
            sc = 0.15 + 0.85 * e
            op = _c(x * 2)
        elif a == "glitch":
            glitch = 1.0 - _c(x)
            op = 1.0 if (x > 0.1 or int(t * 40) % 2) else 0.0
        elif a == "shake":
            op = _c(x * 4)
            k = max(0.0, 1 - x) * 30 * W / 1080
            dx, dy = math.sin(t * 70) * k, math.cos(t * 55) * k * 0.6
            rot = math.sin(t * 60) * 3 * max(0.0, 1 - x)
        elif a == "flash":
            pass
        elif a == "sweep":
            op = _c(x * 3)
            sc = 0.96 + 0.04 * ease_out_cubic(x)
        elif a == "reveal":
            clip_frac = ease_out_cubic(x)
        elif a == "blur_in":
            e = ease_out_cubic(x)
            blur = 1 - e
            op = _c(x * 2)
            sc = 1.08 - 0.08 * e
        elif a == "split":
            split = 1 - ease_out_expo(x)
        elif a == "neon":
            pattern = [0, 1, 0.15, 1, 0.4, 1, 1, 0.6, 1]
            i = int(_c(x) * (len(pattern) - 1))
            op = pattern[i] if x < 1 else 1.0
            glow_k = 0.9
        elif a == "cinematic":
            e = ease_out_cubic(x)
            op = e
            sc = 0.9 + 0.1 * (t / D)
            blur = (1 - e) * 0.6
        # gentle breathing while it holds
        if x >= 1 and a not in ("cinematic",):
            sc *= 1.0 + 0.015 * math.sin((t - self.ain) * 2.2)
        # exit: a quick push + fade
        te = (t - (D - self.aout)) / self.aout
        if te > 0:
            op *= 1 - ease_out_cubic(te)
            sc *= 1 + 0.12 * ease_out_cubic(te)

        el = self.el if blur < 0.02 else _blurred(self.el, blur)
        ew, eh = el.width(), el.height()
        cx, cy = W / 2 + dx, H / 2 + dy
        p.save()
        p.translate(cx, cy)
        p.rotate(rot)
        p.scale(sc, sc)
        p.setOpacity(_c(op) * (0.35 + 0.65 * glow_k))
        p.setCompositionMode(QPainter.CompositionMode_Plus)
        gw, gh = self.glow.width(), self.glow.height()
        p.drawImage(QRectF(-gw / 2, -gh / 2, gw, gh), self.glow)
        p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        p.setOpacity(_c(op))
        if glitch > 0.02:
            k = glitch * 26 * W / 1080
            p.setCompositionMode(QPainter.CompositionMode_Plus)
            p.drawImage(QPointF(-ew / 2 - k, -eh / 2), self.red)
            p.drawImage(QPointF(-ew / 2 + k, -eh / 2), self.cyan)
            p.setCompositionMode(QPainter.CompositionMode_SourceOver)
            strips = 9
            for i in range(strips):
                y0 = int(eh * i / strips)
                h0 = int(eh / strips) + 1
                off = self.rnd.uniform(-1, 1) * k * 2.2 if self.rnd.random() < glitch else 0
                p.drawImage(QPointF(-ew / 2 + off, -eh / 2 + y0), el, QRectF(0, y0, ew, h0))
        elif split > 0.01:
            off = split * W * 0.7
            p.drawImage(QPointF(-ew / 2 - off, -eh / 2), el, QRectF(0, 0, ew, eh / 2))
            p.drawImage(QPointF(-ew / 2 + off, 0), el, QRectF(0, eh / 2, ew, eh - eh / 2))
        elif clip_frac < 0.999:
            w0 = ew * clip_frac          # Arabic reads right to left: reveal from the right
            p.drawImage(QPointF(ew / 2 - w0, -eh / 2), el, QRectF(ew - w0, 0, w0, eh))
        else:
            p.drawImage(QPointF(-ew / 2, -eh / 2), el)
        if a == "sweep" or (a in ("zoom_punch", "pop") and 1.0 < x < 1.9):
            # a light band running across the logo / name
            sx = (t - self.ain * (0.4 if a == "sweep" else 1.0)) / 0.8
            if 0 < sx < 1:
                band = QImage(ew, eh, QImage.Format_ARGB32_Premultiplied)
                band.fill(0)
                bp = QPainter(band)
                bp.drawImage(0, 0, el)
                bp.setCompositionMode(QPainter.CompositionMode_SourceIn)
                g = QLinearGradient(ew * (sx * 1.6 - 0.4), 0, ew * (sx * 1.6 - 0.1), eh)
                g.setColorAt(0, QColor(255, 255, 255, 0))
                g.setColorAt(0.5, QColor(255, 255, 255, 210))
                g.setColorAt(1, QColor(255, 255, 255, 0))
                bp.fillRect(band.rect(), QBrush(g))
                bp.end()
                p.setCompositionMode(QPainter.CompositionMode_Plus)
                p.drawImage(QPointF(-ew / 2, -eh / 2), band)
                p.setCompositionMode(QPainter.CompositionMode_SourceOver)
        p.restore()
        # flashes
        fl = 0.0
        if a == "flash":
            fl = max(0.0, 1 - t / 0.35)
        elif a == "zoom_punch":
            fl = max(0.0, 0.55 - abs(x - 0.25) * 3)
        if fl > 0:
            p.setOpacity(_c(fl))
            p.fillRect(img.rect(), QColor(255, 255, 255))
            p.setOpacity(1.0)
        p.end()
        return img


def render_intro(ffmpeg: str, dst: str, W: int, H: int, fps: int, dur: float, anim: str,
                 bg: QImage, el: QImage, glow: str, sfx: bool, progress=None, cancel=None) -> bool:
    """Draw all frames and encode them (+ a whoosh or silence) into dst."""
    ip = IntroPainter(anim, W, H, dur, bg, el, glow)
    n = max(1, int(round(dur * fps)))
    if sfx:
        aud = ["-f", "lavfi", "-i",
               f"anoisesrc=color=pink:amplitude=0.55:duration={dur:.3f}:sample_rate=48000"]
        af = ("[1:a]highpass=f=300,lowpass=f=5000,"
              "volume='0.9*exp(-4.5*t)*min(1,t*40)':eval=frame,"
              "aformat=sample_rates=48000:channel_layouts=stereo[a]")
    else:
        aud = ["-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={dur:.3f}"]
        af = "[1:a]anull[a]"
    cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           *aud, "-filter_complex", f"[0:v]format=yuv420p[v];{af}", "-map", "[v]", "-map", "[a]",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-c:a", "aac", "-b:a", "192k",
           "-t", f"{dur:.3f}", "-movflags", "+faststart", dst]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=_NOWIN)
    try:
        for i in range(n):
            if cancel and cancel():
                proc.kill()
                return False
            fr = ip.frame(i / fps).convertToFormat(QImage.Format_ARGB32)
            proc.stdin.write(bytes(fr.constBits())[: W * H * 4] if fr.bytesPerLine() == W * 4
                             else _packed(fr, W, H))
            if progress and i % 5 == 0:
                progress(i / n)
        proc.stdin.close()
    except (BrokenPipeError, OSError):
        pass
    return proc.wait() == 0


def _packed(img: QImage, W: int, H: int) -> bytes:
    bpl = img.bytesPerLine()
    raw = bytes(img.constBits())
    return b"".join(raw[y * bpl: y * bpl + W * 4] for y in range(H))
