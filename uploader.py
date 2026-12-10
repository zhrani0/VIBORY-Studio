"""
NOVA Studio - one-click upload window (TikTok / Instagram / YouTube) in a built-in browser.

You sign in once (the session is kept in the app's data folder, nothing else is stored).
Then the window opens the platform's upload page, picks YOUR video by itself the moment the
site asks for a file, and types the caption. You check it and press Post yourself.
"""
from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Qt, QTimer, QUrl, QPointF, QEvent
from PySide6.QtGui import QMouseEvent, QGuiApplication
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame,
                               QApplication)

try:
    from PySide6.QtWebEngineCore import QWebEnginePage, QWebEngineProfile, QWebEngineSettings
    from PySide6.QtWebEngineWidgets import QWebEngineView
    HAVE_WEB = True
except Exception:  # noqa
    HAVE_WEB = False

UPLOAD_URLS = {
    "tiktok": "https://www.tiktok.com/tiktokstudio/upload?from=webapp",
    "instagram": "https://www.instagram.com/",
    "youtube": "https://www.youtube.com/upload",
}
NAMES = {"tiktok": "تيك توك", "instagram": "إنستقرام", "youtube": "يوتيوب"}
CHROME_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
             "Chrome/130.0.0.0 Safari/537.36")

# One JS probe, run every ~1.2 s. It never posts anything: it reports what is on screen,
# where the next thing to click is, and fills the caption box when it shows up.
PROBE_JS = r"""
(function(site, caption, filled){
  const vis = el => { if (!el) return false; const r = el.getBoundingClientRect();
                      return r.width > 4 && r.height > 4 && r.bottom > 0 && r.right > 0; };
  const rect = el => { const r = el.getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2]; };
  const byText = (re, sel) => {
    const els = document.querySelectorAll(sel || 'button, [role=button], a, div[tabindex], span');
    for (const el of els) { const t = (el.innerText || el.getAttribute('aria-label') || '').trim();
      if (t && t.length < 40 && re.test(t) && vis(el)) return el; }
    return null; };
  const out = {state: 'loading', click: null, filled: filled};
  const url = location.href;
  const fill = (el) => {
    if (!el || filled || !caption) return;
    el.focus();
    document.execCommand('selectAll', false, null);
    document.execCommand('insertText', false, caption);
    out.filled = true;
  };
  if (site === 'tiktok') {
    if (/login|signup/.test(url)) { out.state = 'login'; return JSON.stringify(out); }
    const ed = document.querySelector('.public-DraftEditor-content, div[contenteditable="true"]');
    if (ed && vis(ed)) { fill(ed); out.state = out.filled ? 'ready' : 'caption'; return JSON.stringify(out); }
    const inp = document.querySelector('input[type=file]');
    if (inp) {
      let b = byText(/select video|select file|اختيار (ال)?فيديو|اختر (ال)?فيديو|تحديد فيديو|اختيار ملف/i, 'button, [role=button]');
      if (!b) { let p = inp.parentElement; while (p && !(vis(p) && p.getBoundingClientRect().height > 80)) p = p.parentElement; b = p; }
      if (b) out.click = rect(b);
      out.state = 'pick';
    }
    return JSON.stringify(out);
  }
  if (site === 'instagram') {
    if (document.querySelector('input[name=username], input[name=email]') || /accounts\/login/.test(url)) {
      out.state = 'login'; return JSON.stringify(out); }
    const cap = document.querySelector('div[aria-label^="Write a caption"], div[aria-label*="caption" i][contenteditable="true"], div[aria-label*="تسمية" i][contenteditable="true"], div[role=dialog] div[contenteditable="true"]');
    if (cap && vis(cap)) { fill(cap); out.state = out.filled ? 'ready' : 'caption'; return JSON.stringify(out); }
    const dlg = [...document.querySelectorAll('div[role=dialog]')].find(vis);
    if (dlg) {
      const pick = byText(/select from (computer|device)|اختيار من (الكمبيوتر|الجهاز)|اختر من (الكمبيوتر|الجهاز)/i, 'button');
      if (pick) { out.click = rect(pick); out.state = 'pick'; return JSON.stringify(out); }
      const nxt = byText(/^(next|التالي)$/i, 'div[role=button], button');
      if (nxt) { out.click = rect(nxt); out.state = 'next'; return JSON.stringify(out); }
      out.state = 'dialog'; return JSON.stringify(out);
    }
    const create = document.querySelector('svg[aria-label="New post"], svg[aria-label="Create"], svg[aria-label="منشور جديد"], svg[aria-label="إنشاء"]');
    let c = create ? create.closest('a, div[role=button], [role=link], span') : null;
    if (!c) c = byText(/^(create|إنشاء)$/i, 'a, span, div[role=button]');
    if (c) { out.click = rect(c); out.state = 'create'; }
    const post = byText(/^(post|منشور)$/i, 'a, span, div[role=button]');
    if (post && create && [...document.querySelectorAll('[role=menu], [role=dialog]')].some(vis)) { out.click = rect(post); out.state = 'menu'; }
    return JSON.stringify(out);
  }
  if (site === 'youtube') {
    if (/accounts\.google|ServiceLogin|signin/.test(url)) { out.state = 'login'; return JSON.stringify(out); }
    const ed = document.querySelector('#title-textarea #textbox, ytcp-social-suggestions-textbox #textbox');
    if (ed && vis(ed)) { fill(ed); out.state = out.filled ? 'ready' : 'caption'; return JSON.stringify(out); }
    const b = document.querySelector('#select-files-button, ytcp-uploads-file-picker #select-files-button');
    if (b && vis(b)) { out.click = rect(b); out.state = 'pick'; }
    return JSON.stringify(out);
  }
  return JSON.stringify(out);
})(%s, %s, %s)
"""


if HAVE_WEB:
    class AutoFilePage(QWebEnginePage):
        """Answers the site's 'choose a file' dialog with our video."""

        def __init__(self, profile, parent=None):
            super().__init__(profile, parent)
            self.video = ""
            self.picked = 0

        def chooseFiles(self, mode, old, mimes):  # noqa: N802 (Qt name)
            if self.video and Path(self.video).exists():
                self.picked += 1
                return [self.video]
            return super().chooseFiles(mode, old, mimes)


_PROFILE = None


def _profile(data_dir: Path):
    global _PROFILE
    if _PROFILE is None:
        p = QWebEngineProfile("nova-upload")
        store = Path(data_dir) / "web"
        store.mkdir(parents=True, exist_ok=True)
        p.setPersistentStoragePath(str(store / "storage"))
        p.setCachePath(str(store / "cache"))
        p.setPersistentCookiesPolicy(QWebEngineProfile.ForcePersistentCookies)
        p.setHttpUserAgent(CHROME_UA)
        _PROFILE = p
    return _PROFILE


class UploadWindow(QWidget):
    STATUS = {
        "loading": "⏳ أفتح صفحة الرفع…",
        "login": "🔐 سجّل دخولك مرة وحدة بس — بعدها البرنامج يتذكرك",
        "create": "⏳ أفتح نافذة منشور جديد…",
        "menu": "⏳ أختار «منشور»…",
        "dialog": "⏳ أجهز اختيار المقطع…",
        "pick": "⬆️ أختار مقطعك وأبدأ الرفع…",
        "next": "⏭ أكمل للكابشن…",
        "caption": "✍️ أحط الكابشن…",
        "ready": "✅ المقطع انرفع والكابشن انكتب — راجعه واضغط «Post / Share / نشر» بنفسك",
    }

    def __init__(self, data_dir, site: str, video: str, caption: str, parent=None):
        super().__init__(parent, Qt.Window)
        self.site, self.video, self.caption = site, video, caption
        self.setWindowTitle(f"NOVA — النشر على {NAMES.get(site, site)}")
        self.resize(1280, 860)
        self.setLayoutDirection(Qt.RightToLeft)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)
        bar = QFrame(objectName="Pill")
        bl = QHBoxLayout(bar)
        bl.setContentsMargins(14, 8, 8, 8)
        bl.setSpacing(8)
        self.status = QLabel(self.STATUS["loading"])
        self.status.setStyleSheet("font-size:14px;font-weight:600;")
        self.status.setWordWrap(True)
        bl.addWidget(self.status, 1)
        self.hint = QLabel("لو ما بدأ الرفع لحاله: اضغط زر اختيار الملف في الصفحة — مقطعك ينختار تلقائيًا", objectName="Muted")
        self.hint.setWordWrap(True)
        self.hint.hide()
        bl.addWidget(self.hint, 1)
        cp = QPushButton("نسخ الكابشن")
        cp.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.caption))
        bl.addWidget(cp)
        again = QPushButton("ابدأ من جديد")
        again.clicked.connect(self.restart)
        bl.addWidget(again)
        lay.addWidget(bar)
        self.view = QWebEngineView(self)
        self.page = AutoFilePage(_profile(data_dir), self.view)
        self.page.video = video
        self.view.setPage(self.page)
        s = self.page.settings()
        s.setAttribute(QWebEngineSettings.JavascriptCanAccessClipboard, True)
        s.setAttribute(QWebEngineSettings.FullScreenSupportEnabled, True)
        lay.addWidget(self.view, 1)
        self.filled = False
        self.clicks = 0
        self.last_state = ""
        self.ticks = 0
        self.timer = QTimer(self, interval=1200)
        self.timer.timeout.connect(self._tick)
        self.page.loadFinished.connect(lambda ok: self.timer.start())
        QGuiApplication.clipboard().setText(caption)
        self.view.load(QUrl(UPLOAD_URLS[site]))

    def restart(self):
        self.filled = False
        self.clicks = 0
        self.page.picked = 0
        self.view.load(QUrl(UPLOAD_URLS[self.site]))

    def _tick(self):
        self.ticks += 1
        js = PROBE_JS % (json.dumps(self.site), json.dumps(self.caption), "true" if self.filled else "false")
        self.page.runJavaScript(js, 0, self._on_probe)

    def _on_probe(self, res):
        try:
            d = json.loads(res or "{}")
        except (TypeError, ValueError):
            return
        st = d.get("state", "loading")
        if d.get("filled"):
            self.filled = True
        if st != self.last_state:
            self.last_state = st
            self.clicks = 0
        self.status.setText(self.STATUS.get(st, self.STATUS["loading"]))
        # after a while without progress, tell the person the one thing to do
        self.hint.setVisible(st in ("pick", "dialog", "create", "loading") and self.ticks > 12 and not self.page.picked)
        if st == "ready":
            self.timer.setInterval(4000)
            return
        pt = d.get("click")
        # click at most a few times per state, and never once the file was given (except 'next')
        if pt and self.clicks < 3 and (st == "next" or not self.page.picked or st in ("create", "menu")):
            if st == "pick" and self.page.picked:
                return
            self.clicks += 1
            self._click(pt[0], pt[1])

    def _click(self, x, y):
        """A real (trusted) mouse click inside the page, so the site may open its file picker."""
        target = self.view.focusProxy() or self.view
        z = self.view.zoomFactor()
        pos = QPointF(x * z, y * z)
        gpos = QPointF(target.mapToGlobal(pos.toPoint()))
        for et in (QEvent.MouseButtonPress, QEvent.MouseButtonRelease):
            ev = QMouseEvent(et, pos, gpos, Qt.LeftButton,
                             Qt.LeftButton if et == QEvent.MouseButtonPress else Qt.NoButton, Qt.NoModifier)
            QApplication.sendEvent(target, ev)

    def closeEvent(self, e):
        self.timer.stop()
        self.page.video = ""
        super().closeEvent(e)
