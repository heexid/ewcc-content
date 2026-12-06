#!/usr/bin/env bash
# Check a rendered reel before it is delivered.
# Usage: bash workflow/qc.sh output/wedding-highlight-reel.mp4 60
#   $1 the MP4, $2 the duration the person asked for (seconds)
set -euo pipefail
f="$1"; want="${2:-}"
[ -f "$f" ] || { echo "not found: $f"; exit 1; }

echo "== format"
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,r_frame_rate,channels -of compact "$f"
dur=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
if [ -n "$want" ]; then
  python3 -c "import sys; d=float('$dur'); w=float('$want'); print('duration OK' if abs(d-w)<0.05 else f'duration {d:.2f} s, asked for {w:g} s'); sys.exit(0 if abs(d-w)<0.05 else 1)"
fi
python3 -c "
d=open('$f','rb').read(65536)
m,x=d.find(b'moov'),d.find(b'mdat')
print('faststart OK (plays while it downloads)' if m!=-1 and (x==-1 or m<x) else 'moov at end: not faststart')"

# The logo closing (last 7.7 s) fades to black and silence on its own (about its last 1.7 s):
# that is the brand clip as designed, so the footage part (0 to T + 0.5) is checked on its own.
end=$(python3 -c "print(round(float('${want:-$dur}') - 7.2, 3))")
echo "== footage 0-${end} s: black frames, frozen frames, silence (no lines below = none found)"
ffmpeg -nostats -v info -t "$end" -i "$f" -vf "blackdetect=d=0.1:pix_th=0.05,freezedetect=n=0.001:d=1" \
  -af "silencedetect=n=-45dB:d=0.5" -f null - 2>&1 | grep -E "black_start|freeze_start|silence_start" || true
echo "== logo closing ${end}-end (its own fade to black in the last ~1.7 s is expected)"
ffmpeg -nostats -v info -ss "$end" -i "$f" -vf "blackdetect=d=0.1:pix_th=0.05" -f null - 2>&1 \
  | grep -oE "black_start:[0-9.]+ black_end:[0-9.]+" | sed "s/^/  /" || true

echo "== loudness (social target about -14 LUFS)"
ffmpeg -nostats -v info -i "$f" -af ebur128 -f null - 2>&1 | grep -E "^\s+I:" | tail -1
