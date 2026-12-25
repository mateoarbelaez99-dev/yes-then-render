---
name: talking-head-video
description: Turn a clip of someone talking to camera into a branded video with a name card, cards on key moments, captions that follow the words and an end card. Trigger on "make a video from my recording", "add graphics to my video", "add captions".
---
# Talking-head video

1. `python3 tools/studio.py new <slug> --kind talking`. Copy the recording in as `source.mov` or `source.mp4`. Too much dead
   air? `tighten` it first. Filming it vertical? It works at any size.
2. Look and listen: `studio.py sheet` for gestures, then `studio.py words projects/<slug>/source.mov`. That writes
   `transcript.json` next to it.
3. Fill in `brief.json`: `fix` for misheard words (**tell them which ones you changed**), `key_words` to colour, `cards`
   (`at` and `for` in seconds, on the word they belong to), the end card. Titles short.
4. Show the list (time, what appears). Wait for their yes.
5. `python3 build.py`, lint, snapshot every card, look, fix, show them. Wait for their yes. Render to `raw.mp4`.
6. `studio.py finish raw.mp4 final/<name>.mp4 --sfx sfx.json`, then `check`.

**Going further** (edit `build.py`): make the logo rise out of a raised hand with `back.out(1.7)`; pop an app logo from 2.2x
on the word that names it; open chat bubbles as each task is spoken. Label example screens as examples. Keep badges that stick
out outside any `overflow:hidden` box, and move things with position and scale, not margins: the linter rejects margins.
