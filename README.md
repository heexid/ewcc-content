# WCC-ECC Content

This repo turns raw wedding footage into short vertical reels (9:16, 1080×1920, 30 fps MP4) for Instagram Reels and TikTok, in the WCC-ECC / Decor.Bydar format. It covers three kinds of reel: **decor**, **akad** and **reception**.

Each reel is built and rendered with [HyperFrames](https://hyperframes.heygen.com), which turns HTML into video. A set of Python scripts handles the footage work: putting clips in capture order, finding the music's beat, making slow-motion shots and checking the final file. Claude Code can run the whole process through the bundled `wcc-ecc` skill.

## What's in the repo

| Folder | Holds |
|---|---|
| `raw/` | Raw footage for the current reel (iPhone `.MOV`, usually 4K 60 fps). Read-only. |
| `audio/` | The music track for the reel. Read-only. |
| `references/` | Finished reels to match for mood, pace and theme. Study only, never used as footage. |
| `assets/` | Original brand files: `header.PNG`, `footer.JPG`, `logo-closing.MP4`. Don't edit these. |
| `design-system/` | The rules ([`DESIGN-SYSTEM.md`](design-system/DESIGN-SYSTEM.md)), processed brand PNGs, layout guide frames, and `hyperframes-template/`, which every reel starts from. |
| `workflow/` | The step-by-step guide ([`workflow/README.md`](workflow/README.md)) and the scripts. |
| `output/` | Finished MP4s. |
| `.claude/skills/` | Claude Code skills: `wcc-ecc` plus the HyperFrames skills it uses (`hyperframes`, `hyperframes-cli`, `hyperframes-registry`, `media-use`). |

Two folders are created while you work:
- `reel/` is the HyperFrames project for the current reel, copied from the template.
- `workflow/out/` holds working files such as contact sheets and the beat grid. You can delete it.

## Requirements

- `ffmpeg` and `ffprobe`
- `python3` with `numpy`
- Node.js. HyperFrames runs through `npx`, or through the launcher bundled in `.claude/skills/hyperframes/`.
- Claude Code, if you want it to do the editing (optional)

On macOS:

```bash
brew install ffmpeg node
pip3 install numpy
```

## How to use

### Option A: with Claude Code (recommended)

1. Put the raw clips in `raw/` and the music in `audio/`. Put any reference reels in `references/`.
2. Open Claude Code in this folder and ask for a reel, for example *"Make a 60 s decor reel"*, or run `/wcc-ecc`.
3. Claude reads the design system and asks four questions: the duration, where the footage is, which music track, and the type (decor, akad or reception).
4. It studies the references, reviews every clip, writes a shot plan and shows it to you. It then builds the reel and gives you a preview link.
5. Once you approve the preview, it renders the MP4 to `output/`. It also gives you a summary of the music, the creative direction, each shot and why it's there, and the clips it left out.

### Option B: by hand

Follow [`workflow/README.md`](workflow/README.md) step by step. In short, from the project root:

```bash
HF="$PWD/.claude/skills/hyperframes/scripts/plugin-cli.mjs"

python3 workflow/analyze_reference.py references/ --out workflow/out/reference   # mood and pace
python3 workflow/inventory.py raw/ --out workflow/out/inventory                  # clips in capture order
python3 workflow/beats.py audio/<track> --out workflow/out/beats.json            # beat grid

cp workflow/shot-plan.example.json workflow/shot-plan.json                       # then edit it
python3 workflow/build_shots.py workflow/shot-plan.json                          # check the plan

cp -R design-system/hyperframes-template reel                                     # first reel only
python3 workflow/build_shots.py workflow/shot-plan.json --render --apply         # build into reel/

cd reel
node "$HF" media-treatment --selector '.footage' --grading '<grade>' --apply     # re-run after every --apply
node "$HF" check --json
node "$HF" preview --background
node "$HF" render --format mp4 --crf 18 -o ../output/<name>.mp4
cd .. && bash workflow/qc.sh output/<name>.mp4 <duration>
```

To edit in CapCut instead, see the appendix of [`DESIGN-SYSTEM.md`](design-system/DESIGN-SYSTEM.md).

## Key rules

The full rules are in [`design-system/DESIGN-SYSTEM.md`](design-system/DESIGN-SYSTEM.md). Read it before every reel. The main points:

- **Shots:** only meaningful or joyful moments, in the order they were filmed, each 3–6 s on screen.
- **Speed:** a decor reel is slow motion throughout (0.5–0.7×). In akad and reception reels, only cinematic shots are slowed; everything else plays at natural speed.
- **Cuts:** every cut lands on the music beat and is a 0.5 s dissolve. There are no flashy transitions.
- **Brand:** the header logo sits at the top and the contact footer at the bottom. Both fade out before the 7.7 s logo closing, which always plays in full.
- **Output:** the reel is exactly the requested duration, about −14 LUFS, and passes `hyperframes check` and `qc.sh`.

## Workflow scripts

| Script | Does |
|---|---|
| `analyze_reference.py` | Measures the pace and look of the reference reels |
| `inventory.py` | Lists raw clips in capture order and makes contact sheets |
| `peek.py` | Pulls frames from part of one clip so you can find an exact moment |
| `beats.py` | Measures the music's tempo and beat grid |
| `build_shots.py` | Checks a shot plan against the rules, makes the slow-motion shots and writes them into `reel/` |
| `qc.sh` | Checks the final MP4's format, duration, black or frozen frames, silence and loudness |
