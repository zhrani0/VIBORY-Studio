"""
NOVA Studio - download your clips from TikTok / Instagram / YouTube Shorts (yt-dlp).

Uses the yt-dlp command line:
  * installed app  -> yt-dlp.exe, fetched once into the data folder and kept up to date (-U),
                      because TikTok / Instagram change often and the downloader must follow.
  * from source    -> the yt_dlp Python package (python -m yt_dlp).
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

import engine as E

YTDLP_EXE_URL = "https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe"
URL_RE = re.compile(r"https?://[^\s\"'<>]+", re.I)
SITES = {
    "tiktok": ("tiktok.com", "vm.tiktok", "vt.tiktok"),
    "instagram": ("instagram.com", "instagr.am"),
    "youtube": ("youtube.com/shorts", "youtu.be", "youtube.com/watch"),
}
_NOWIN = 0x08000000 if os.name == "nt" else 0   # CREATE_NO_WINDOW


def site_of(url: str) -> str:
    u = (url or "").lower()
    for k, keys in SITES.items():
        if any(x in u for x in keys):
            return k
    return ""


def find_link(text: str) -> str:
    """First TikTok / Instagram / YouTube link inside some text (e.g. the clipboard)."""
    for m in URL_RE.findall(text or ""):
        if site_of(m):
            return m.rstrip(").,،")
    return ""


def _bin_dir(data_dir: Path) -> Path:
    d = Path(data_dir) / "bin"
    d.mkdir(parents=True, exist_ok=True)
    return d


def base_cmd(data_dir: Path) -> list[str] | None:
    """How to call yt-dlp here, or None if it still has to be downloaded."""
    if not getattr(sys, "frozen", False):
        try:
            import yt_dlp  # noqa: F401
            return [sys.executable, "-m", "yt_dlp"]
        except Exception:  # noqa
            pass
    exe = _bin_dir(data_dir) / ("yt-dlp.exe" if os.name == "nt" else "yt-dlp")
    if exe.exists() and exe.stat().st_size > 1_000_000:
        return [str(exe)]
    return None


def install(data_dir: Path, progress=None) -> list[str]:
    """Download yt-dlp.exe (Windows) into the data folder."""
    if os.name != "nt":
        raise RuntimeError("ثبّت yt-dlp: pip install yt-dlp")
    dst = _bin_dir(data_dir) / "yt-dlp.exe"
    tmp = dst.with_suffix(".part")
    req = urllib.request.Request(YTDLP_EXE_URL, headers={"User-Agent": "NOVA-Studio"})
    with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        got = 0
        while True:
            chunk = r.read(1 << 20)
            if not chunk:
                break
            f.write(chunk)
            got += len(chunk)
            if progress and total:
                progress(got / total)
    tmp.replace(dst)
    return [str(dst)]


def self_update(cmd: list[str]) -> str:
    """yt-dlp -U (only for the standalone exe; the Python package updates with pip)."""
    if len(cmd) != 1:
        return ""
    r = subprocess.run(cmd + ["-U"], capture_output=True, text=True, timeout=120,
                       creationflags=_NOWIN, encoding="utf-8", errors="replace")
    lines = (r.stdout or r.stderr or "").strip().splitlines()
    return lines[-1] if lines else ""


def _common(cookies: str) -> list[str]:
    args = ["--no-warnings", "--socket-timeout", "20"]
    if cookies:
        if os.path.isfile(cookies):
            args += ["--cookies", cookies]
        else:
            args += ["--cookies-from-browser", cookies]
    return args


def probe(cmd: list[str], url: str, cookies: str = "", limit: int = 60) -> list[dict]:
    """List what a link holds: one video, or many (a profile / playlist)."""
    a = cmd + ["-J", "--flat-playlist", "--playlist-end", str(limit)] + _common(cookies) + [url]
    r = subprocess.run(a, capture_output=True, text=True, timeout=120, creationflags=_NOWIN,
                       encoding="utf-8", errors="replace")
    if r.returncode != 0 or not r.stdout.strip():
        raise RuntimeError(friendly_error(r.stderr or r.stdout))
    d = json.loads(r.stdout)
    entries = d.get("entries")
    items = entries if entries else [d]
    out = []
    for e in items:
        if not e:
            continue
        u = e.get("webpage_url") or e.get("url") or ""
        if u and not u.startswith("http"):
            u = d.get("webpage_url", url)
        thumbs = e.get("thumbnails") or []
        th = e.get("thumbnail") or (thumbs[-1].get("url") if thumbs else "")
        out.append({
            "url": u or url,
            "title": (e.get("title") or e.get("description") or e.get("id") or "مقطع").strip()[:120],
            "uploader": e.get("uploader") or e.get("channel") or d.get("uploader") or "",
            "duration": float(e.get("duration") or 0),
            "width": int(e.get("width") or 0), "height": int(e.get("height") or 0),
            "fps": float(e.get("fps") or 0),
            "thumb": th or "",
            "site": site_of(u or url),
        })
    return out


QUALITY_SORT = {
    "best": "res,fps,vcodec:h264,acodec:m4a",
    "2160": "res:2160,fps,vcodec:h264",
    "1440": "res:1440,fps,vcodec:h264",
    "1080": "res:1080,fps,vcodec:h264",
    "720": "res:720,fps,vcodec:h264",
}


def download_cmd(cmd: list[str], url: str, out_dir: str, quality: str = "best",
                 cookies: str = "") -> list[str]:
    a = cmd + _common(cookies) + [
        "-f", "bv*+ba/b", "-S", QUALITY_SORT.get(quality, QUALITY_SORT["best"]),
        "--merge-output-format", "mp4", "--no-mtime", "--no-part", "--restrict-filenames",
        "-o", os.path.join(out_dir, "%(uploader,channel|clip).40s_%(id)s.%(ext)s"),
        "--newline", "--progress-template", "download:NOVA|%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s",
        "--print", "after_move:NOVAFILE|%(filepath)s",
    ]
    if os.path.isabs(E.FFMPEG) and os.path.exists(E.FFMPEG):
        a += ["--ffmpeg-location", str(Path(E.FFMPEG).parent)]
    return a + [url]


def parse_line(line: str):
    """-> ("progress", pct, speed, eta) | ("file", path) | None"""
    line = line.strip()
    if line.startswith("NOVA|"):
        parts = line.split("|")
        try:
            pct = float(parts[1].strip().rstrip("%")) / 100.0
        except (ValueError, IndexError):
            pct = 0.0
        return ("progress", pct, parts[2].strip() if len(parts) > 2 else "",
                parts[3].strip() if len(parts) > 3 else "")
    if line.startswith("NOVAFILE|"):
        return ("file", line.split("|", 1)[1].strip())
    return None


def friendly_error(err: str) -> str:
    e = (err or "").strip()
    low = e.lower()
    if "login" in low or "cookies" in low or "rate-limit" in low or "private" in low:
        return ("المنصة تبي تسجيل دخول لهذا المقطع.\n"
                "اختر متصفحك من «الكوكيز» (المتصفح اللي مسجل فيه دخول) وجرّب مرة ثانية.")
    if "unsupported url" in low:
        return "الرابط هذا مو مدعوم — تأكد إنه رابط مقطع من تيك توك أو إنستقرام."
    if "could not copy" in low and "cookie" in low:
        return "سكّر المتصفح (عشان ينفتح ملف الكوكيز) وجرّب مرة ثانية، أو اختر Firefox."
    if "unable to download" in low or "timed out" in low or "connection" in low:
        return "ما قدرت أوصل للمنصة — تأكد من النت وجرّب مرة ثانية."
    last = [l for l in e.splitlines() if l.strip()][-3:]
    return "\n".join(last) or "صار خطأ في التحميل."


def enhance_command(src: str, dst: str, info: "E.MediaInfo", height: int, fps: int,
                    use_gpu: bool) -> tuple[list[str], float]:
    """Optional after-download upgrade: upscale (lanczos + CAS sharpen) and/or smooth to a
    higher frame rate with motion interpolation. It can't add detail the source never had,
    but it looks cleaner after the platform's own compression than a plain upscale."""
    vf = []
    if height and info.height and height > info.height:
        vf.append(f"scale=-2:{height}:flags=lanczos")
        vf.append("cas=0.45")
    if fps and info.fps and fps > info.fps + 1:
        vf.append(f"minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1")
    vf.append("format=yuv420p")
    cmd = [E.FFMPEG, "-y", "-hide_banner", "-nostats", "-i", src, "-vf", ",".join(vf),
           "-map", "0:v:0", "-map", "0:a?", "-c:a", "copy"]
    cmd += E.encoder_args("h264" if (height or 0) <= 1440 else "hevc", 16, use_gpu)
    cmd += ["-movflags", "+faststart", "-progress", "pipe:1", dst]
    return cmd, info.duration
