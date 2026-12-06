---
name: wcc-ecc
description: Design system for WCC-ECC wedding reels in the Decor.Bydar format, a 9:16 MP4 for Instagram Reels and TikTok made with HyperFrames. The source of truth for every reel. Read it in full before any edit, then follow workflow/README.md.
---

# WCC-ECC Wedding Reel: Design System

Every reel follows this document. Read it in full at the start of every reel, before looking at footage, and follow [`workflow/README.md`](../workflow/README.md) for the order of work and the commands. When the person's request differs from a rule here, the request wins for that reel. Say which rule you are setting aside.

Built and rendered with **HyperFrames** (`/hyperframes`). Its contract and work loop apply. This file adds the WCC-ECC format on top.

---

## 1. Ask first

Before editing, ask the person all four questions in one message, and wait for the answers:

| # | Question | Default if they say "as usual" |
|---|---|---|
| 1 | **How long should the final video be?** | 60 s |
| 2 | **Is the raw footage in `raw/`?** If not, where? | `raw/` |
| 3 | **Is the music in `audio/`?** If there are several tracks, which one? | the only track in `audio/` |
| 4 | **What type of video is it: decor, akad or reception?** | none: always ask |

- The duration is the whole file, including the 7.7 s logo closing. Footage runs from 0 to `D − 7.2` s.
- If `raw/` or `audio/` is empty, say so and ask. **Never** take raw footage from `references/`: that folder is for mood, not material, unless the person says to use it.
- The type sets the speed rule in §8.

---

## 2. Folders

| Folder | Holds | Rule |
|---|---|---|
| `raw/` | Raw footage for this reel (iPhone `.MOV`, usually 4K 60 fps) | Read-only. Never edit or move it. |
| `audio/` | Music | Read-only. Use only what is here. No outside music unless the person approves it. |
| `references/` | Reference reels showing the mood, pace and theme to match | Study only (§3) |
| `assets/` | Original brand files (`header.PNG`, `footer.JPG`, `logo-closing.MP4`) | Untouched originals |
| `design-system/` | This file, `assets/` (processed brand PNGs), `frames/` (guides), `hyperframes-template/` | The template every reel starts from |
| `workflow/` | Step-by-step guide and scripts | Run from the project root |
| `reel/` | The HyperFrames project being edited | Made from the template |
| `output/` | Delivered MP4 and its editing summary | |

---

## 3. Read the references: mood, pace, theme

Before choosing a single shot, study `references/`:

1. Run `workflow/analyze_reference.py references/`. It gives:
   - **Pace:** number of cuts and average shot length.
   - **Look:** brightness, and warmth (above 0 = warm).
2. Open the contact sheets and name the **mood** and **theme** in three words, for example *warm, solemn, intimate* or *bright, festive, playful*.
3. Use them:
   - **Pace** sets `shot_len` in the plan.
   - **Mood** sets the speed (§8), the transitions (§10) and the grade (§11).
   - **Theme** decides which moments are the story's high points (§6).

If the references' pace differs clearly from the §7 default, show the person both numbers and use the one they choose. If `references/` holds only raw takes (no cuts), use the §7 defaults.

---

## 4. Brand assets

| Role | File in the template | Size | Rule |
|---|---|---|---|
| Header logo | `assets/brand/header-logo.png` | 1060×376, RGBA | Cropped from `assets/header.PNG`. Never recolour or redraw it. |
| Footer contact | `assets/brand/footer-contact.png` | 1480×110, RGBA | Black text and icons on a fully transparent background. **No container, plate or box behind it.** |
| Closing logo | `assets/brand/logo-closing.mp4` | 480×848, 30 fps, 7.7 s, has audio | Copied from `assets/logo-closing.MP4`. Always play it in full, never trim it. |

The originals in the repo's `assets/` folder stay untouched. Masters of the processed PNGs live in `design-system/assets/`.

---

## 5. Canvas and output

| Property | Value |
|---|---|
| Canvas | **1080 × 1920** (`data-width="1080" data-height="1920"` on the root and every scene) |
| Frame rate | **30 fps**, matching the closing clip |
| Output | MP4, H.264 + AAC, faststart, from the HyperFrames render with `--crf 18` |
| Footage | Fills the frame: 1080×1920, no letterbox or pillarbox |
| Duration | Exactly what the person asked for (§1) |
| Frame 0 | The hook: the couple or the décor. Never black, never the logo. |
| Loudness | About −14 LUFS (social target) |

---

## 6. Choosing scenes: only moments that mean something

Read every raw clip in full before choosing (the `inventory.py` contact sheets, and `peek.py` for exact moments).

**A shot goes in only if it is clearly one of these:**
- **Meaningful:** a vow, a blessing, a hand on the heart, a speech, a parent's embrace, the couple's first moment on stage.
- **Cheerful or happy:** smiles, waving, celebration.
- **Laughter:** guests, children or the couple laughing.
- **Together:** the couple side by side or hand in hand, family photos, the couple with guests or children.
- **Part of the wedding:** the entrance, the akad, the pelaminan, the décor, the bouquet or flower toss, gifts, traditions.

**Leave a shot out when it has any of these:**
- The couple seen only from behind for most of the shot.
- A guest's hand, phone or head blocking the frame, or a covered face.
- Off-story moments: an empty room, the buffet, people waiting, a setting that doesn't match the scenes around it.
- A repeat of a moment already in the reel.
- Blur, shake or exposure you can't fix.

Every shot in the plan carries a one-line **meaning**: why it is in the story. If you can't write one, the shot doesn't belong. List the clips left out, and why, in the summary.

---

## 7. Story order and pacing

- **Capture order, always.** Shots play in the order they were filmed: each clip's capture time (`com.apple.quicktime.creationdate`), not its file name. `inventory.py` sorts by it and `build_shots.py` refuses a plan out of order.
- The story follows the day: arrival → the ceremony or pelaminan → blessings and family → celebration and joy → a closing portrait. Skip any chapter the footage doesn't have. Don't invent one.
- **Shot length: 3–6 s on screen** by default (`shot_len: [3, 6]`), unless the references set another pace (§3). Give a key moment (the toss, the blessing, the entrance) a longer hold, up to 6 s.
- Two shots from one take can follow each other only as a continuous take (`"join": "continue"`).
- **End** on a portrait of the couple, then the logo closing.

---

## 8. Speed by video type

Make slow motion from the **60 fps raw** with frame retiming (`build_shots.py` does this). Never use `data-playback-rate` on 30 fps footage: it stutters.

| Type | Speed rule |
|---|---|
| **decor** | **Every shot in slow motion, but not too slow:** 0.5–0.7× (0.6× default). Below 0.5× only when a raw clip is too short for its slot: set `"allow_slower": true`, and the frames are motion-interpolated. |
| **akad** and **reception** | **Slow motion only on cinematic shots**, 0.5–0.7×: walks and entrances, the bride's train, the flower toss, portraits, décor details. Everything else stays at **natural 1.0×**: conversations, speeches, laughter, hugs, guests interacting. The reel should feel natural, not floaty. |

When unsure, ask one question: "would this look beautiful slowed down, or would it look odd?" Talking and laughing look odd slowed down.

---

## 9. Music and beat

- Use the music from `audio/` (§1). Measure it with `workflow/beats.py`, which gives tempo, beat grid and a bar every 4 beats.
- **Every cut and dissolve lands on a beat.** Shot lengths are whole numbers of beats. Change the chapter on a bar, ideally where the music's energy shifts (see the `energy` list in `beats.json`).
- The music plays from 0 s and fades out over 1 s, ending at `T + 0.5`. The logo closing's own sting takes over.
- **Footage audio is muted** by default: venue speakers and chatter clash with the song. Keep a clip's own sound only when it adds something (a vow, a laugh, a cheer) and doesn't fight the music. Then use `data-has-audio="true"` at a low volume.

---

## 10. Transitions

- **Every cut is a seamless 0.5 s dissolve, centred on the beat.** No hard jumps between different shots.
- Shots from one take join with `"join": "continue"`: the next shot picks up exactly where the previous one ended, so the cut is invisible.
- No flashy transitions, wipes, zooms, glitches, stickers or other effects.
- The last shot dissolves into the logo closing over 0.5 s at `T` (§13).

---

## 11. Look and audio

- One grade on every shot, applied with `media-treatment` on `.footage`. Never use CSS filters. The default for a warm, solemn (*hikmat*) mood:

  ```json
  {"preset":"skin-soft","intensity":0.6,"adjust":{"contrast":0.06,"saturation":-0.06,"temperature":0.06},"details":{"vignette":0.28}}
  ```

  - **Brighter, festive references:** lower the vignette to 0.1 and keep saturation at 0.
  - **Always:** natural skin. No heavy filters, no strong LUTs.
- Re-apply the grade after every `build_shots.py --apply`, which rewrites the shot tags.
- No titles or captions unless the person asks. If they do, follow §16: white with a soft shadow, at most two lines, at least 28 px, inside the text-safe zone.

---

## 12. Layout

![Safe-zone guide](frames/frame-01-safe-zone-guide.png)

### 12.1 Brand overlays ignore the safe zone

The header and footer are **pinned to the frame edges** on purpose. In the apps they sit under the top bar and under the caption and nav bar. In the downloaded MP4, and when a viewer hides the app interface, they show in full.

| Element | Width | Position (px) | CSS in `compositions/brand.html` |
|---|---|---|---|
| Header | 520 (height ≈ 184) | Top centre, 40 from the top: x 280–800, y 40–224 | `left: 280px; top: 40px; width: 520px` |
| Footer | 800 (height ≈ 60) | Bottom centre, 40 from the bottom: x 140–940, y 1820–1880 | `left: 140px; bottom: 40px; width: 800px` |

Their wrapper `#brand-layer` carries `data-layout-ignore` so `hyperframes check` does not report them as outside the safe zone.

### 12.2 Everything else stays in the safe zone

| Zone | Pixels | Covered by |
|---|---|---|
| Top UI | y 0–250 | IG "Reels" bar, TikTok tabs and search |
| Bottom UI | last 480 px (y 1440–1920) | Username, caption, audio, nav bar |
| Right actions | x 940–1080, about y 860–1440 | Like, comment, share, save |

- **Footage framing:** keep faces inside x 60–940, y 250–1440.
- **Text** must pass HyperFrames' stricter `outside_safe_zone` check, roughly x 120–888 and y 288–1248. Never put `data-layout-ignore` on text.
- Nothing may overlap the header box or the footer box.

---

## 13. Timeline

`D` is the duration asked for, and `T = D − 7.7` is the moment the closing starts. `build_shots.py --apply` writes every value in this table.

```
time ─►        T-0.4s          T            T+0.5s                    T+7.7 = D
FOOTAGE      ██████████████████████████████████▓▓▓▓▓░░
BRAND LAYER  ██████████████████▓▓▓▓░           (gone)
LOGO-CLOSING                   ░░▓▓▓▓█████████████████████████████████████
MUSIC        ██████████████▓▓▓▓▓▓▓▓░░          (gone)
STING AUDIO                    ███████████████████████████████████████████
```

| Element | Setting |
|---|---|
| Last footage shot | Ends at `T + 0.5` |
| Music `<audio id="music">` | `data-start="0"`, `data-duration` = `T + 0.5`, `data-fade-out="1"` |
| Brand scene host `#brand` | `data-start="0"`, `data-duration` = `T` |
| Brand fade | In `brand.html`: `#brand-layer` opacity 1 → 0, 0.4 s, at `T − 0.4` |
| Closing `<video id="closing">` | `data-start` = `T`, `data-duration="7.7"`, `data-has-audio="true"` |
| Dissolve into the closing | `#closing` opacity 0 → 1, 0.5 s, at `T` |
| Root `data-duration` | `D` |

No captions, stickers or overlays on the closing logo.

| Main | Overlays fading (T−0.2) | Dissolve (T+0.25) | Closing logo |
|---|---|---|---|
| ![](frames/frame-02-main.png) | ![](frames/frame-03-overlay-fade.png) | ![](frames/frame-04-crossfade.png) | ![](frames/frame-05-closing-logo.png) |

---

## 14. Project structure

```
reel/                            ← copied from design-system/hyperframes-template/
├── index.html                   ← root: SHOTS, MUSIC and DISSOLVES markers, closing, brand host
├── compositions/brand.html      ← header + footer and their fade-out
├── timeline.json                ← written by build_shots.py: every shot's timing
└── assets/
    ├── brand/                   ← header-logo.png, footer-contact.png, logo-closing.mp4
    ├── clips/                   ← sh_NN_<clip>.mp4, made by build_shots.py
    └── audio/                   ← the music, converted to .m4a
```

- **Lanes** (`data-track-index`): footage on 0 and 4, alternating so dissolves can overlap · 1 closing · 2 brand host · 3 music.
- **Paint order** (`z-index`): footage 1 · closing 2 · brand 3.

---

## 15. QA checklist

Before delivery, look at a snapshot of every shot and every dissolve, then run `workflow/qc.sh`.

- [ ] Duration exactly as asked, 1080×1920, 30 fps, H.264 + AAC, faststart
- [ ] `hyperframes check` shows 0 errors
- [ ] Shots in capture order. Every shot is one of the §6 kinds and has a meaning.
- [ ] No hands, phones or covered faces in frame. No couple-from-behind shots.
- [ ] Speed follows §8 for the video type
- [ ] Every shot 3–6 s on screen (or the agreed `shot_len`)
- [ ] Every cut is on the beat and is a seamless dissolve or a continuous take. No hard jumps.
- [ ] One grade on every shot, with natural skin
- [ ] Header centred 40 px from the top, footer centred 40 px from the bottom with no box behind it
- [ ] Header and footer fade out together over 0.4 s and are gone at `T`
- [ ] 0.5 s dissolve into the closing, which plays its full 7.7 s with its sting audible
- [ ] Music fades out. No black or frozen frames, no silent gaps. Loudness about −14 LUFS.

---

## 16. Brand tokens

| Token | Hex | Use |
|---|---|---|
| `brand.blue` | `#389FE4` | Wordmark. Accent for on-screen titles. |
| `brand.rose` | `#E23E7E` | Rose and "Wedding Organizer". Highlight words. |
| `ink` | `#000000` | Footer contact text |

On-screen text is white with a soft shadow, at most two lines, and at least 28 px.

---

## Appendix: CapCut (manual edit)

When editing by hand in CapCut instead of HyperFrames, use the same numbers:

1. Canvas 9:16, 1080p, 30 fps. Footage set to *Fill*.
2. Header `header-logo.png`: width 520 px, centred, 40 px from the top (828 px above canvas centre).
3. Footer `footer-contact.png`: width 800 px, centred, 40 px from the bottom (890 px below canvas centre).
4. Speed by type (§8). Use *Smooth slow-mo* for anything below 0.5×.
5. A 0.5 s **Dissolve** on every cut, centred on the beat.
6. On both overlays, add **Out → Fade out**, 0.4 s, ending where the closing starts.
7. Append `logo-closing.MP4` with a 0.5 s **Dissolve**. Fade the music out over 1 s, ending 0.5 s into the closing.
8. Export at 1080p · 30 fps · MP4 · higher bitrate.
