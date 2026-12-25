---
name: social-clip
description: Make a square motion clip for a social post that works with the sound off, with sound effects on every move. Trigger on "make the clip for this post", "motion video for this post", "turn this post into a video".
---
# Social clip

1. The post's words come first and must be approved. Only facts from the post go on screen, numbers exactly as the source writes
   them. Read the brand's `BRAND.md`.
2. **Plan.** One post: one 8 to 12 s clip. A thread: a hook clip (12 to 18 s), a push-in on each source page (6 to 7 s), and a
   last beat ending on the signature (6 to 8 s). Show it, wait for their yes.
3. `python3 tools/studio.py new <slug> --kind clip`, then edit `public/index.html`: change the words and the colours in `:root`
   and the SVG fills, keep the marker block (`.mk`) and the timing style.
4. **Source clips:** the real page as a paper card, slightly tilted. Slow push to the highlighted line, a small source label,
   an outline on the line, the big number counting up in the accent colour.
5. Lint, snapshot, look, show them, wait for their yes. Render at 1080x1080, 30 fps.
6. **Sound:** write `sfx.json` as `[["whoosh-short", 1.98, -15], ["pop", 5.75, -16]]` (sound, second, volume) with a sound on
   each move, then `studio.py finish`. Names are the files in `sound/sfx/`.
7. Look at 3 to 5 frames of the finished file. The user posts it.
