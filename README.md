# Yes, Then Render

**Tell Claude the video you want. Approve the stills. Then it renders.**

A starter kit for making launch videos, Shorts, talking-head clips and motion graphics with Claude Code. The video is
drawn in code with [HyperFrames](https://github.com/heygen-com/hyperframes), so the text is sharp, the brand is exact and
every change is one sentence. You don't need to be a developer.

![Demo](examples/demo.gif)

*Made from [one small file](starters/launch-video/brief.json). [Full video with sound](examples/demo.mp4).*

## Why the name
Rendering first and fixing later wastes time and money. Here Claude has to show you the plan, then a few still frames, and wait
for your yes.

## Start
You need [Claude Code](https://code.claude.com), Node 22+, Python 3 and ffmpeg.

```bash
git clone https://github.com/mateoarbelaez99-dev/yes-then-render.git
cd yes-then-render
bash tools/setup.sh
claude
```

For the extra motion skills, install HyperFrames' own plugin too:
`claude plugin marketplace add heygen-com/hyperframes`, then `claude plugin install hyperframes@hyperframes`.

Then just talk:
- "Make a 30-second vertical launch video for mysite.com."
- "Make a brand folder from my website."
- "Here's my recording. Cut the dead air and add captions."
- "Find the 5 best moments in this video."
- "Which model should I use for a product shot, and what will it cost?"
- "Too slow. Land the zoom on the word."

No Claude Code? The [prompts](prompts/) work pasted into any chat.

## What's inside
| | |
|---|---|
| [`.claude/skills/`](.claude/skills) | Seven recipes: launch video, talking head, social clip, Short, long recording to clips, learn from a reference, AI footage |
| [`prompts/`](prompts/) | 11 prompts to copy |
| [`starters/`](starters/) | Three videos that already work: change the words and go |
| [`brands/example/`](brands/example/) | One small file holds your colours, fonts and rules. Copy it |
| [`craft.md`](craft.md) | What makes a video look expensive, with numbers |
| [`models.md`](models.md) | Which AI model for which job, with real quotes |
| [`tools/studio.py`](tools/studio.py) | Cut, trim silence, resize, transcribe, mix sound, contact sheets |
| [`tools/colab/`](tools/colab/) | Transcribe, sync and cut huge files on Google Colab |
| [`library.md`](library.md) | Good repos, prompt libraries and free assets |

## What's tested and what isn't
| Part | State (25 Dec 2026, on a Mac) |
|---|---|
| Launch video | Rendered in vertical. Square and wide checked as stills |
| Social clip | Checked as stills here. An earlier version rendered 18 finished clips |
| Talking head | Built and checked as stills, wide and vertical |
| Cut, silence, resize, transcript, sound | Tested on real and sample footage |
| Colab notebook | An earlier version cut a real hour-long recording. This copy hasn't been run yet |
| Short, reference, AI footage recipes; montage, map and 3D prompts | Written down, not proven. Tell me how they go |
| Linux, Windows, Claude Code on the web | Not tested |

## Good to know
- In a Claude Code cloud session, a startup hook runs `tools/setup.sh`, which installs ffmpeg. On your own computer it does nothing.
- Setup downloads GSAP from npm and sound effects from the HyperFrames repo. They have their own licences, so they aren't
  stored here: see [THIRD-PARTY.md](THIRD-PARTY.md).
- `projects/` is ignored by git, so your footage doesn't get uploaded by accident.
- Only use footage, music and faces you have permission to use. References teach; they don't get copied.

## Licence
[MIT](LICENSE) for the code, prompts and docs. Use it, change it, sell the videos you make with it.
Made by Mateo ([@_MateoArb](https://x.com/_MateoArb)) with Claude Code. If something breaks, open an issue.
