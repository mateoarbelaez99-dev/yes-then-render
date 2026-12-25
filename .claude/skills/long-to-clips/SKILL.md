---
name: long-to-clips
description: Cut, trim and resize recordings. Find the best moments in a long video, remove dead air, make vertical versions, sync two cameras. Trigger on "find the best moments", "cut this", "trim the silences", "make clips from this", "make it vertical".
---
# Long recording to clips

**Size first.** Over an hour, over about 5 GB, or living in Drive: use Colab so it never touches the laptop. Edit the
SETTINGS in `tools/colab/build_notebook.py`, run `python3 tools/colab/build_notebook.py OUT.ipynb`, and the user uploads that
to Colab. It transcribes, syncs two angles and cuts. Anything smaller, do it here.

1. `studio.py words` for the transcript, `studio.py sheet` to see it.
2. Pick moments with `prompts/clip-picker.md`. Show the list with the first line of each clip, and a separate list of
   anything private (names, numbers, prices, opinions about people). **Wait for their yes.**
3. Save `clips.csv` (`name,start,end`), then `studio.py cut IN clips.csv clips/`.
4. For each clip: `tighten` for dead air, then `vertical --x` with x set to where the face is on the sheet.
5. Captions and graphics: hand each clip to `talking-head-video`, one fresh session per clip.
6. Someone else in it? It stays private until they give a written OK.
