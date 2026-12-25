#!/usr/bin/env python3
"""The toolbox. Needs only Python 3, ffmpeg and Node.

  studio.py doctor                              what's installed, what's missing
  studio.py fetch                               get GSAP and the sound effects from their own homes
  studio.py new <slug> --kind launch|clip|talking  start a project from a starter
  studio.py sheet  IN [--every 1] [-o OUT.jpg]  contact sheet, so Claude can "see" the video
  studio.py words  IN                           word-by-word transcript (local Whisper)
  studio.py tighten IN OUT [--gap 0.6]          cut the dead air
  studio.py cut IN clips.csv OUTDIR             cut clips: name,start,end per line
  studio.py vertical IN OUT [--x 0.5]           crop to 1080x1920 (x = where the face is, 0-1)
  studio.py finish IN OUT [--music M] [--sfx sfx.json]   add music/effects, set loudness to -14 LUFS
  studio.py check IN                            size, length, loudness, first frame
"""
import argparse, csv, datetime, json, os, re, shutil, subprocess, sys, tarfile, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KINDS = {"launch": "launch-video", "clip": "social-clip", "talking": "talking-head"}


def run(cmd, quiet=False):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode and not quiet:
        sys.exit(f"Failed: {' '.join(str(c) for c in cmd)[:300]}\n{r.stderr[-1500:]}")
    return r


def probe(path):
    p = json.loads(run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", path]).stdout)
    v = next((s for s in p["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in p["streams"] if s["codec_type"] == "audio"), None)
    return float(p["format"]["duration"]), v, a


def secs(t):
    out = 0.0
    for part in str(t).strip().split(":"):
        out = out * 60 + float(part)
    return out


def loudness(path):
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
             "-f", "null", "-"])
    return json.loads(re.findall(r"\{[^{}]+\}", r.stderr)[-1])


X264 = ["-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p"]
AAC = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]


def doctor(a):
    ok = True
    for name, why, needed in [("ffmpeg", "cutting and sound", True), ("ffprobe", "reading files", True),
                              ("node", "HyperFrames needs 22 or newer", True), ("npx", "runs HyperFrames", True),
                              ("whisper-cli", "optional: HyperFrames fetches its own if missing", False)]:
        path = shutil.which(name)
        ok &= bool(path) or not needed
        print(f"{'ok ' if path else ('MISSING' if needed else '-- ')} {name}: {path or why}")
    node = run(["node", "-v"], quiet=True).stdout.strip() if shutil.which("node") else ""
    if node and int(node[1:].split(".")[0]) < 22:
        ok = False
        print(f"MISSING node 22+: this is {node}")
    chrome = [os.environ.get("CHROME_PATH", ""), "/usr/bin/google-chrome",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
    print("ok  chrome" if any(c and Path(c).exists() for c in chrome)
          else "--  chrome: HyperFrames downloads one on the first render")
    print("\nReady." if ok else "\nRun: bash tools/setup.sh")
    sys.exit(0 if ok else 1)


# Neither of these is ours to hand out, so they come from the source, pinned to a version that was tested here.
GSAP, HF_COMMIT = "3.15.0", "155c3e85d7187aedfee7138bfbbde2424ca00577"
SOUNDS = ("chime click click-soft error glitch-1 glitch-2 glitch-3 impact-bass-1 impact-bass-2 key-press notification ping "
          "pop riser sparkle typing whoosh whoosh-cinematic whoosh-short").split()


def fetch(a=None):
    lib, sfx = ROOT / "vendor" / "gsap.min.js", ROOT / "sound" / "sfx"
    if not lib.exists():
        with tempfile.TemporaryDirectory() as d:
            name = run(["npm", "pack", f"gsap@{GSAP}", "--silent", "--pack-destination", d]).stdout.split()[-1]
            lib.parent.mkdir(exist_ok=True)
            with tarfile.open(Path(d) / name) as t:
                lib.write_bytes(t.extractfile("package/dist/gsap.min.js").read())
    sfx.mkdir(parents=True, exist_ok=True)
    base = f"https://raw.githubusercontent.com/heygen-com/hyperframes/{HF_COMMIT}/skills/media-use/audio/assets/sfx/"
    need = [f"{s}.mp3" for s in SOUNDS if not (sfx / f"{s}.mp3").exists()]
    if need:
        cmd = ["curl", "-sSfL", "--parallel"]
        for f in need:
            cmd += [base + f, "-o", sfx / f]
        run(cmd)
    if a:
        print(f"GSAP {GSAP} (gsap.com/standard-license) and {len(SOUNDS)} sounds (Pixabay licence, via HyperFrames) are in place.")


def new(a):
    dst = ROOT / "projects" / f"{datetime.date.today()}-{a.slug}"
    if dst.exists():
        sys.exit(f"Already there: {dst}")
    fetch()
    shutil.copytree(ROOT / "starters" / KINDS[a.kind], dst)
    if (dst / "public" / "index.html").exists():
        (dst / "public" / "vendor").mkdir(exist_ok=True)
        shutil.copy(ROOT / "vendor" / "gsap.min.js", dst / "public" / "vendor")
    print(dst)


def sheet(a):
    dur, v, _ = probe(a.input)
    out = a.output or str(Path(a.input).with_suffix("")) + "-sheet.jpg"
    n = max(1, int(dur / a.every) + 1)
    cols = 6 if int(v["width"]) < int(v["height"]) else 4
    rows = -(-n // cols)
    run(["ffmpeg", "-y", "-i", a.input, "-vf", f"fps=1/{a.every},scale=320:-2,tile={cols}x{rows}:padding=6",
         "-frames:v", "1", "-q:v", "4", out])
    print(f"{out}: one frame every {a.every}s, left to right, {cols} per row")


def words(a):
    d = Path(a.input).resolve().parent
    audio = d / (Path(a.input).stem + "-audio.mp3")
    run(["ffmpeg", "-y", "-i", a.input, "-vn", "-q:a", "3", audio])
    env = dict(os.environ, HYPERFRAMES_NO_TELEMETRY="1")
    sys.exit(subprocess.run(["npx", "--yes", "hyperframes", "transcribe", audio.name, "-d", ".", "--json",
                             "--model", a.model], cwd=d, env=env).returncode)


def tighten(a):
    dur, v, au = probe(a.input)
    if not au:
        sys.exit("No sound in this file, so there is no dead air to find.")
    log = run(["ffmpeg", "-hide_banner", "-i", a.input, "-vn", "-af",
               f"silencedetect=noise={a.noise}dB:d={a.gap}", "-f", "null", "-"]).stderr
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", log)]
    ends += [dur] * (len(starts) - len(ends))
    keep, at = [], 0.0
    for s, e in zip(starts, ends):
        s, e = max(0, s) + (a.pad if s > 0.05 else 0), e - (a.pad if e < dur - 0.05 else 0)
        if e <= s:
            continue
        if s - at > 0.05:
            keep.append((at, s))
        at = e
    if dur - at > 0.05:
        keep.append((at, dur))
    if not keep:
        sys.exit("Everything reads as silence. Try a lower --noise, like -50.")
    f = []
    for i, (s, e) in enumerate(keep):
        f.append(f"[0:v]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS[v{i}];"
                 f"[0:a]atrim={s:.3f}:{e:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.01,"
                 f"afade=t=out:st={max(0, e - s - 0.01):.3f}:d=0.01[a{i}];")
    graph = "".join(f) + "".join(f"[v{i}][a{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=1:a=1[v][a]"
    run(["ffmpeg", "-y", "-i", a.input, "-filter_complex", graph, "-map", "[v]", "-map", "[a]", *X264, *AAC, a.output])
    left = sum(e - s for s, e in keep)
    print(f"{a.output}: {dur:.1f}s -> {left:.1f}s, {len(keep)} pieces, {dur - left:.1f}s of dead air gone")


def cut(a):
    Path(a.outdir).mkdir(parents=True, exist_ok=True)
    for row in csv.reader(open(a.clips)):
        if len(row) < 3 or row[0].startswith("#") or row[0] == "name":
            continue
        name, s, e = row[0].strip(), secs(row[1]), secs(row[2])
        if e <= s:
            sys.exit(f"{name}: the end is before the start")
        out = Path(a.outdir) / f"{name}.mp4"
        run(["ffmpeg", "-y", "-ss", s, "-i", a.input, "-t", round(e - s, 3), *X264, *AAC,
             "-movflags", "+faststart", out])
        print(f"{out}: {e - s:.1f}s")


def vertical(a):
    run(["ffmpeg", "-y", "-i", a.input, "-vf",
         f"crop='min(iw,ih*9/16)':'min(ih,iw*16/9)':'(iw-ow)*{a.x}':'(ih-oh)/2',scale=1080:1920,setsar=1",
         *X264, *AAC, a.output])
    print(a.output)


def finish(a):
    if a.sfx:
        fetch()
    dur, _, au = probe(a.input)
    inputs, graph, mix = ["-i", a.input], [], []
    n = 1
    if au:
        graph.append("[0:a]aresample=48000,asplit=2[voice][key];" if a.music else "[0:a]aresample=48000[voice];")
        mix.append("[voice]")
    if a.music:
        inputs += ["-stream_loop", "-1", "-i", a.music]
        fade = max(0, dur - 1.5)
        graph.append(f"[{n}:a]aresample=48000,atrim=0:{dur:.3f},volume={a.music_db}dB,afade=t=out:st={fade:.3f}:d=1.5[bed];")
        if au:  # the music dips while someone talks
            graph.append("[bed][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[duck];")
            mix.append("[duck]")
        else:
            mix.append("[bed]")
        n += 1
    for name, at, db in (json.loads(Path(a.sfx).read_text()) if a.sfx else []):
        inputs += ["-i", ROOT / "sound" / "sfx" / f"{name}.mp3"]
        graph.append(f"[{n}:a]aresample=48000,volume={db}dB,adelay={int(at * 1000)}:all=1[s{n}];")
        mix.append(f"[s{n}]")
        n += 1
    if not mix:
        sys.exit("Nothing to finish: the video is silent and there is no --music or --sfx.")
    graph.append("".join(mix) + f"amix=inputs={len(mix)}:normalize=0:duration=longest,apad,atrim=0:{dur:.3f}[a]")
    tmp = str(Path(a.output).with_suffix(".mix.mkv"))
    run(["ffmpeg", "-y", *inputs, "-filter_complex", "".join(graph), "-map", "0:v", "-map", "[a]",
         "-c:v", "copy", "-c:a", "pcm_s16le", tmp])
    m = loudness(tmp)
    if m["input_i"] == "-inf":
        os.remove(tmp)
        sys.exit("The mix is silent.")
    run(["ffmpeg", "-y", "-i", tmp, "-c:v", "copy", "-af",
         f"loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={m['input_i']}:measured_TP={m['input_tp']}:"
         f"measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}",
         *AAC, "-movflags", "+faststart", a.output])
    os.remove(tmp)
    print(f"{a.output}: {float(loudness(a.output)['input_i']):.1f} LUFS")


def check(a):
    dur, v, au = probe(a.input)
    num, den = v["avg_frame_rate"].split("/")
    print(f"{v['width']}x{v['height']}, {float(num) / float(den):.0f} fps, {dur:.1f}s, "
          f"{os.path.getsize(a.input) / 1e6:.1f} MB")
    print(f"loudness: {float(loudness(a.input)['input_i']):.1f} LUFS (aim for -14)" if au else "loudness: no sound")
    black = run(["ffmpeg", "-hide_banner", "-t", "0.5", "-i", a.input, "-vf", "blackdetect=d=0.03:pix_th=0.02",
                 "-an", "-f", "null", "-"]).stderr
    print("first frame: BLACK, fix it (it's the thumbnail)" if "black_start:0 " in black else "first frame: ok")


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
sub = p.add_subparsers(dest="cmd", required=True)
def cmd(fn, *args):
    s = sub.add_parser(fn.__name__)
    for names, kw in args:
        s.add_argument(*names.split(), **kw)
    s.set_defaults(fn=fn)
I, O = ("input", {}), ("output", {})
cmd(doctor)
cmd(fetch)
cmd(new, ("slug", {}), ("--kind", dict(choices=KINDS, default="launch")))
cmd(sheet, I, ("--every", dict(type=float, default=1)), ("-o --output", {}))
cmd(words, I, ("--model", dict(default="small.en", help="use 'small' for Spanish")))
cmd(tighten, I, O, ("--gap", dict(type=float, default=0.6)), ("--noise", dict(type=float, default=-35)),
    ("--pad", dict(type=float, default=0.12)))
cmd(cut, I, ("clips", {}), ("outdir", {}))
cmd(vertical, I, O, ("--x", dict(type=float, default=0.5)))
cmd(finish, I, O, ("--music", {}), ("--music-db", dict(type=float, default=-16, dest="music_db")), ("--sfx", {}))
cmd(check, I)
if __name__ == "__main__":
    a = p.parse_args()
    a.fn(a)
