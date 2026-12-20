# Caught Red-Handed: The Guilty Cat

[![Competition](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)
[![Rank](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/joyrichh/makefun-u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/rank.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/leaderboard)
[![Reward](https://make.fun/badge/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/joyrichh/makefun-u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d/reward.svg)](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d)

Entry for the make.fun bounty [Caught Red-Handed: The Guilty Cat](https://make.fun/bounty/u-vinzsenzo-caught-red-handed-the-guilty-cat-c8f68b0d).

A dramatically guilty orange cat sits bolt upright beside a freshly
knocked-over red coffee mug, wearing a crooked halo and working very hard
to look innocent — while its raised paw is stained coffee-brown, a drip
falls from it, paw prints trail across the spill straight back to the
culprit, and its huge side-eye gives the whole game away.

## How it works

`main.py` is pure Python standard library (no Pillow, no network, no image
API). It renders the scene at 2x with hand-rolled rasterizers — scanline
polygon fills, rotated ellipses, capsule strokes, bezier curves and wobbled
puddle blobs — box-downsamples to 1024x1024 for anti-aliasing, and writes a
PNG with `zlib`/`struct`.

## Run

```sh
python3 main.py            # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=. python3 main.py   # writes ./entry.png instead
```

Output: one 1024x1024 PNG, well under 1 MiB.
