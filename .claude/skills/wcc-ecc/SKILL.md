---
name: wcc-ecc
description: Edit WCC-ECC wedding footage (decor, akad or reception) into a 9:16 MP4 for Instagram Reels and TikTok with HyperFrames, in the Decor.Bydar format. Always works from the project's design-system/DESIGN-SYSTEM.md. Asks the duration, footage and music folders and the video type, studies the reference reels for mood and pace, keeps only meaningful and joyful moments in capture order, cuts on the music beat with seamless dissolves, and uses slow motion by video type. Use for any wedding, akad, reception, engagement or decor reel, or when asked for the WCC-ECC or Decor.Bydar video format.
---

# WCC-ECC wedding reel

This skill makes one vertical MP4 for Instagram Reels and TikTok, built and rendered with **HyperFrames**. Load `/hyperframes` first. Its contract applies.

## Always start from the design system

**Every time this skill runs, read the project's `design-system/DESIGN-SYSTEM.md` in full before anything else, and follow it.** It is the source of truth: questions to ask, folders, scene rules, speed by video type, beat sync, transitions, grade, brand layout, timeline and QA. Then follow `workflow/README.md` step by step. It holds the order of work and the commands.

This skill lives in the project at `.claude/skills/wcc-ecc/`, next to the folders it needs: `design-system/`, `workflow/`, `raw/`, `audio/`, `references/`, `assets/` and `output/` at the project root. The HyperFrames skills it relies on are bundled beside it in `.claude/skills/` (`hyperframes`, `hyperframes-cli`, `media-use`, `hyperframes-registry`). Point at its launcher once, from the project root, and run every HyperFrames command as `node "$HF" <command>`:

```bash
HF="$PWD/.claude/skills/hyperframes/scripts/plugin-cli.mjs"
```

## The rules in short (details in DESIGN-SYSTEM.md)

1. **Design system first:** every reel starts by reading `DESIGN-SYSTEM.md`.
2. **Ask before editing (§1)**, in one message, and wait:
   - the video's **duration**
   - whether the raw footage is in **`raw/`**
   - whether the music is in **`audio/`**
   - the **type**: decor, akad or reception
3. **Read `references/` (§3)** for the mood, pace and theme. Never use it as raw footage unless told to.
4. **Choose scenes (§6)** only when they are meaningful, cheerful, happy, laughing, together, or part of the wedding. Each shot carries a one-line meaning.
5. **Capture order (§7):** shots play in the order they were filmed, each 3–6 s on screen.
6. **Speed by type (§8):**
   - **decor:** every shot in slow motion, but not too slow (0.5–0.7×).
   - **akad and reception:** slow motion only on cinematic shots. Everything else stays at natural speed.
7. **Music beat (§9):** every cut lands on the beat.
8. **Transitions (§10):** every cut is a seamless 0.5 s dissolve, or a continuous take.

## Tools in `workflow/`

| Step | Command |
|---|---|
| References | `python3 workflow/analyze_reference.py references/` |
| Raw clips in capture order, with contact sheets | `python3 workflow/inventory.py raw/` |
| Find an exact moment | `python3 workflow/peek.py raw/<clip> --from A --to B --step 0.2` |
| Beat grid | `python3 workflow/beats.py audio/<track>` |
| Check a plan, then build the shots into the reel | `python3 workflow/build_shots.py workflow/shot-plan.json [--render --apply]` |
| Final file check | `bash workflow/qc.sh output/<file>.mp4 <duration>` |

`build_shots.py` refuses a plan that breaks the rules: wrong order, shots outside 3–6 s, the wrong speed for the type, a raw clip too short, or a missing meaning. `--apply` writes the shots, dissolves, music and closing timings into `reel/index.html` and `compositions/brand.html`. Re-apply the grade after every `--apply`.

## Delivery

Before rendering, give the person the HyperFrames preview link (`preview --background`). Render after they approve it or ask for the file. Run `qc.sh`, then deliver the MP4 to `output/` with a short summary:
- the music
- the creative direction
- every shot with its meaning
- the clips left out, and why
