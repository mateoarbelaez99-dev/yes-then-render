---
name: launch-video
description: Make a launch or promo video from a website, a product or a short brief, in vertical, square or wide. Trigger on "launch video", "promo", "turn this site into a video", "30-second video for [business]".
---
# Launch video

1. **Get the facts.** Read the site: name, headline, 3 features, call to action, URL, colours, logo, real screenshots.
   Quote only what's there. No site? Ask for those things.
2. **Brand.** Use `brands/<brand>/`. For a new one, copy a brand folder and fill `brand.json` from the site's own colours
   and fonts. A client's brand needs the client's OK before the video is public.
3. **Pick the order.** The starter opens on the logo: good for an announcement. If the video has to sell, use the selling
   order in `prompts/launch-film.md` (result first) and build it from that prompt. Tell them which one you picked.
4. **Start.** `python3 tools/studio.py new <slug> --kind launch`, then fill in `brief.json`:
   - `mark` must be exactly one of the headline lines. Keep headline lines under 14 characters and titles under 18.
   - A feature takes `points` (up to 3 short ones) or `"image": "shot.png"` (saved in `assets/`). Prefer real screenshots.
   - `size`: 1080x1920, 1080x1080 or 1920x1080. Three features make 30 seconds.
5. **Show the plan** (the beats and the exact words) and wait for their yes.
6. `python3 build.py`, lint, then snapshot the four times it prints. Show them. Wait for their yes.
7. Render to `raw.mp4`, then `studio.py finish raw.mp4 final/<name>.mp4 --sfx sfx.json` (add `--music` if they have a track).
8. Check it with `studio.py check` and `sheet`. Run the critic in `prompts/critic.md` in a fresh session or a subagent.

If they want something bolder than the starter, use `prompts/launch-film.md` and keep the same two approvals.
