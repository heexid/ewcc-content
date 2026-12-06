#!/usr/bin/env python3
"""Measure the mood, pace and look of the reference videos, so the new reel matches them.

Usage:
  python3 workflow/analyze_reference.py references/ --out workflow/out/reference

For each video in references/ it reports:
  duration, fps, number of cuts and average shot length (pace),
  brightness and warmth (look), whether it has its own music,
and writes a contact sheet (one frame every 2 s) to read the mood and theme by eye.
Writes <out>/reference.json with the numbers and a summary across all references.

A folder of raw iPhone clips (one take each, no cuts) also works: then it reports
how long each take is, which is a hint for how long a shot can hold.
"""
import argparse, json, os, re, subprocess, sys

VIDEO_EXT = (".mov", ".mp4", ".m4v")


def run(args):
    return subprocess.run(args, capture_output=True, text=True).stderr


def analyse(path, out_dir):
    meta = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-print_format", "json",
                                               "-show_format", "-show_streams", path]))
    v = next(s for s in meta["streams"] if s.get("codec_type") == "video")
    dur = float(meta["format"]["duration"])
    num, den = (int(x) for x in v.get("r_frame_rate", "30/1").split("/"))
    # cuts: compare frames 0.25 s apart, so dissolves count as well as hard cuts;
    # detections under 1 s apart are one cut, and nothing in the first 0.5 s counts
    log = run(["ffmpeg", "-v", "info", "-i", path, "-vf", "fps=4,scale=270:-2,select='gt(scene,0.1)',showinfo",
               "-an", "-f", "null", "-"])
    cuts = []
    for t in (float(t) for t in re.findall(r"pts_time:([\d.]+)", log)):
        if t >= 0.5 and (not cuts or t - cuts[-1] >= 1.0):
            cuts.append(t)
    shots = len(cuts) + 1
    # look: average luma and warmth (V minus U) over 10 sampled frames
    log = run(["ffmpeg", "-v", "info", "-i", path, "-vf",
               f"fps=10/{dur},scale=270:-2,signalstats,metadata=print", "-an", "-f", "null", "-"])
    y = [float(m) for m in re.findall(r"signalstats\.YAVG=([\d.]+)", log)]
    u = [float(m) for m in re.findall(r"signalstats\.UAVG=([\d.]+)", log)]
    vv = [float(m) for m in re.findall(r"signalstats\.VAVG=([\d.]+)", log)]
    name = os.path.splitext(os.path.basename(path))[0]
    sheet = os.path.join(out_dir, name + ".jpg")
    n = max(1, min(30, int(dur / 2)))
    cols = min(n, 6)
    rows = -(-n // cols)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf",
                    f"fps={n}/{dur},scale=150:266:force_original_aspect_ratio=increase,crop=150:266,"
                    f"pad=154:270:2:2:white,tile={cols}x{rows}", "-frames:v", "1", sheet], check=True)
    return {
        "file": path, "duration": round(dur, 2), "fps": round(num / den, 2) if den else 0,
        "cuts": len(cuts), "avg_shot": round(dur / shots, 2),
        "brightness": round(sum(y) / len(y), 1) if y else None,
        "warmth": round((sum(vv) - sum(u)) / len(u), 1) if u else None,
        "has_audio": any(s.get("codec_type") == "audio" for s in meta["streams"]),
        "sheet": sheet,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("ref_dir")
    ap.add_argument("--out", default="workflow/out/reference")
    a = ap.parse_args()
    files = sorted(os.path.join(a.ref_dir, f) for f in os.listdir(a.ref_dir)
                   if f.lower().endswith(VIDEO_EXT) and not f.startswith("."))
    if not files:
        sys.exit(f"No videos in {a.ref_dir}: ask the person for a reference reel, or go by DESIGN-SYSTEM.md defaults.")
    os.makedirs(a.out, exist_ok=True)
    res = [analyse(f, a.out) for f in files]
    print(f"{'reference':<28} {'dur':>6} {'fps':>5} {'cuts':>5} {'avg shot':>9} {'bright':>7} {'warm':>6}")
    for r in res:
        print(f"{os.path.basename(r['file']):<28} {r['duration']:>6.1f} {r['fps']:>5} {r['cuts']:>5} "
              f"{r['avg_shot']:>8.2f}s {r['brightness']!s:>7} {r['warmth']!s:>6}")
    edited = [r for r in res if r["cuts"] > 0]
    summary = {
        "edited_references": len(edited),
        "avg_shot": round(sum(r["avg_shot"] for r in edited) / len(edited), 2) if edited else None,
        "warmth": round(sum(r["warmth"] or 0 for r in res) / len(res), 1),
        "brightness": round(sum(r["brightness"] or 0 for r in res) / len(res), 1),
    }
    json.dump({"references": res, "summary": summary}, open(os.path.join(a.out, "reference.json"), "w"), indent=1)
    if edited:
        print(f"\nPace: about {summary['avg_shot']} s per shot across {len(edited)} edited reference(s).")
    else:
        print("\nNo cuts found: these look like raw takes, not edited reels. Pace comes from DESIGN-SYSTEM.md §7.")
    print(f"Warmth {summary['warmth']} (above 0 = warm), brightness {summary['brightness']} (0-255).")
    print(f"Sheets to read the mood and theme: {a.out}/*.jpg")


if __name__ == "__main__":
    main()
