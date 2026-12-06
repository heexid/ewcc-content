#!/usr/bin/env python3
"""Turn a shot plan into beat-timed, slow-motion shot files and write them into the reel.

Usage:
  python3 workflow/build_shots.py workflow/shot-plan.json            # check the plan only
  python3 workflow/build_shots.py workflow/shot-plan.json --render   # make the shot files
  python3 workflow/build_shots.py workflow/shot-plan.json --render --apply   # and update index.html

The plan (see shot-plan.example.json) lists shots in capture order. For each shot:
  src      raw clip, e.g. "raw/IMG_6717.MOV"
  in       where the moment starts in the raw clip (seconds of real time)
  speed    1.0 = natural, 0.5 = half speed. Below 0.5 the frames are motion-interpolated.
  beats    how many music beats the shot holds (the last shot omits it and fills to the end)
  join     "dissolve" (default, 0.5 s crossfade centred on the beat) or "continue"
           (same raw clip, picks up exactly where the previous shot ended: an invisible cut)
  meaning  one line: why this shot is in the story. Required.

It refuses a plan that breaks the rules in DESIGN-SYSTEM.md: shots out of capture order,
shots shorter or longer than the plan's shot_len, a raw clip too short for its slot,
a missing meaning, or a speed outside the video type's range.
"""
import argparse, json, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

CLOSING = 7.7     # logo-closing.mp4, always played in full
HALF = 0.25       # half of the 0.5 s dissolve
SPEED = {         # DESIGN-SYSTEM.md §8
    "decor":     (0.5, 0.7, "every shot slow-mo, 0.5-0.7x"),
    "akad":      (0.5, 1.0, "slow-mo (0.5-0.7x) only on cinematic shots, the rest natural 1.0x"),
    "reception": (0.5, 1.0, "slow-mo (0.5-0.7x) only on cinematic shots, the rest natural 1.0x"),
}


def probe(path, entry):
    return subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", entry,
                                    "-of", "csv=p=0", path]).decode().strip()


def capture_time(path):
    t = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                 "format_tags=com.apple.quicktime.creationdate:format_tags=creation_time",
                                 "-of", "csv=p=0", path]).decode().strip()
    return t.split(",")[0] if t else os.path.basename(path)


def plan_timeline(p, beats):
    period, offset = beats["period"], beats["offset"]
    beat = lambda k: round((offset + period * k) * 30) / 30
    D = p["duration"]
    T = round(D - CLOSING, 3)
    end = round(T + 0.5, 3)
    shots, k = [], 0
    for i, s in enumerate(p["shots"]):
        cs = 0.0 if i == 0 else beat(k)
        last = i == len(p["shots"]) - 1
        if not last:
            k += s["beats"]
        ce = end if last else beat(k)
        shots.append(dict(s, n=i + 1, cs=cs, ce=ce, join=s.get("join", "dissolve")))
    for i, x in enumerate(shots):
        x["dis"] = i > 0 and x["join"] == "dissolve"
        nxt = shots[i + 1] if i + 1 < len(shots) else None
        x["s"] = round(x["cs"] - (HALF if x["dis"] else 0), 3)
        x["e"] = round(x["ce"] + (HALF if nxt and nxt["join"] == "dissolve" else 0), 3)
        if x["join"] == "continue":
            prev = shots[i - 1]
            x["in"] = prev["in"] + (prev["ce"] - prev["s"]) * prev["speed"]
        x["dur"] = round(x["e"] - x["s"], 3)
        x["src_start"] = max(0.0, x["in"] - (HALF * x["speed"] if x["dis"] else 0))
        x["src_need"] = x["src_start"] + x["dur"] * x["speed"]
        stem = os.path.splitext(os.path.basename(x["src"]))[0]
        x["file"] = f"sh_{x['n']:02d}_{stem}.mp4"
    return shots, T, end


def validate(p, shots, T):
    errors, warns = [], []
    lo, hi = p.get("shot_len", [3, 6])
    smin, smax, rule = SPEED.get(p.get("type", "reception"), SPEED["reception"])
    if T < 10:
        errors.append(f"duration {p['duration']} s leaves only {T:.1f} s of footage before the 7.7 s logo closing")
    prev_t = None
    for x in shots:
        tag = f"shot {x['n']} ({os.path.basename(x['src'])})"
        if not os.path.exists(x["src"]):
            errors.append(f"{tag}: {x['src']} not found"); continue
        if not x.get("meaning"):
            errors.append(f"{tag}: needs a 'meaning' (why it is in the story)")
        vis = x["ce"] - x["cs"]
        if not lo - 0.05 <= vis <= hi + 0.05:
            errors.append(f"{tag}: on screen {vis:.2f} s, outside {lo}-{hi} s; change its beats")
        if not smin <= x["speed"] <= smax and not (x["speed"] < smin and x.get("allow_slower")):
            errors.append(f"{tag}: speed {x['speed']} outside {p.get('type')} range ({rule})")
        have = float(probe(x["src"], "format=duration"))
        if x["src_need"] > have + 0.01:
            errors.append(f"{tag}: needs {x['src_need']:.2f} s of the raw clip, it has {have:.2f} s; "
                          f"start earlier, slow it down, or give it fewer beats")
        t = capture_time(x["src"])
        if prev_t and t < prev_t:
            errors.append(f"{tag}: filmed at {t}, before the shot ahead of it ({prev_t}); keep capture order")
        prev_t = t
    if p.get("type") in ("akad", "reception"):
        slow = sum(1 for x in shots if x["speed"] < 0.95)
        if slow == len(shots):
            warns.append("every shot is slow-mo: for akad/reception keep conversations, laughter and "
                         "interactions at 1.0x so the reel feels natural")
    return errors, warns


def render_shot(x, clips_dir):
    vf = f"setpts=PTS/{x['speed']},"
    vf += "minterpolate=fps=30:mi_mode=mci:mc_mode=aobmc:vsbmc=1" if x["speed"] < 0.5 else "fps=30"
    vf += ",scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p"
    dest = os.path.join(clips_dir, x["file"])
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{x['src_start']:.3f}",
                    "-t", f"{x['dur'] * x['speed'] + 0.1:.3f}", "-i", x["src"], "-vf", vf, "-an", "-r", "30",
                    "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-movflags", "+faststart", dest],
                   check=True)
    got = float(probe(dest, "format=duration"))
    return x["file"], got, got >= x["dur"]


def set_attr(html, el_id, attr, value):
    pat = re.compile(r'(<[a-z]+\b[^>]*\bid="%s"[^>]*>)' % re.escape(el_id), re.S)
    m = pat.search(html)
    if not m:
        sys.exit(f'index.html has no element id="{el_id}"')
    tag = re.sub(r'%s="[^"]*"' % attr, f'{attr}="{value}"', m.group(1))
    return html[:m.start()] + tag + html[m.end():]


def between(html, begin, end, body):
    a, b = html.find(begin), html.find(end)
    if a < 0 or b < 0:
        sys.exit(f"index.html is missing the {begin} / {end} markers (copy them from the template)")
    return html[:a + len(begin)] + "\n" + body + html[b:]


def apply(p, shots, T, end, project):
    idx = os.path.join(project, "index.html")
    html = open(idx).read()
    rows, tweens = [], []
    for x in shots:
        cid = f"c{x['n']:02d}"
        how = " · dissolve in" if x["dis"] else (" · continues the same take" if x["join"] == "continue" else "")
        speed = "natural speed" if x["speed"] >= 0.95 else f"{x['speed']}x slow-mo"
        rows.append(f'      <!-- {x["s"]:.3f}–{x["e"]:.3f} · {os.path.basename(x["src"])} · {x["meaning"]} ({speed}){how} -->\n'
                    f'      <video id="{cid}" class="clip footage" src="assets/clips/{x["file"]}" muted playsinline\n'
                    f'        data-start="{x["s"]:.3f}" data-duration="{x["dur"]:.3f}" data-media-start="0" '
                    f'data-track-index="{0 if x["n"] % 2 else 4}"></video>')
        if x["dis"]:
            tweens.append(f'      tl.fromTo("#{cid}", {{ opacity: 0 }}, {{ opacity: 1, duration: 0.5, ease: "sine.inOut" }}, {x["s"]:.3f});')
    html = between(html, "<!-- SHOTS:BEGIN -->", "      <!-- SHOTS:END -->", "\n".join(rows) + "\n")
    html = between(html, "// DISSOLVES:BEGIN", "      // DISSOLVES:END", "\n".join(tweens) + "\n")
    music = ""
    if p.get("music"):
        os.makedirs(os.path.join(project, "assets/audio"), exist_ok=True)
        stem = os.path.splitext(os.path.basename(p["music"]))[0]
        dest = f"assets/audio/{stem}.m4a"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", p["music"], "-vn", "-c:a", "aac", "-b:a", "256k",
                        os.path.join(project, dest)], check=True)
        music = (f'      <audio id="music" class="clip" src="{dest}"\n'
                 f'        data-start="0" data-duration="{end:.3f}" data-media-start="{p.get("music_start", 0)}" '
                 f'data-volume="1" data-fade-out="1" data-track-index="3"></audio>\n')
    html = between(html, "<!-- MUSIC:BEGIN -->", "      <!-- MUSIC:END -->", music)
    html = set_attr(html, "root", "data-duration", f"{p['duration']:g}")
    html = set_attr(html, "closing", "data-start", f"{T:g}")
    html = set_attr(html, "brand", "data-duration", f"{T:g}")
    html = re.sub(r"const T = [\d.]+;", f"const T = {T:g};", html)
    open(idx, "w").write(html)
    bpath = os.path.join(project, "compositions/brand.html")
    b = open(bpath).read()
    b = re.sub(r'(tl\.fromTo\("#brand-layer".*?\}, )[\d.]+(\);)', lambda m: f"{m.group(1)}{T - 0.4:g}{m.group(2)}", b, flags=re.S)
    b = re.sub(r"Scene slot = 0 → T \([\d.]+ s\)", f"Scene slot = 0 → T ({T:g} s)", b)
    open(bpath, "w").write(b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--render", action="store_true", help="make the shot files")
    ap.add_argument("--apply", action="store_true", help="write shots, music and timings into the project")
    a = ap.parse_args()
    p = json.load(open(a.plan))
    beats = json.load(open(p["beats"]))
    shots, T, end = plan_timeline(p, beats)
    errors, warns = validate(p, shots, T)

    print(f"type {p.get('type')} · duration {p['duration']} s · footage 0-{end:.2f} s · closing at T={T:.2f} s")
    for x in shots:
        vis = x["ce"] - x["cs"]
        speed = "1.0x" if x["speed"] >= 0.95 else f"{x['speed']}x"
        join = "continue" if x["join"] == "continue" else ("dissolve" if x["dis"] else "")
        print(f"{x['n']:>3} {os.path.basename(x['src']):<14} {x['cs']:6.2f}-{x['ce']:6.2f}  {vis:4.1f}s  {speed:>5}  "
              f"{join:<8}  {x['meaning']}")
    for w in warns:
        print("WARN ", w)
    if errors:
        for e in errors:
            print("ERROR", e)
        sys.exit(1)
    print("plan OK")
    if not a.render:
        return

    project = p["project"]
    clips_dir = os.path.join(project, "assets/clips")
    os.makedirs(clips_dir, exist_ok=True)
    for f in os.listdir(clips_dir):
        if f.startswith("sh_") and f.endswith(".mp4"):
            os.remove(os.path.join(clips_dir, f))
    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(lambda x: render_shot(x, clips_dir), shots))
    short = [r for r in results if not r[2]]
    for f, got, _ in short:
        print("SHORT", f, got)
    if short:
        sys.exit("Some shot files came out short: give those shots a slightly lower speed and run again.")
    print(f"{len(results)} shot files in {clips_dir}")
    json.dump({"T": T, "end": end, "shots": shots}, open(os.path.join(project, "timeline.json"), "w"), indent=1)

    if a.apply:
        apply(p, shots, T, end, project)
        print(f"updated {project}/index.html and compositions/brand.html (T = {T:g})")
        print("next: re-apply the grade (README step 7), then check, snapshot, preview")


if __name__ == "__main__":
    main()
