# Which model for which job

Checked 25 Dec 2026 through the ElevenLabs connector: one login that reaches most of the big models. Names are the ones it uses.
This list goes stale fast. Before a paid job, Claude checks the current list and price.

**Claude directs, the other models are the camera.** Claude writes the script, the shots and the code, checks the frames
and edits. It doesn't generate footage. Most of your videos need no video model at all: type, screens and motion are
drawn in code, look sharper, cost nothing extra and stay editable.

## Start here
| Job | Use | Why |
|---|---|---|
| Launch video, titles, captions, logos, data | Code (HyperFrames) | Exact text and brand, editable |
| Realistic shot | `bytedance-seedance-v2.5` | Best all-round: motion, hands, liquids; up to 30 s, up to 10 references |
| Someone speaking, sound included | `veo-3.1-generate-001` | Speech and sound made with the picture |
| Cheap test before the real one | `ltx-v2-fast` | About a tenth of the price |
| Change a video you already have | `runway-aleph2`, `bytedance-seedance-v2.5-edit` | Edits by description |
| Make a shot longer | `bytedance-seedance-v2.5-extend` | Continues from the last frame |
| Video that follows a song or voice | `ltx-audio-to-video`, or Seedance with an audio reference | Moves to the sound |
| Lip-sync a video to new audio | `eleven_lipsync_v1`, then `sync-lipsync-v3` | |
| Talking presenter from one photo | `creatify-aurora`, `heygen-avatar6` | With that person's OK only |
| Image, general | `gpt-image-2.5-sunburst` | The default |
| Image with a lot of text, or a UI mockup | `gpt-image-2`, `flux-3-image` | Strongest on words and layout |
| Same character in many images, or an edit | `gemini-3-pro-image` | Holds a character steady |
| Art-directed look | `krea-3` | |
| Vector or logo-style art | `recraft-v4.1-pro-vector` | |
| Remove a background | `birefnet-v2-bg-removal`, video: `veed-video-background-removal-fast` | |
| Sharpen or upscale | `topaz-image-upscale-v2`, `topaz-video-upscale-v2` | |
| Voice | `eleven_v4` | Takes directions like [warmly]. Your own take or clone beats any stock voice |
| Cheap long narration | `eleven_flash_v2_5` | |
| Music | `eleven_music_v2_5` | Check the plan's licence before a commercial use |
| Sound effects | `sound/sfx/` first (free), then `eleven_text_to_sound_v3` | |
| Words with timings | Local Whisper (`studio.py words`), or `eleven_scribe_v1` | Local is free and private |
| Dub into Spanish | `dubbing_v2_5_video` | |

Some accounts list the US-hosted Seedance models, with names ending in `-us`. Also there: FLUX 3 video, Gemini Omni, MiniMax H3, Runway Gen-4.5 and
Ruby, Ideogram 4.6, Nano Banana 3, Seedream 5, Muse Image 2. **Not** there: Kling and Sora. Kling needs its own account or
a reseller like fal or Replicate.

## Real quotes (one account, one clip at default settings, 25 Dec 2026)
| Model | Price | Wait |
|---|---|---|
| LTX v2 fast | $0.29 | 2 min |
| Seedance 2.5 | $3.36 | 5 min |
| Veo 3.1 | $3.88 | 1.5 min |
| GPT Image 2.5 | $0.04 an image | 30 s |
| Voice, 26 seconds | about $0.04 (October) | seconds |

We asked for prices and did not run these. They are quotes for one clip, not prices per second. Length and resolution change them.

## How to spend less
1. Test the idea on the cheap model. 2. Move only the winners to Seedance or Veo. 3. Have Claude check hands, eyes, lips
and text before you use a clip. 4. One take at a time.

## Which Claude
| Work | Model |
|---|---|
| Building motion, directing, hard fixes | Opus 5.6 |
| Captions, cut lists, resizing, routine edits | Sonnet 5.6 |
| The big plan for a large project | Fable 5.2, then hand the build to Opus |
| Judging the result | A **fresh** session. The one that built it goes easy on itself |

## Who can watch a video
Claude and GPT only see still frames, so give them a contact sheet and a transcript (`studio.py sheet` and `words`).
Gemini takes the whole file with sound. Using it sends your footage to Google, so say yes first.
