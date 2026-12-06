#!/usr/bin/env python3
"""List every raw clip in capture order and build contact sheets to review them.

Usage:
  python3 workflow/inventory.py raw/ --out workflow/out/inventory

Writes:
  <out>/inventory.json      one entry per clip, sorted by capture time
  <out>/clips/<name>.jpg    5 frames per clip (10/30/50/70/90 % of its length)
  <out>/sheet-NN.jpg        6 clips per sheet, one row each, for reading in one look

Capture time comes from the iPhone tag com.apple.quicktime.creationdate, then the
container creation_time, then the file name. Story order = this order (DESIGN-SYSTEM.md §6).
"""
import argparse, json, os, subprocess, sys

VIDEO_EXT = (".mov", ".mp4", ".m4v")


def probe(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", path])
    d = json.loads(out)
    v = next((s for s in d["streams"] if s.get("codec_type") == "video"), None)
    if v is None:
        return None
    tags = d["format"].get("tags", {})
    when = tags.get("com.apple.quicktime.creationdate") or tags.get("creation_time") or ""
    w, h = int(v["width"]), int(v["height"])
    rot = 0
    for sd in v.get("side_data_list", []):
        rot = int(sd.get("rotation", rot) or 0)
    if abs(rot) in (90, 270):
        w, h = h, w
    num, den = (int(x) for x in v.get("r_frame_rate", "30/1").split("/"))
    return {
        "file": path,
        "name": os.path.splitext(os.path.basename(path))[0],
        "captured": when,
        "duration": round(float(d["format"]["duration"]), 3),
        "fps": round(num / den, 2) if den else 0,
        "width": w, "height": h,
        "has_audio": any(s.get("codec_type") == "audio" for s in d["streams"]),
    }


def sheet(path, duration, dest):
    vf = f"fps=5/{duration},scale=160:284:force_original_aspect_ratio=increase,crop=160:284,pad=164:288:2:2:white,tile=5x1"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vf", vf, "-frames:v", "1", dest], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("raw_dir")
    ap.add_argument("--out", default="workflow/out/inventory")
    ap.add_argument("--no-sheets", action="store_true")
    a = ap.parse_args()

    files = sorted(os.path.join(a.raw_dir, f) for f in os.listdir(a.raw_dir)
                   if f.lower().endswith(VIDEO_EXT) and not f.startswith("."))
    if not files:
        sys.exit(f"No video files in {a.raw_dir}. Ask the person where the raw footage is.")
    clips = [c for c in (probe(f) for f in files) if c]
    clips.sort(key=lambda c: (c["captured"], c["name"]))

    os.makedirs(os.path.join(a.out, "clips"), exist_ok=True)
    json.dump(clips, open(os.path.join(a.out, "inventory.json"), "w"), indent=1)

    print(f"{'#':>3}  {'clip':<12} {'captured':<26} {'dur':>6} {'fps':>5}  size")
    for i, c in enumerate(clips, 1):
        print(f"{i:>3}  {c['name']:<12} {c['captured']:<26} {c['duration']:>6.2f} {c['fps']:>5}  {c['width']}x{c['height']}")
    total = sum(c["duration"] for c in clips)
    print(f"\n{len(clips)} clips, {total:.1f} s of footage")

    if a.no_sheets:
        return
    rows = []
    for c in clips:
        dest = os.path.join(a.out, "clips", c["name"] + ".jpg")
        sheet(c["file"], c["duration"], dest)
        rows.append(dest)
    for n in range(0, len(rows), 6):
        group = rows[n:n + 6]
        args = ["ffmpeg", "-v", "error", "-y"]
        for g in group:
            args += ["-i", g]
        args += ["-filter_complex", f"vstack=inputs={len(group)}" if len(group) > 1 else "null",
                 os.path.join(a.out, f"sheet-{n // 6 + 1:02d}.jpg")]
        subprocess.run(args, check=True)
    print(f"Contact sheets: {a.out}/sheet-*.jpg (rows follow the table above, 6 per sheet)")


if __name__ == "__main__":
    main()
