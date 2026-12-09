"""
VIBORY Studio - auto captions: speech -> words with timestamps (faster-whisper,
runs on your PC, Arabic + English) -> short caption lines. Drawing is done by the app (Qt).
"""
from __future__ import annotations

import glob
import os
import re
import site
import sys

import engine as E

MODELS = {"fast": "small", "accurate": "large-v3-turbo"}
_models: dict = {}


def _add_cuda_dlls():
    """Let CTranslate2 find cuBLAS/cuDNN installed with pip (nvidia-* wheels) on Windows."""
    if os.name != "nt":
        return
    roots = []
    try:
        roots += site.getsitepackages()
    except Exception:  # noqa
        pass
    roots.append(os.path.join(sys.prefix, "Lib", "site-packages"))
    for r in roots:
        for d in glob.glob(os.path.join(r, "nvidia", "*", "bin")):
            try:
                os.add_dll_directory(d)
            except (OSError, AttributeError):
                pass
            os.environ["PATH"] = d + os.pathsep + os.environ.get("PATH", "")


def available() -> bool:
    try:
        import importlib.util
        return importlib.util.find_spec("faster_whisper") is not None
    except Exception:  # noqa
        return False


def _cuda_libs_ok() -> bool:
    """CTranslate2 needs cuBLAS 12 + cuDNN 9 DLLs to run on the GPU. Check they really load."""
    if os.name != "nt":
        return True
    import ctypes
    try:
        ctypes.WinDLL("cublas64_12.dll")
        ctypes.WinDLL("cudnn64_9.dll")
        return True
    except OSError:
        return False


def load_model(quality: str, log=lambda m: None, force_cpu: bool = False):
    size = MODELS.get(quality, "small")
    key = (size, force_cpu)
    if key in _models:
        return _models[key]
    _add_cuda_dlls()
    from faster_whisper import WhisperModel
    log("⏳ أجهّز نموذج الكلام (أول مرة ينزّل من النت — مرة وحدة بس)…")
    model, dev = None, "cpu"
    if not force_cpu and _cuda_libs_ok():
        try:
            model = WhisperModel(size, device="cuda", compute_type="float16")
            dev = "cuda"
        except Exception:  # noqa
            model = None
    if model is None:
        model = WhisperModel(size, device="cpu", compute_type="int8")
        dev = "cpu"
    _models[key] = (model, dev)
    return _models[key]


def _gpu_error(ex: Exception) -> bool:
    m = str(ex).lower()
    return any(k in m for k in ("cublas", "cudnn", "cuda", "cufft", ".dll", "gpu"))


def extract_wav(path: str, info: E.MediaInfo, track: int, s: E.Settings, dst: str) -> bool:
    """Mono 16 kHz WAV of the chosen track (-1 = the user's mix of all tracks)."""
    if not info.audio_tracks:
        return False
    if track >= 0:
        graph = f"[0:a:{min(track, len(info.audio_tracks) - 1)}]aresample=16000,aformat=channel_layouts=mono[a]"
    else:
        graph = E.audio_graph(s, info, 0, "m") + ";[m]aresample=16000,aformat=channel_layouts=mono[a]"
    r = E.run_quiet([E.FFMPEG, "-y", "-v", "error", "-i", path, "-filter_complex", graph,
                     "-map", "[a]", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", dst], timeout=600)
    return r.returncode == 0 and os.path.exists(dst)


def transcribe(path: str, info: E.MediaInfo, lang: str, quality: str, track: int,
               s: E.Settings, tmp: str, log=lambda m: None, progress=lambda f: None,
               cancelled=lambda: False) -> list[dict]:
    """-> [{"s": sec, "e": sec, "w": word}] in the clip's own time."""
    wav = os.path.join(tmp, f"cap_{abs(hash(path))}.wav")
    if not extract_wav(path, info, track, s, wav):
        raise RuntimeError("ما قدرت أطلع الصوت من المقطع")
    # read the WAV ourselves and hand Whisper the samples directly
    # (avoids faster-whisper's PyAV file decoder, which breaks with newer PyAV versions)
    import wave
    import numpy as np
    with wave.open(wav, "rb") as wf:
        audio = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    if audio.size < 1600:
        raise RuntimeError("الصوت قصير مرة أو فاضي")
    dur = max(0.1, info.duration)

    def run(model):
        segments, _info = model.transcribe(
            audio, language=(lang or None), word_timestamps=True, vad_filter=True, beam_size=5,
            initial_prompt=("كلام سعودي عن ألعاب فيديو، وورزون، قيمز." if lang == "ar" else None))
        out = []
        for seg in segments:          # the real work (and any GPU error) happens while iterating
            if cancelled():
                break
            for w in (seg.words or []):
                txt = (w.word or "").strip()
                if txt:
                    out.append({"s": round(float(w.start), 3), "e": round(float(w.end), 3), "w": txt})
            progress(min(1.0, float(seg.end) / dur))
        return out

    model, dev = load_model(quality, log)
    log(f"🎙️ أسمع الكلام… ({'كرت الشاشة' if dev == 'cuda' else 'المعالج'})")
    try:
        words = run(model)
    except Exception as ex:  # noqa
        if dev != "cuda" or not _gpu_error(ex):
            raise
        log("⚠️ كرت الشاشة ما زبط للكابشن — أكمل بالمعالج…")
        model, dev = load_model(quality, log, force_cpu=True)
        words = run(model)
    try:
        os.remove(wav)
    except OSError:
        pass
    return words


# ---------------------------------------------------------------------------
# words -> caption lines
# ---------------------------------------------------------------------------
END_PUNCT = re.compile(r"[.!?؟،,…]$")


def chunk(words: list[dict], max_words: int = 4, max_gap: float = 0.6, max_chars: int = 30) -> list[dict]:
    """Group words (already in OUTPUT time) into short caption lines."""
    lines, cur = [], []
    for w in words:
        if cur:
            gap = w["s"] - cur[-1]["e"]
            chars = sum(len(x["w"]) + 1 for x in cur) + len(w["w"])
            if len(cur) >= max_words or gap > max_gap or chars > max_chars or END_PUNCT.search(cur[-1]["w"]):
                lines.append(cur)
                cur = []
        cur.append(w)
    if cur:
        lines.append(cur)
    out = []
    for ln in lines:
        out.append({"s": ln[0]["s"], "e": max(ln[-1]["e"], ln[0]["s"] + 0.3), "words": ln})
    for i in range(len(out) - 1):  # no overlaps
        out[i]["e"] = min(out[i]["e"] + 0.15, out[i + 1]["s"])
    return out


