#!/usr/bin/env python3
"""Look closely at part of one clip, to find the exact moment (a toss, a laugh, a kiss on the hand).

Usage:
  python3 workflow/peek.py raw/IMG_6768.MOV --from 2.8 --to 5.2 --step 0.2
  -> workflow/out/peek/IMG_6768_2.8-5.2.jpg, frames left to right, top to bottom, every --step seconds
"""
import argparse, math, os, subprocess

ap = argparse.ArgumentParser()
ap.add_argument("clip")
ap.add_argument("--from", dest="start", type=float, default=0.0)
ap.add_argument("--to", dest="end", type=float, required=True)
ap.add_argument("--step", type=float, default=0.5)
ap.add_argument("--out", default="workflow/out/peek")
a = ap.parse_args()

n = max(1, int(round((a.end - a.start) / a.step)))
cols = min(n, 6)
rows = math.ceil(n / cols)
os.makedirs(a.out, exist_ok=True)
name = os.path.splitext(os.path.basename(a.clip))[0]
dest = os.path.join(a.out, f"{name}_{a.start:g}-{a.end:g}.jpg")
vf = (f"fps={1 / a.step},scale=200:356:force_original_aspect_ratio=increase,crop=200:356,"
      f"pad=204:360:2:2:white,tile={cols}x{rows}")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(a.start), "-t", str(a.end - a.start),
                "-i", a.clip, "-vf", vf, "-frames:v", "1", dest], check=True)
print(dest)
for i in range(n):
    print(f"  frame {i + 1}: {a.start + i * a.step:.2f} s")
