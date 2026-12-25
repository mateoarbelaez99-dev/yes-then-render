#!/usr/bin/env python3
"""Launch video: brief.json + a brand -> public/index.html (a HyperFrames composition) + sfx.json.

Beats: 0-3 name, 3-8 headline, 5 s per feature, 7 s call to action. Three features = 30 s.
A feature can carry "image": "shot.png" (a real screenshot, saved in ./assets) instead of "points".
"""
import html, json, re, shutil, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = next(p for p in HERE.parents if (p / "brands").is_dir())
B = json.loads((HERE / "brief.json").read_text())
BR = ROOT / "brands" / B["brand"]
T = json.loads((BR / "brand.json").read_text())
W, H = map(int, B["size"].split("x"))
FPS, HEAD, FEAT, FLEN, CLEN = 30, 3.0, 8.0, 5.0, 7.0
feats = B["features"]
CTA = FEAT + FLEN * len(feats)
DUR = CTA + CLEN
U = min(W, H) / 1080            # one design pixel
TALL = H > W * 1.2
e = html.escape
flood, on_flood = T.get("flood", T["accent"]), T.get("on_flood", T["on_accent"])

if B["mark"] not in B["headline"]:
    sys.exit(f'"mark" has to be one full headline line. Got {B["mark"]!r}, lines are {B["headline"]}')

pub = HERE / "public"
shutil.rmtree(pub, ignore_errors=True)
for d in ("fonts", "img", "vendor"):
    (pub / d).mkdir(parents=True)
shutil.copy(ROOT / "vendor/gsap.min.js", pub / "vendor")
for _, _, f in T["fonts"]:
    shutil.copy(BR / "fonts" / f, pub / "fonts")
for key in ("logo", "logo_on_flood"):
    if key in T:
        shutil.copy(BR / T[key], pub / "img")
for f in feats:
    if "image" in f:
        shutil.copy(HERE / "assets" / f["image"], pub / "img")

# Type shrinks to fit: the longest line decides
def fit(lines, big, width=960, ratio=0.55):
    return round(min(big, width / (max(len(x) for x in lines) * ratio)), 1)

name_px = fit([B["name"]], 150)
head_px = fit(B["headline"], 170)
cta_words = B["cta"].split()
cta_lines, cur = [], ""
for w in cta_words:
    if cur and len(cur) + len(w) + 1 > 12:
        cta_lines.append(cur); cur = w
    else:
        cur = f"{cur} {w}".strip()
cta_lines.append(cur)
cta_px = fit(cta_lines, 160)

fonts = "\n".join(f'@font-face{{font-family:"{n}";font-weight:{w};font-display:block;src:url("fonts/{f}") format("woff2")}}'
                  for n, w, f in T["fonts"])

def line(txt, cls=""):   # text rises out of a mask instead of fading in
    return f'<span class="mask"><span class="rise {cls}">{txt}</span></span>'

def head(txt):
    if txt != B["mark"]:
        return line(e(txt))
    if T["emphasis"] == "marker":
        return (f'<span class="mask"><span class="rise"><span class="mk" id="mk"><span class="bg"></span>'
                f'<span class="t">{e(txt)}</span><span class="d" aria-hidden="true">{e(txt)}</span></span></span></span>')
    return line(f'<span class="ru" id="mk">{e(txt)}<i></i></span>')

TICK = '<svg viewBox="0 0 56 56"><circle cx="28" cy="28" r="28"/><path pathLength="1" d="M16 29 L24 37 L40 20"/></svg>'

def feature(i, f):
    at = FEAT + i * FLEN
    title_px = fit([f["title"]], 116, ratio=0.57)
    if "image" in f:
        body = f'<div class="shot"><img src="img/{e(f["image"])}" alt=""></div>'
    else:
        body = '<div class="chips">' + "".join(f'<div class="chip">{TICK}<span>{e(p)}</span></div>' for p in f.get("points", [])) + "</div>"
    return (f'<section class="scene clip" id="f{i}" data-start="{at}" data-duration="{FLEN}" data-track-index="{2 + i % 2}">'
            f'<div class="col"><h2 class="disp" style="font-size:calc({title_px}*var(--u))">{line(e(f["title"]))}</h2>'
            f'<p class="sub">{line(e(f["line"]))}</p>{body}</div></section>')

logo = (f'<span class="mask"><img class="rise logo" src="img/{Path(T["logo"]).name}" alt=""></span>'
        if "logo" in T and B["name"] == T["name"] else
        f'<h1 class="disp" style="font-size:calc({name_px}*var(--u))">{line(e(B["name"]))}</h1>')

js = []
sfx = [["whoosh-short", 0.0, -20]]
for i, f in enumerate(feats):
    at = FEAT + i * FLEN
    sfx.append(["whoosh-short", round(at, 2), -16])
    js.append(f'rise("#f{i} h2 .rise", {at + .05}); rise("#f{i} .sub .rise", {at + .2});')
    js.append(f'push("#f{i} .col", {at}, {FLEN});')
    if "image" in f:
        js.append(f'tl.fromTo("#f{i} .shot",{{yPercent:60,rotation:3,opacity:0}},{{yPercent:0,rotation:-.8,opacity:1,duration:1,ease:"expo.out"}},{at + .4});')
        sfx.append(["whoosh", round(at + .4, 2), -20])
    else:
        for k in range(len(f.get("points", []))):
            t = round(at + .75 + k * .5, 2)
            c = f"#f{i} .chip:nth-child({k + 1})"
            js.append(f'chip("{c}", {t});')
            sfx += [["pop", t, -17], ["click-soft", round(t + .12, 2), -15]]
    if i < len(feats) - 1:
        js.append(f'leave("#f{i} .rise, #f{i} .chip, #f{i} .shot", {at + FLEN - .28});')
    js.append(f'tl.fromTo("#bar{i} i",{{scaleX:0}},{{scaleX:1,duration:{FLEN},ease:"none"}},{at});')
sfx += [["whoosh", 2.45, -16], ["impact-bass-1", 2.8, -18], ["whoosh", 4.35, -20],
        ["riser", max(0, round(CTA - 2.2, 2)), -24], ["impact-bass-1", round(CTA, 2), -14], ["sparkle", round(CTA + .9, 2), -22]]

doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width={W}, height={H}">
<title>{e(B["name"])}</title><script src="vendor/gsap.min.js"></script>
<style>
{fonts}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:100%;height:100%;overflow:hidden;background:{T["ground"]}}}
#root{{--u:{U}px;position:relative;width:{W}px;height:{H}px;overflow:hidden;background:{T["ground"]};color:{T["text"]};font-family:"{T["body"]}",sans-serif;-webkit-font-smoothing:antialiased}}
.scene{{position:absolute;inset:0}}
.col{{position:absolute;left:{"calc(60*var(--u))" if W <= H else "calc((100% - 960*var(--u))/2)"};width:calc(960*var(--u));top:0;bottom:{"8%" if TALL else "0"};display:flex;flex-direction:column;justify-content:center}}
.disp{{font-family:"{T["display"]}",sans-serif;font-weight:{T["display_weight"]};letter-spacing:{T["tracking"]};line-height:1.02}}
.mask{{display:block;overflow:hidden;padding:.06em .08em .16em;margin:-.06em -.08em -.12em;white-space:nowrap}}
.rise{{display:inline-block;transform-origin:0 100%}}
.logo{{width:calc(760*var(--u));display:block}}
.mono{{font-family:"{T["mono"]}",monospace;font-weight:500}}
#kick{{font-size:calc(38*var(--u));color:{T["muted"]};margin-top:calc(30*var(--u))}}
#seed{{width:calc(120*var(--u));height:calc(18*var(--u));background:{T["accent"]};margin-bottom:calc(44*var(--u));transform-origin:0 50%}}
#flood,#flood2{{position:absolute;inset:0;background:{flood}}}
.sub{{font-weight:500;font-size:calc(50*var(--u));line-height:1.25;color:{T["muted"]};margin-top:calc(26*var(--u));letter-spacing:-.01em}}
.sub .mask{{white-space:normal}}
.chips{{margin-top:calc(64*var(--u));display:flex;flex-direction:column;gap:calc(24*var(--u));align-items:flex-start}}
.chip{{display:flex;align-items:center;gap:calc(26*var(--u));padding:calc(28*var(--u)) calc(42*var(--u)) calc(28*var(--u)) calc(28*var(--u));background:{T["surface"]};border:calc(2*var(--u)) solid {T["line"]};border-radius:calc(22*var(--u));font-family:"{T["mono"]}",monospace;font-weight:500;font-size:calc(46*var(--u));white-space:nowrap}}
.chip svg{{width:calc(60*var(--u));height:calc(60*var(--u));flex:none}}
.chip circle{{fill:{T["accent"]}}} .chip path{{fill:none;stroke:{T["on_accent"]};stroke-width:5.5;stroke-linecap:round;stroke-linejoin:round;stroke-dasharray:1}}
.shot{{margin-top:calc(56*var(--u));border-radius:calc(20*var(--u));overflow:hidden;border:calc(2*var(--u)) solid {T["line"]};box-shadow:0 calc(24*var(--u)) calc(70*var(--u)) rgba(0,0,0,.28)}}
.shot img{{display:block;width:100%;max-height:calc({820 if TALL else 480}*var(--u));object-fit:cover;object-position:top}}
.mk{{position:relative;display:inline-block;padding:0 .1em;margin:0 -.1em;--p:-8}}
.mk .bg{{position:absolute;inset:6% 0 -2%;background:{T["accent"]};clip-path:polygon(0 4%,calc(var(--p)*1%) 0,calc(var(--p)*1% - 4%) 97%,.6% 100%)}}
.mk .t{{position:relative;display:block}}
.mk .d{{position:absolute;inset:0;padding:0 .1em;color:{T["on_accent"]};clip-path:polygon(-5% -10%,calc(var(--p)*1%) -10%,calc(var(--p)*1% - 4%) 110%,-5% 110%)}}
.ru{{position:relative;display:inline-block}} .ru i{{position:absolute;left:0;bottom:-.04em;width:100%;height:.07em;background:{T["accent"]};transform:scaleX(var(--s,0));transform-origin:0 50%}}
#bars{{position:absolute;left:{"calc(60*var(--u))" if W <= H else "calc((100% - 960*var(--u))/2)"};width:calc(960*var(--u));top:{"9%" if TALL else "7%"};display:flex;gap:calc(14*var(--u))}}
#bars div{{flex:1;height:calc(8*var(--u));background:{T["line"]};border-radius:9px;overflow:hidden}} #bars i{{display:block;height:100%;background:{T["accent"]};transform-origin:0 50%}}
#cta{{color:{on_flood}}} #url{{display:inline-block;margin-top:calc(56*var(--u));padding:calc(24*var(--u)) calc(44*var(--u));border-radius:999px;background:{T["ground"]};color:{T["text"]};font-size:calc(50*var(--u));align-self:flex-start}}
</style></head><body>
<div id="root" data-composition-id="launch" data-start="0" data-duration="{DUR}" data-fps="{FPS}" data-width="{W}" data-height="{H}">
<section class="scene clip" id="s1" data-start="0" data-duration="{HEAD}" data-track-index="0"><div class="col"><div id="seed"></div>{logo}<div id="kick" class="mono">{e(B["kicker"])}</div></div></section>
<section class="scene clip" id="s2" data-start="2.8" data-duration="{FEAT - 2.8}" data-track-index="1"><div class="col"><h2 class="disp" style="font-size:calc({head_px}*var(--u))">{"".join(head(x) for x in B["headline"])}</h2></div></section>
{"".join(feature(i, f) for i, f in enumerate(feats))}
<section class="scene clip" id="prog" data-start="{FEAT}" data-duration="{CTA - FEAT}" data-track-index="5"><div id="bars">{"".join(f'<div id="bar{i}"><i></i></div>' for i in range(len(feats)))}</div></section>
<section class="scene clip" id="fl1" data-start="2.4" data-duration="1.1" data-track-index="6"><div id="flood"></div></section>
<section class="scene clip" id="cta" data-start="{CTA - .35}" data-duration="{CLEN + .35}" data-track-index="7"><div id="flood2"></div><div class="col"><h2 class="disp" style="font-size:calc({cta_px}*var(--u))">{"".join(line(e(x)) for x in cta_lines)}</h2><div id="url" class="mono">{e(B["url"])}</div></div></section>
</div>
<script>
const tl = gsap.timeline({{paused:true}});
const rise = (s,t) => tl.fromTo(s,{{yPercent:118}},{{yPercent:0,duration:1,ease:"expo.out",stagger:.09}},t);
const leave = (s,t) => tl.to(s,{{yPercent:-125,opacity:0,duration:.22,ease:"power3.in",stagger:.02}},t);
const push = (s,t,d) => tl.fromTo(s,{{scale:1}},{{scale:1.035,duration:d,ease:"sine.out",transformOrigin:"0% 50%"}},t);
const chip = (s,t) => {{
  tl.fromTo(s,{{y:50*{U},scale:.92,opacity:0,transformOrigin:"0% 50%"}},{{y:0,scale:1,opacity:1,duration:.8,ease:"back.out(1.5)"}},t);
  tl.fromTo(s+" svg",{{scale:0,rotation:-40,transformOrigin:"50% 50%"}},{{scale:1,rotation:0,duration:.6,ease:"back.out(2.4)"}},t+.07);
  tl.fromTo(s+" path",{{strokeDashoffset:1}},{{strokeDashoffset:0,duration:.3,ease:"power2.out"}},t+.14);
}};
// 1. the name is readable on frame 0 (it's the thumbnail), the bar grows, then floods the frame
tl.fromTo("#s1 .rise",{{yPercent:22}},{{yPercent:0,duration:.9,ease:"expo.out"}},0);
tl.fromTo("#seed",{{scaleX:.3}},{{scaleX:1,duration:1.1,ease:"expo.out"}},0);
push("#s1 .col",0,{HEAD});
tl.fromTo("#flood",{{clipPath:"inset(100% 0% 0% 0%)"}},{{clipPath:"inset(0% 0% 0% 0%)",duration:.4,ease:"power3.inOut"}},2.42);
tl.to("#flood",{{clipPath:"inset(0% 0% 100% 0%)",duration:.5,ease:"power3.inOut"}},2.9);
// 2. headline, then the emphasis stroke
rise("#s2 .rise",3.05); push("#s2 .col",3,5);
tl.fromTo("#mk",{{"--p":-8,"--s":0}},{{"--p":104,"--s":1,duration:.55,ease:"power2.inOut"}},4.3);
leave("#s2 .rise",{FEAT - .28});
// 3. features
{chr(10).join(js)}
// 4. call to action: the colour takes the frame and holds
tl.fromTo("#flood2",{{clipPath:"inset(100% 0% 0% 0%)"}},{{clipPath:"inset(0% 0% 0% 0%)",duration:.4,ease:"power3.inOut"}},{CTA - .35});
rise("#cta h2 .rise",{CTA + .02});
tl.fromTo("#url",{{scale:0,transformOrigin:"0% 50%"}},{{scale:1,duration:.7,ease:"back.out(1.7)"}},{CTA + .6});
push("#cta .col",{CTA},{CLEN});
window.__timelines = window.__timelines || {{}};
window.__timelines["launch"] = tl;
</script></body></html>
"""
(pub / "index.html").write_text(doc)
(pub / "hyperframes.json").write_text(json.dumps({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
    "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"}}, indent=2))
(HERE / "sfx.json").write_text(json.dumps(sorted(sfx, key=lambda s: s[1]), indent=1))
print(f"{W}x{H}, {DUR:.0f}s. Stills to approve: --at 1.2,5.5,{FEAT + 3},{CTA + 2}")
