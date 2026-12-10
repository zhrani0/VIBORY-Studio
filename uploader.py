"""
NOVA Studio - one-click upload to TikTok / Instagram / YouTube through your own browser.

Opens Google Chrome (or Edge, which every Windows has, when Chrome isn't installed) in a clean app window with
its own NOVA profile, so you sign in once and it remembers you. NOVA drives that window over the
browser's local debugging port (it only listens on 127.0.0.1): it opens the upload page, hands
the site YOUR video file directly, and types the caption. You check it and press Post yourself.

A real browser is used (not a built-in one) because the platforms test the video inside the
browser before uploading, and only a full browser has the H.264 / AAC decoders for that.
"""
from __future__ import annotations

import json
import os
import shutil
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame

try:
    import websocket  # websocket-client
    HAVE_WS = True
except Exception:  # noqa
    HAVE_WS = False

UPLOAD_URLS = {
    "tiktok": "https://www.tiktok.com/tiktokstudio/upload?from=webapp",
    "instagram": "https://www.instagram.com/",
    "youtube": "https://www.youtube.com/upload",
}
HOSTS = {"tiktok": "tiktok.com", "instagram": "instagram.com", "youtube": "youtube.com"}
NAMES = {"tiktok": "تيك توك", "instagram": "إنستقرام", "youtube": "يوتيوب"}
_NOWIN = 0x08000000 if os.name == "nt" else 0


def find_browser() -> str:
    """Google Chrome first, then Edge (ships with Windows), Brave, Chromium."""
    cands = []
    if os.name == "nt":
        pf = [os.environ.get(k, "") for k in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA")]
        for base in filter(None, pf):
            cands.append(os.path.join(base, r"Google\Chrome\Application\chrome.exe"))
        for base in filter(None, pf):
            cands.append(os.path.join(base, r"Microsoft\Edge\Application\msedge.exe"))
        for base in filter(None, pf):
            cands.append(os.path.join(base, r"BraveSoftware\Brave-Browser\Application\brave.exe"))
    else:
        for n in ("google-chrome", "microsoft-edge", "chromium", "chromium-browser", "brave-browser"):
            p = shutil.which(n)
            if p:
                cands.append(p)
        cands += [os.environ.get("NOVA_BROWSER", "")]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return ""


def available() -> bool:
    return HAVE_WS and bool(find_browser())


def _free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def _http_json(port, path, timeout=2.0):
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}")
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # never through a proxy
    with opener.open(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


# Reports what is on screen and where the next button is; fills nothing by itself.
PROBE_JS = r"""
(function(site){
  const vis = el => { if (!el) return false; const r = el.getBoundingClientRect();
                      return r.width > 4 && r.height > 4 && r.bottom > 0 && r.right > 0; };
  const rect = el => { const r = el.getBoundingClientRect(); return [r.left + r.width/2, r.top + r.height/2]; };
  const byText = (re, sel) => {
    const els = document.querySelectorAll(sel || 'button, [role=button], a, span');
    for (const el of els) { const t = (el.innerText || el.getAttribute('aria-label') || '').trim();
      if (t && t.length < 40 && re.test(t) && vis(el)) return el; }
    return null; };
  const out = {state: 'loading', click: null, input: false, caption: null};
  const url = location.href;
  const mark = el => { document.querySelectorAll('[data-nova]').forEach(e => e.removeAttribute('data-nova'));
                       el.setAttribute('data-nova', '1'); };
  if (site === 'tiktok') {
    if (/login|signup/.test(url)) { out.state = 'login'; return JSON.stringify(out); }
    const ed = document.querySelector('.public-DraftEditor-content, div[contenteditable="true"]');
    if (ed && vis(ed)) { mark(ed); out.state = 'caption'; out.caption = rect(ed); return JSON.stringify(out); }
    const inp = document.querySelector('input[type=file]');
    if (inp) { mark(inp); out.input = true; out.state = 'pick'; }
    return JSON.stringify(out);
  }
  if (site === 'instagram') {
    if (document.querySelector('input[name=username], input[name=email]') || /accounts\/login/.test(url)) {
      out.state = 'login'; return JSON.stringify(out); }
    const dlg = [...document.querySelectorAll('div[role=dialog]')].find(vis);
    const cap = document.querySelector('div[aria-label^="Write a caption"], div[role=dialog] div[contenteditable="true"]');
    if (cap && vis(cap)) { mark(cap); out.state = 'caption'; out.caption = rect(cap); return JSON.stringify(out); }
    if (dlg) {
      const inp = dlg.querySelector('input[type=file]') || document.querySelector('input[type=file]');
      const pick = byText(/select from (computer|device)|اختيار من (الكمبيوتر|الجهاز)|اختر من (الكمبيوتر|الجهاز)/i, 'button');
      if (inp && pick) { mark(inp); out.input = true; out.state = 'pick'; return JSON.stringify(out); }
      const nxt = byText(/^(next|التالي)$/i, 'div[role=button], button');
      if (nxt) { out.click = rect(nxt); out.state = 'next'; return JSON.stringify(out); }
      out.state = 'dialog'; return JSON.stringify(out);
    }
    const post = byText(/^(post|منشور)$/i, 'a, span, div[role=button]');
    const menuOpen = [...document.querySelectorAll('[role=menu], [role=dialog]')].some(vis);
    if (post && menuOpen) { out.click = rect(post); out.state = 'menu'; return JSON.stringify(out); }
    const create = document.querySelector('svg[aria-label="New post"], svg[aria-label="Create"], svg[aria-label="منشور جديد"], svg[aria-label="إنشاء"]');
    let c = create ? create.closest('a, div[role=button], [role=link], span') : null;
    if (!c) c = byText(/^(create|إنشاء)$/i, 'a, span, div[role=button]');
    if (c) { out.click = rect(c); out.state = 'create'; }
    return JSON.stringify(out);
  }
  if (site === 'youtube') {
    if (/accounts\.google|ServiceLogin|signin/.test(url)) { out.state = 'login'; return JSON.stringify(out); }
    const ed = document.querySelector('#title-textarea #textbox, ytcp-social-suggestions-textbox #textbox');
    if (ed && vis(ed)) { mark(ed); out.state = 'caption'; out.caption = rect(ed); return JSON.stringify(out); }
    const inp = document.querySelector('input[type=file]');
    if (inp) { mark(inp); out.input = true; out.state = 'pick'; }
    return JSON.stringify(out);
  }
  return JSON.stringify(out);
})(%s)
"""


class CDP:
    """Tiny Chrome DevTools Protocol client (one page)."""

    def __init__(self, ws_url):
        self.ws = websocket.create_connection(ws_url, timeout=10, suppress_origin=True,
                                              http_no_proxy=["127.0.0.1", "localhost"])
        self.n = 0
        self.events = []

    def call(self, method, **params):
        self.n += 1
        mid = self.n
        self.ws.send(json.dumps({"id": mid, "method": method, "params": params}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(msg["error"].get("message", "cdp error"))
                return msg.get("result", {})
            if "method" in msg:
                self.events.append(msg)

    def eval(self, js):
        r = self.call("Runtime.evaluate", expression=js, returnByValue=True, awaitPromise=False)
        return (r.get("result") or {}).get("value")

    def node(self, selector):
        r = self.call("Runtime.evaluate", expression=f"document.querySelector({json.dumps(selector)})")
        return (r.get("result") or {}).get("objectId")

    def click(self, x, y):
        for t in ("mousePressed", "mouseReleased"):
            self.call("Input.dispatchMouseEvent", type=t, x=float(x), y=float(y), button="left", clickCount=1)

    def close(self):
        try:
            self.ws.close()
        except Exception:  # noqa
            pass


class UploadDriver(QThread):
    status = Signal(str, str)     # state, extra text
    failed = Signal(str)

    def __init__(self, data_dir, site, video, caption):
        super().__init__()
        self.data_dir, self.site, self.video, self.caption = Path(data_dir), site, video, caption
        self._stop = False
        self._restart = False

    def stop(self):
        self._stop = True

    def restart(self):
        self._restart = True

    # --- browser
    def _launch(self):
        prof = self.data_dir / "browser"
        prof.mkdir(parents=True, exist_ok=True)
        portf = prof / "nova_port.txt"
        try:
            port = int(portf.read_text())
            _http_json(port, "/json/version", 1.0)
            self._open_tab(port)   # already open: just open a new upload page in it
            return port
        except Exception:  # noqa
            pass
        exe = find_browser()
        if not exe:
            raise RuntimeError("ما لقيت Google Chrome ولا Edge على جهازك.")
        port = _free_port()
        args = [exe, f"--remote-debugging-port={port}", "--remote-allow-origins=*",
                f"--user-data-dir={prof}", "--no-first-run", "--no-default-browser-check",
                "--disable-features=Translate", f"--app={UPLOAD_URLS[self.site]}", "--window-size=1280,900"]
        if os.environ.get("NOVA_BROWSER_HEADLESS"):
            args.append("--headless=new")
        subprocess.Popen(args, creationflags=_NOWIN, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(60):
            try:
                _http_json(port, "/json/version", 1.0)
                portf.write_text(str(port))
                return port
            except Exception:  # noqa
                time.sleep(0.25)
        raise RuntimeError("المتصفح ما فتح — جرّب مرة ثانية.")

    def _open_tab(self, port):
        req = urllib.request.Request(f"http://127.0.0.1:{port}/json/new?{UPLOAD_URLS[self.site]}", method="PUT")
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        opener.open(req, timeout=3).read()

    def _page_ws(self, port):
        host = HOSTS[self.site]
        for _ in range(40):
            try:
                pages = [p for p in _http_json(port, "/json") if p.get("type") == "page"]
            except Exception:  # noqa
                pages = []
            mine = [p for p in pages if host in p.get("url", "") or p.get("url", "").startswith("file:")]
            if mine:
                return mine[0]["webSocketDebuggerUrl"]
            time.sleep(0.25)
        raise RuntimeError("ما لقيت صفحة الرفع في المتصفح.")

    # --- main loop
    def run(self):
        try:
            if not HAVE_WS:
                raise RuntimeError("websocket-client غير مثبت")
            port = self._launch()
            cdp = CDP(self._page_ws(port))
        except Exception as ex:  # noqa
            self.failed.emit(str(ex))
            return
        given = False
        filled = False
        clicks: dict = {}
        last = ""
        t0 = time.time()
        try:
            cdp.call("Page.enable")
            cdp.call("Page.setInterceptFileChooserDialog", enabled=True)
        except Exception:  # noqa
            pass
        while not self._stop:
            try:
                if self._restart:
                    self._restart = False
                    given = filled = False
                    clicks.clear()
                    cdp.call("Page.navigate", url=UPLOAD_URLS[self.site])
                    time.sleep(2)
                # a file dialog the site opened by itself -> answer with our video
                for ev in [e for e in cdp.events if e.get("method") == "Page.fileChooserOpened"]:
                    bid = ev["params"].get("backendNodeId")
                    if bid:
                        cdp.call("DOM.setFileInputFiles", files=[self.video], backendNodeId=bid)
                        given = True
                cdp.events.clear()
                d = json.loads(cdp.eval(PROBE_JS % json.dumps(self.site)) or "{}")
                st = d.get("state", "loading")
                if st != last:
                    last = st
                    clicks[st] = 0
                if st == "pick" and d.get("input") and not given:
                    oid = cdp.node("[data-nova]")
                    if oid:
                        cdp.call("DOM.setFileInputFiles", files=[self.video], objectId=oid)
                        given = True
                elif st in ("create", "menu", "next") and d.get("click") and clicks.get(st, 0) < 3:
                    clicks[st] = clicks.get(st, 0) + 1
                    cdp.click(*d["click"])
                elif st == "caption" and not filled and self.caption:
                    cdp.click(*d["caption"])
                    cdp.eval("(function(){const e=document.querySelector('[data-nova]'); if(e){e.focus();"
                             "document.execCommand('selectAll', false, null);}})()")
                    cdp.call("Input.insertText", text=self.caption)
                    filled = True
                show = "ready" if filled else ("uploading" if given and st in ("pick", "loading", "dialog") else st)
                self.status.emit(show, "" if given or time.time() - t0 < 25 else "hint")
            except websocket.WebSocketConnectionClosedException:
                self.status.emit("closed", "")
                break
            except Exception:  # noqa
                pass
            time.sleep(1.2 if not filled else 3.0)
        cdp.close()


class UploadPanel(QWidget):
    """Small NOVA window that follows the upload happening in the browser window."""
    STATUS = {
        "loading": "⏳ أفتح صفحة الرفع في المتصفح…",
        "login": "🔐 سجّل دخولك في نافذة المتصفح — مرة وحدة بس، وبعدها يتذكرك",
        "create": "⏳ أفتح «منشور جديد»…",
        "menu": "⏳ أختار «منشور»…",
        "dialog": "⏳ أجهز اختيار المقطع…",
        "pick": "⬆️ أعطي المنصة مقطعك…",
        "uploading": "⬆️ المقطع ينرفع…",
        "next": "⏭ أكمل لخانة الكابشن…",
        "caption": "✍️ أكتب الكابشن…",
        "ready": "✅ المقطع انرفع والكابشن انكتب — راجعه في المتصفح واضغط Post / Share بنفسك",
        "closed": "انقفلت نافذة المتصفح.",
    }

    def __init__(self, data_dir, site, video, caption, parent=None):
        super().__init__(parent, Qt.Window | Qt.WindowStaysOnTopHint)
        self.setWindowTitle(f"NOVA — الرفع على {NAMES.get(site, site)}")
        self.setLayoutDirection(Qt.RightToLeft)
        self.resize(560, 170)
        self.caption = caption
        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(10)
        box = QFrame(objectName="Panel")
        bl = QVBoxLayout(box)
        bl.setContentsMargins(16, 14, 16, 14)
        bl.setSpacing(8)
        self.status = QLabel(self.STATUS["loading"])
        self.status.setWordWrap(True)
        self.status.setStyleSheet("font-size:14px;font-weight:700;")
        bl.addWidget(self.status)
        self.hint = QLabel("لو ما بدأ الرفع لحاله: اضغط زر اختيار الملف في الصفحة — مقطعك ينختار تلقائيًا.\n"
                           "والكابشن منسوخ، تقدر تلصقه بـ Ctrl+V.", objectName="Muted")
        self.hint.setWordWrap(True)
        self.hint.hide()
        bl.addWidget(self.hint)
        row = QHBoxLayout()
        cp = QPushButton("نسخ الكابشن")
        cp.clicked.connect(lambda: QGuiApplication.clipboard().setText(self.caption))
        again = QPushButton("ابدأ من جديد")
        close = QPushButton("إغلاق")
        row.addWidget(cp)
        row.addWidget(again)
        row.addStretch(1)
        row.addWidget(close)
        bl.addLayout(row)
        lay.addWidget(box)
        QGuiApplication.clipboard().setText(caption)
        self.driver = UploadDriver(data_dir, site, video, caption)
        self.driver.status.connect(self._on_status)
        self.driver.failed.connect(self._on_fail)
        again.clicked.connect(self.driver.restart)
        close.clicked.connect(self.close)
        self.driver.start()

    def _on_status(self, st, extra):
        self.status.setText(self.STATUS.get(st, self.STATUS["loading"]))
        self.hint.setVisible(extra == "hint" and st != "ready")

    def _on_fail(self, msg):
        self.status.setText("ما قدرت أفتح المتصفح: " + msg)
        self.hint.show()

    def closeEvent(self, e):
        self.driver.stop()
        self.driver.wait(3000)
        super().closeEvent(e)
