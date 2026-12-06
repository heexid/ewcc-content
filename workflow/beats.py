#!/usr/bin/env python3
"""Find the music's tempo and beat grid, so every cut can land on a beat.

Usage:
  python3 workflow/beats.py audio/song.mp4 --out workflow/out/beats.json

Writes {bpm, period, offset, beats[], bars[], energy[]}:
  beat k is at offset + period * k (seconds); a bar is 4 beats.
  energy[] is loudness per second (0-100): dips and jumps mark phrase changes,
  good places for a chapter change in the story.
Needs only ffmpeg and numpy.
"""
import argparse, json, os, subprocess, sys, tempfile
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("audio")
ap.add_argument("--out", default="workflow/out/beats.json")
ap.add_argument("--min-bpm", type=float, default=60)
ap.add_argument("--max-bpm", type=float, default=180)
a = ap.parse_args()

sr, hop, win = 22050, 512, 2048
with tempfile.NamedTemporaryFile(suffix=".raw") as tmp:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.audio, "-vn", "-ac", "1", "-ar", str(sr),
                    "-f", "f32le", tmp.name], check=True)
    x = np.fromfile(tmp.name, dtype=np.float32)
if len(x) < sr * 5:
    sys.exit("Audio is shorter than 5 s or could not be read.")

frames = np.lib.stride_tricks.sliding_window_view(x, win)[::hop] * np.hanning(win)
spec = np.log1p(np.abs(np.fft.rfft(frames, axis=1)) * 10)
flux = np.maximum(0, np.diff(spec, axis=0)).sum(1)
flux = (flux - flux.mean()) / (flux.std() + 1e-9)
fps = sr / hop

ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
lags = np.arange(len(ac))
bpm_at = 60 * fps / np.maximum(lags, 1)
ok = (bpm_at >= a.min_bpm) & (bpm_at <= a.max_bpm)
lag = int(lags[ok][np.argmax(ac[ok])])
phase = max(range(lag), key=lambda p: flux[p::lag].sum())
period = lag / fps
offset = phase / fps
dur = len(x) / sr

rms = np.sqrt((frames ** 2).mean(1))
sec = [float(rms[int(i * fps):int((i + 1) * fps)].mean()) for i in range(int(dur))]
peak = max(sec) or 1
beats = [round(offset + period * k, 3) for k in range(int((dur - offset) / period) + 1)]
res = {
    "audio": a.audio, "duration": round(dur, 3),
    "bpm": round(60 / period, 2), "period": round(period, 6), "offset": round(offset, 3),
    "beats": beats, "bars": beats[::4],
    "energy": [int(100 * e / peak) for e in sec],
}
os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
json.dump(res, open(a.out, "w"), indent=1)
print(f"{res['bpm']} BPM · beat {period:.3f} s · bar {4 * period:.3f} s · first beat {offset:.2f} s · length {dur:.1f} s")
print("bars at:", " ".join(f"{b:.2f}" for b in res["bars"][:24]), "...")
print(f"-> {a.out}")
