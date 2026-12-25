#!/usr/bin/env python3
"""Talking head: source.mov|mp4 + transcript.json + brief.json + a brand -> public/index.html + sfx.json.

Any size: it reads the recording. Name card at the start, cards on the moments you pick, captions that follow the
words, end card. Get transcript.json first with: python3 tools/studio.py words projects/<this>/source.mov
"""
import html, json, re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "brands").is_dir())
B = json.loads((HERE / "brief.json").read_text())
BR = ROOT / "brands" / B["brand"]
T = json.loads((BR / "brand.json").read_text())
src = next((p for p in sorted(HERE.glob("source.*")) if p.suffix.lower() in (".mov", ".mp4", ".m4v", ".mkv", ".webm")), None)
if not src or not (HERE / "transcript.json").exists():
    sys.exit("Needs source.mov (or .mp4) and transcript.json in this folder. See the top of this file.")

pub = HERE / "public"
for d in ("fonts", "vendor", "img"):
    (pub / d).mkdir(parents=True, exist_ok=True)
vid = pub / "input-video.mp4"
if not vid.exists() or vid.stat().st_mtime < src.stat().st_mtime:   # a keyframe every second, so every frame can be found
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
                    "-g", "30", "-keyint_min", "30", "-c:a", "aac", "-b:a", "192k", vid], check=True)
info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                  "stream=width,height:format=duration", "-of", "json", vid],
                                 capture_output=True, text=True, check=True).stdout)
W, H = info["streams"][0]["width"], info["streams"][0]["height"]
FPS = 30
q = lambda t: round(round(t * FPS) / FPS, 4)
DUR = q(float(info["format"]["duration"]) - 1 / FPS)
U, TALL = min(W, H) / 1080, H > W * 1.2
END = q(DUR - B["end"]["for"])
e = html.escape

shutil.copy(ROOT / "vendor" / "gsap.min.js", pub / "vendor")
for _, _, f in T["fonts"]:
    shutil.copy(BR / "fonts" / f, pub / "fonts")
if "logo_on_flood" in T:
    shutil.copy(BR / T["logo_on_flood"], pub / "img")

# captions: short groups that break on punctuation and pauses
bare = lambda w: re.sub(r"[^\w']", "", w).lower()
fix, key = {bare(k): v for k, v in B["fix"].items()}, {bare(k) for k in B["key_words"]}
words = [dict(w, text=fix.get(bare(w["text"]), w["text"])) for w in json.loads((HERE / "transcript.json").read_text())]
groups, cur = [], []
for w in words:
    if cur and w["start"] - cur[-1]["end"] > 0.6:
        groups.append(cur); cur = []
    cur.append(w)
    if re.search(r"[.,?!]$", w["text"]) or len(cur) == (3 if TALL else 6):
        groups.append(cur); cur = []
if cur:
    groups.append(cur)

caps, js, sfx = [], [], [["whoosh-short", 0.3, -20]]
for i, g in enumerate(groups):
    a = q(max(0, g[0]["start"] - 0.05))
    b = q(min(groups[i + 1][0]["start"] - 0.05 if i + 1 < len(groups) else END, g[-1]["end"] + 0.6, END))
    if b - a < 0.1:
        continue
    spans = " ".join(f'<span class="{"k" if bare(w["text"]) in key else ""}">{e(w["text"].rstrip(",."))}</span>' for w in g)
    caps.append(f'<div class="cap clip" id="cap{i}" data-start="{a}" data-duration="{q(b - a)}" data-track-index="6"><div class="pill">{spans}</div></div>')
    js.append(f'tl.fromTo("#cap{i} .pill",{{opacity:0,y:{10 * U}}},{{opacity:1,y:0,duration:.18,ease:"power2.out"}},{a});')

cards = []
for i, c in enumerate(B["cards"]):
    a, d = q(c["at"]), q(c["for"])
    if a + d > END:
        sys.exit(f'Card "{c["title"]}" runs into the end card at {END:.1f}s. Move it earlier or make it shorter.')
    sub = f'<div class="s">{e(c["sub"])}</div>' if c.get("sub") else ""
    cards.append(f'<div class="card clip" id="card{i}" data-start="{a}" data-duration="{d}" data-track-index="{2 + i % 2}"><i class="dot"></i><div><div class="t">{e(c["title"])}</div>{sub}</div></div>')
    js.append(f'tl.fromTo("#card{i}",{{x:{-60 * U},opacity:0}},{{x:0,opacity:1,duration:.45,ease:"power3.out"}},{a});'
              f'tl.fromTo("#card{i} .dot",{{scale:0}},{{scale:1,duration:.45,ease:"back.out(2.4)"}},{q(a + .15)});'
              f'tl.to("#card{i}",{{x:{-40 * U},opacity:0,duration:.25,ease:"power2.in"}},{q(a + d - .27)});')
    sfx.append(["pop", round(a + .15, 2), -18])
sfx += [["whoosh", round(END - .1, 2), -18]]

flood, on_flood = T.get("flood", T["accent"]), T.get("on_flood", T["on_accent"])
logo = f'<img src="img/{Path(T["logo_on_flood"]).name}" alt="">' if "logo_on_flood" in T else ""
letters = "".join(f'<span class="ch">{"&nbsp;" if c == " " else e(c)}</span>' for c in B["name"])
fonts = "\n".join(f'@font-face{{font-family:"{n}";font-weight:{w};font-display:block;src:url("fonts/{f}") format("woff2")}}' for n, w, f in T["fonts"])
end_px = round(min(120, 900 * (W / H if W > H else 1) / (len(B["end"]["title"]) * .5)), 1)
px = lambda n: f"{round(n * U, 1)}px"

(pub / "index.html").write_text(f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width={W}, height={H}">
<title>{e(B["name"])}</title><script src="vendor/gsap.min.js"></script>
<style>
{fonts}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:100%;height:100%;overflow:hidden;background:#000}}
#root{{position:relative;width:{W}px;height:{H}px;overflow:hidden;font-family:"{T["body"]}",sans-serif;color:{T["text"]};-webkit-font-smoothing:antialiased}}
#vid{{position:absolute;inset:0;width:100%;height:100%;object-fit:cover}}
#name{{position:absolute;left:{px(56)};bottom:{"29.5%" if TALL else "20%"}}}
#name .bar{{position:absolute;left:0;top:0;width:{px(12)};height:100%;background:{T["accent"]};border-radius:{px(6)};transform-origin:50% 100%}}
#name .plate{{margin-left:{px(24)};padding:{px(24)} {px(36)};background:{T["ground"]};border-radius:{px(16)};white-space:nowrap}}
#name .n{{font-family:"{T["display"]}",sans-serif;font-weight:{T["display_weight"]};font-size:{px(60)};line-height:1.05;letter-spacing:-.01em}}
#name .ch{{display:inline-block}} #name .r{{margin-top:{px(8)};font-size:{px(32)};font-weight:500;color:{T["muted"]}}}
.card{{position:absolute;left:{px(56)};top:{"12%" if TALL else "8%"};max-width:{px(960)};display:flex;align-items:center;gap:{px(24)};padding:{px(26)} {px(38)} {px(26)} {px(28)};background:{T["ground"]};border-radius:{px(22)}}}
.card .dot{{flex:none;width:{px(30)};height:{px(30)};border-radius:50%;background:{T["accent"]}}}
.card .t{{font-family:"{T["display"]}",sans-serif;font-weight:{T["display_weight"]};font-size:{px(50)};line-height:1.1}} .card .s{{margin-top:{px(6)};font-size:{px(32)};font-weight:500;color:{T["muted"]}}}
.cap{{position:absolute;left:0;width:100%;bottom:{"23%" if TALL else "7%"};display:flex;justify-content:center}}
.pill{{max-width:92%;text-align:center;padding:{px(14)} {px(30)};border-radius:{px(18)};background:rgba(0,0,0,.68);color:#fff;font-weight:500;font-size:{px(64 if TALL else 46)};line-height:1.15}} .pill .k{{color:{T["accent"]}}}
#end{{position:absolute;inset:0;color:{on_flood}}} #end .bg{{position:absolute;inset:0;background:{flood}}}
#end .in{{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:{px(40)};text-align:center;padding:0 6%}}
#end img{{width:{px(620)}}} #end h2{{font-family:"{T["display"]}",sans-serif;font-weight:{T["display_weight"]};font-size:{px(end_px)};line-height:1.02;letter-spacing:{T["tracking"]}}}
#end .url{{padding:{px(20)} {px(40)};border-radius:999px;background:{T["ground"]};color:{T["text"]};font-weight:500;font-size:{px(42)}}}
</style></head><body>
<div id="root" data-composition-id="talking" data-start="0" data-duration="{DUR}" data-fps="{FPS}" data-width="{W}" data-height="{H}">
<video id="vid" src="input-video.mp4" muted playsinline data-start="0" data-duration="{DUR}" data-track-index="1"></video>
<audio id="aud" src="input-video.mp4" data-start="0" data-duration="{DUR}" data-track-index="10" data-volume="1"></audio>
<div id="name" class="clip" data-start="0.2" data-duration="3.4" data-track-index="4"><div class="bar"></div><div class="plate"><div class="n">{letters}</div><div class="r">{e(B["role"])}</div></div></div>
{chr(10).join(cards)}
{chr(10).join(caps)}
<div id="end" class="clip" data-start="{END}" data-duration="{q(DUR - END)}" data-track-index="7"><div class="bg"></div><div class="in">{logo}<h2>{e(B["end"]["title"])}</h2><div class="url">{e(B["end"]["url"])}</div></div></div>
</div>
<script>
const tl = gsap.timeline({{paused:true}});
tl.fromTo("#name .bar",{{scaleY:0}},{{scaleY:1,duration:.35,ease:"power2.out"}},.2);
tl.fromTo("#name .plate",{{x:{-80 * U},opacity:0}},{{x:0,opacity:1,duration:.5,ease:"power3.out"}},.35);
tl.fromTo("#name .ch",{{y:{12 * U},opacity:0}},{{y:0,opacity:1,duration:.3,ease:"power2.out",stagger:.03}},.5);
tl.to("#name",{{x:{-700 * U},opacity:0,duration:.4,ease:"power3.in"}},3.15);
{chr(10).join(js)}
tl.fromTo("#end .bg",{{clipPath:"inset(100% 0% 0% 0%)"}},{{clipPath:"inset(0% 0% 0% 0%)",duration:.4,ease:"power3.inOut"}},{END});
tl.fromTo("#end h2, #end img",{{y:{60 * U},opacity:0}},{{y:0,opacity:1,duration:.7,ease:"expo.out",stagger:.08}},{q(END + .3)});
tl.fromTo("#end .url",{{scale:0}},{{scale:1,duration:.6,ease:"back.out(1.7)"}},{q(END + .6)});
window.__timelines = window.__timelines || {{}};
window.__timelines["talking"] = tl;
</script></body></html>
""")
(HERE / "sfx.json").write_text(json.dumps(sorted(sfx, key=lambda s: s[1]), indent=1))
print(f"{W}x{H}, {DUR:.1f}s, {len(caps)} captions, end card at {END:.1f}s. Check the words:")
for g in groups:
    print(f'  {g[0]["start"]:6.2f}  ' + " ".join(w["text"] for w in g))
