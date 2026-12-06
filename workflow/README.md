# WCC-ECC reel workflow

The step-by-step for every reel. **The rules live in [`design-system/DESIGN-SYSTEM.md`](../design-system/DESIGN-SYSTEM.md); read it first, every time.** This file is the order of work and the commands. Run everything from the project root. Scripts need `ffmpeg`, `python3` and `numpy`.

`$HF` below is the HyperFrames CLI launcher bundled with this project. Set it once, from the project root, before `cd reel`, then run every HyperFrames command as `node "$HF" <command>` (this form works in zsh and bash):

```bash
HF="$PWD/.claude/skills/hyperframes/scripts/plugin-cli.mjs"
```

| Script | Does |
|---|---|
| `inventory.py` | Lists raw clips in capture order, with contact sheets to review them |
| `peek.py` | Frames every 0.2–0.5 s across part of one clip, to find an exact moment |
| `analyze_reference.py` | Measures pace (cuts, shot length) and look (brightness, warmth) of the reference videos |
| `beats.py` | Measures the music's tempo and beat grid |
| `build_shots.py` | Checks a shot plan against the rules, makes the slow-mo shot files, writes them into the reel |
| `qc.sh` | Checks the rendered MP4: format, duration, black/frozen frames, silence, loudness |
| `shot-plan.example.json` | A real, finished plan (the 60 s decor reel) to copy from |

Outputs go to `workflow/out/` (safe to delete).

---

## 1. Ask first (DESIGN-SYSTEM.md §1)

Before touching footage, ask the person in one message and wait for the answers:

1. **Duration** of the final video, in seconds (includes the 7.7 s logo closing).
2. **Raw footage**: is it in `raw/`? If not, where?
3. **Music**: is it in `audio/`? If there are several tracks, which one?
4. **Type of video**: `decor`, `akad` or `reception`.

Confirm `references/` holds the reference reels for mood, pace and theme.

## 2. Read the references (§3)

```bash
python3 workflow/analyze_reference.py references/ --out workflow/out/reference
```

Read the printed pace and look, then open `workflow/out/reference/*.jpg` and write down the mood and theme in three words (for example *warm, solemn, intimate*). Use these for the shot length, the speed and the grade.

## 3. Review every raw clip (§6)

```bash
python3 workflow/inventory.py raw/ --out workflow/out/inventory
```

Read every `workflow/out/inventory/sheet-NN.jpg`. Rows are in capture order, matching the printed table. For each clip, note what happens and whether it passes §6 (meaningful, cheerful, happy, laughing, together, or part of the wedding). Look closer at any moment you want:

```bash
python3 workflow/peek.py raw/IMG_6768.MOV --from 2.8 --to 5.2 --step 0.2
```

## 4. Measure the music (§9)

```bash
python3 workflow/beats.py audio/<track> --out workflow/out/beats.json
```

## 5. Write the shot plan (§6–§10)

Copy `shot-plan.example.json` to `workflow/shot-plan.json` and fill it in:

- `project`: the reel folder (step 6). `type`, `duration`, `music`, `beats`, and `shot_len` (default `[3, 6]`).
- One entry per shot, **in capture order**:
  - `src`: the raw clip.
  - `in`: where the moment starts.
  - `speed`: §8.
  - `beats`: how long the shot holds. The last shot fills to the end.
  - `join`: `continue` when the next shot is the same take carried on; otherwise leave it out, and the cut is a dissolve.
  - `meaning`: one line on why the shot is in the story.

Check it (this makes no files):

```bash
python3 workflow/build_shots.py workflow/shot-plan.json
```

Fix every `ERROR`:
- **Out of order:** a shot was filmed before the shot ahead of it.
- **Wrong length:** a shot is outside `shot_len`. Change its `beats`.
- **Not enough raw footage:** start the shot earlier, slow it down, or give it fewer beats.
- **Speed outside the type's range:** change the speed. For a shot whose raw clip is too short for its slot, `"allow_slower": true` lets it go below 0.5×; it is motion-interpolated.
- **Missing meaning:** add one.

Show the person the printed shot list (time, speed, meaning per shot) before rendering anything long.

## 6. Make the reel project

First reel only:

```bash
cp -R design-system/hyperframes-template reel
```

`index.html` has `SHOTS`, `MUSIC` and `DISSOLVES` markers. Don't edit between them by hand.

## 7. Build, grade, check

```bash
python3 workflow/build_shots.py workflow/shot-plan.json --render --apply
cd reel
node "$HF" media-treatment --selector '.footage' --grading '<grade from §11>' --apply
node "$HF" check --json
```

`--apply` writes the shots, the dissolves, the music bed, the root duration and `T` (the closing start, the brand-host length and the brand fade time). Every `--apply` rewrites the shot tags, so **run the grade again after every build**. Fix every `check` error.

## 8. Look before rendering (§15)

```bash
node "$HF" snapshot --at <mid-point of every shot>,<every dissolve beat>,<T-0.2>,<T+0.25>,<T+3> --no-end -o ../workflow/out/snap
```

Read every contact sheet. Each shot should match its `meaning`. There should be no hands, phones or covered faces in frame, and nothing out of order. The dissolves should blend, and the brand overlays should be gone by `T`. Fix the plan and repeat steps 5–8 until it is clean.

## 9. Preview, render, QC

```bash
node "$HF" preview --background          # give the person the link
node "$HF" render --format mp4 --crf 18 -o ../output/<name>.mp4
cd .. && bash workflow/qc.sh output/<name>.mp4 <duration>
```

Render only after the person approves the preview, or when they ask for the file. Deliver the MP4 with a short summary:
- the music
- the creative direction (mood words, type, speed rule)
- the shot list with each shot's meaning
- which clips were left out, and why
