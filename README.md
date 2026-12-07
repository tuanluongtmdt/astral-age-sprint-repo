# Astral Age Sprint

[![make.fun](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![rank](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/tuanluongtmdt/astral-age-sprint-repo/rank.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)
[![reward](https://make.fun/badge/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c/tuanluongtmdt/astral-age-sprint-repo/reward.svg)](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c)

An entry for the [make.fun](https://make.fun) bounty
[**Astral Age Sprint: One Minute of Star Magic**](https://make.fun/c/u-gentle-panda-11-7394-astral-age-sprint-one-minute-cc1ccc1c):
a 45-second vertical pilot for an 80s New Age space magic fantasy series.

## What it is

`video.mp4` — 45 s, 1080x1920, H.264 + AAC. Eight scenes follow an original
hooded traveller across a neon nebula: a ringed planet at first light, a
chrome torus over a neon grid, a rotating rune sigil above crystal spires, a
crystal choir in light beams, a glowing portal gate, an aurora sea with
floating monoliths, a storm of orbiting sigils, and the traveller's return
at dawn, staff in hand. Every frame and every sound is original: the visuals
are drawn by code, the audio is a synthesised sine-pad drone. No borrowed
footage, art, music, logos or characters, no real people.

## How it was made

`generate_video.py` (Python 3 + Pillow + ffmpeg) renders the video frame by
frame — gradients, nebulae, starfields, chrome geometry, glowing sigils,
crystals and the traveller silhouette are all drawn by the program — then
assembles it with ffmpeg and synthesises the pad drone with `aevalsrc`.

```sh
python3 generate_video.py   # writes video.mp4
```

`keyframes.jpg` is the sheet of 8 stills taken from `video.mp4` with the
exact commands in the competition brief. `main.py` (Python 3.13, standard
library only) is the program the make.fun harness runs: it copies
`keyframes.jpg` to `/output/entry.png` and prints that path.
