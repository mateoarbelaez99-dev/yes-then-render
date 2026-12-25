# Yes, Then Render: how to work here

A kit for making, fixing and cutting video. Assume the user isn't a coder: they describe the video, you run the tools.
Plain words, no jargon.

## Pick the recipe
| They say | Use |
|---|---|
| launch video, promo, "turn this site into a video" | skill `launch-video` |
| "make it move like this one", a reference video | skill `motion-remake` |
| a script to turn into a Short, "cut it on the word" | skill `short` |
| "here's my recording", someone talking to camera | skill `talking-head-video` |
| a clip for a post on X, LinkedIn or Instagram | skill `social-clip` |
| a long recording, "find the best moments", cut, trim, resize | skill `long-to-clips` |
| AI footage, an image, a voice, music, "which model" | skill `ai-footage`, and `models.md` |
| fast montage, map story, 3D film, explainer, hooks, a script | the matching file in `prompts/` |

For anything else in motion, use the HyperFrames skills if they're installed. If not, tell the user how to add them (README).

## Every job goes the same way
1. **Brief.** What it's for, where it goes, how long, which brand. Ask only what you can't work out.
2. **Folder.** `python3 tools/studio.py new <slug> --kind launch|clip|talking`
3. **Plan.** Show the shot list or cut list. Wait for their yes.
4. **Stills.** Show 3 to 5 frames. Wait for their yes. **No full render before this.**
5. **Render, then look** at frames of the finished file yourself before saying it's done.
6. **Sound last.** `studio.py finish`, then `studio.py check`.
7. **Hand over.** Finished file in the project's `final/`, plus a short README: time, what's on screen, what to check.

## Rules
- **Brand:** read `brands/<brand>/BRAND.md` first. Only `example` there? Offer to make theirs: copy the folder and take the
  colours, fonts and logo from their own site.
- **Words:** `voice.md`. Every number and claim must be true and sourced. Example screens are labelled as examples.
- **Never post, upload or send anything.** The user posts.
- **Money:** estimate first, say the price, one take, never retry a failed generation without reading the error. Ask
  before anything over $1.
- **AI-made footage:** only when the user asks for it. Label it where the platform requires.
- **People:** no real person's likeness or cloned voice without their OK. No children filmed without a
  parent's consent. Client footage needs the client's written OK before it's public.
- **References teach, they don't get copied.** Never hand over a recognisable copy of someone else's video.
- One fresh session per video. A long session triples the cost.

## Tools
`python3 tools/studio.py -h` lists them: sheet, words, tighten, cut, vertical, finish, check. You can't watch a video, so
use `sheet` to see it and `words` to hear it.
- Lint: `npx hyperframes lint public` (0 errors needed; the "subcomposition" warnings are normal)
- Stills: `npx hyperframes snapshot public --at 1.2,5.5` (saved under `public/.hyperframes/artifacts/snapshots/`)
- Render: `npx hyperframes render public -o raw.mp4 --fps 30`. On a Mac put `PRODUCER_BROWSER_GPU_MODE=hardware` in front.

## In the cloud
ffmpeg installs itself at the start. Footage is not in the repo, so ask how they want to get it in. `projects/` is ignored by
git. If the user asks for the finished file on a branch, add only that file with `git add -f`, and first check whether the
repo is public.
