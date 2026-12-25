---
name: short
description: Turn a script or a recording into a 25-30 second vertical Short with the cuts landing on the spoken word, B-roll and captions. Trigger on "make a Short", "Reel", "cut this on the word", "voice this and add B-roll".
---
# Short, cut on the word

1. **Script for the ear.** Short lines, one idea. Mark the trigger words where the picture changes. Run the voice pass in
   `voice.md`.
2. **Voice.** Best is their own take. Otherwise an ElevenLabs voice: estimate first, one take, tell them which voice.
3. **Word times.** `python3 tools/studio.py words <file>` (use `--model small` for Spanish). Fix misheard words, keep the
   times, and tell them what you changed.
4. **Cut list**: time, shot, what happens on which word. **Wait for their yes.**
5. **B-roll:** real screen recordings, licensed stock with releases, or an animated scene. No real children without
   consent. AI people only if they ask.
6. **Build** in HyperFrames at 1080x1920. Captions 3 words at a time with the active word marked, hard cuts on the trigger
   words, one 114% zoom on the key line, bottom 20% clear.
7. Snapshot every cut, fix overlaps, show them, render, `finish`, `check`.
