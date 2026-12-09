"""
VIBORY Studio - automatic action/highlight finder.
Listens to the game audio: gunfire bursts, explosions, kill sounds and you shouting
make the audio loud AND dense with sharp hits. We score every 0.1 s, then pick the
strongest moments and turn them into ready-made cuts.
"""
from __future__ import annotations

import numpy as np

import engine as E

RATE = 8000
HOP = 0.1  # seconds per analysis step


def _audio(path: str, info: E.MediaInfo, track: int, s: E.Settings) -> np.ndarray | None:
    if not info.audio_tracks:
        return None
    if 0 <= track < len(info.audio_tracks):
        graph = f"[0:a:{track}]aformat=channel_layouts=mono,aresample={RATE}[a]"
    else:
        graph = E.audio_graph(s, info, 0, "m") + f";[m]aformat=channel_layouts=mono,aresample={RATE}[a]"
    import subprocess
    r = subprocess.run([E.FFMPEG, "-v", "error", "-i", path, "-filter_complex", graph, "-map", "[a]",
                        "-f", "s16le", "-ac", "1", "-ar", str(RATE), "-"],
                       capture_output=True, creationflags=E.NO_WINDOW, timeout=900)
    if not r.stdout:
        return None
    return np.frombuffer(r.stdout, dtype=np.int16).astype(np.float32) / 32768.0


def score_curve(x: np.ndarray) -> np.ndarray:
    """Action score per 0.1 s step (0..1)."""
    hop = int(RATE * HOP)
    n = len(x) // hop
    if n < 5:
        return np.zeros(max(n, 0))
    fr = x[: n * hop].reshape(n, hop)
    rms = np.sqrt((fr ** 2).mean(axis=1) + 1e-9)
    db = 20 * np.log10(rms)
    # sharp hits = sudden rises of energy (10 ms windows). Gunfire/explosions rise again and
    # again; a steady loud sound (music, a tone, engine hum) does not.
    sub = int(RATE * 0.01)
    m = len(x) // sub
    e = np.log10((x[: m * sub].reshape(m, sub) ** 2).mean(axis=1) + 1e-7)
    flux = np.maximum(0.0, np.diff(e, prepend=e[:1]))
    per = int(HOP / 0.01)
    hits = flux[: n * per].reshape(n, per).sum(axis=1) if m >= n * per else np.zeros(n)

    def norm(v):
        lo, hi = np.percentile(v, 20), np.percentile(v, 99.5)
        return np.clip((v - lo) / max(hi - lo, 1e-6), 0, 1)
    raw = 0.3 * norm(db) + 0.7 * norm(hits)
    # density over ~1.5 s: a burst of action beats a single loud pop
    k = np.ones(15) / 15
    dens = np.convolve(raw, k, mode="same")
    peak = np.convolve(raw, np.ones(5) / 5, mode="same")
    return np.clip(0.6 * dens + 0.4 * peak, 0, 1)


def find(path: str, info: E.MediaInfo, count: int = 5, before: float = 4.0, after: float = 2.0,
         track: int = -1, s: E.Settings | None = None) -> list[dict]:
    """-> [{"start", "end", "peak", "score"}] sorted by time."""
    s = s or E.Settings()
    x = _audio(path, info, track, s)
    if x is None:
        return []
    sc = score_curve(x)
    if sc.size == 0:
        return []
    dur = info.duration or len(sc) * HOP
    gap = int((before + after) / HOP)
    order = np.argsort(sc)[::-1]
    taken = np.zeros(len(sc), dtype=bool)
    picks = []
    floor = max(0.35, float(np.percentile(sc, 75)))
    for i in order:
        if len(picks) >= count or sc[i] < floor:
            break
        if taken[max(0, i - gap): i + gap].any():
            continue
        taken[i] = True
        picks.append(i)
    out = []
    for i in sorted(picks):
        t = i * HOP
        # move the "kill moment" to the loudest instant nearby
        lo, hi = max(0, i - 8), min(len(sc), i + 8)
        t = (lo + int(np.argmax(sc[lo:hi]))) * HOP
        a, b = max(0.0, t - before), min(dur, t + after)
        out.append({"start": round(float(a), 2), "end": round(float(b), 2), "peak": round(float(t), 2),
                    "score": round(float(sc[i]), 3)})
    # merge overlaps
    merged = []
    for h in out:
        if merged and h["start"] < merged[-1]["end"]:
            merged[-1]["end"] = max(merged[-1]["end"], h["end"])
            if h["score"] > merged[-1]["score"]:
                merged[-1]["peak"], merged[-1]["score"] = h["peak"], h["score"]
        else:
            merged.append(dict(h))
    return merged
