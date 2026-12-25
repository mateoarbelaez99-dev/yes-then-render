"""Builds a Colab notebook that transcribes, syncs and cuts big footage straight from Google Drive.
Edit the SETTINGS cell below (file names), then: python3 build_notebook.py OUT.ipynb"""
import json, sys

cells = []

def md(src):
    cells.append({"cell_type": "markdown", "metadata": {}, "source": src.strip("\n")})

def code(src):
    cells.append({"cell_type": "code", "metadata": {}, "execution_count": None,
                  "outputs": [], "source": src.strip("\n")})

md(r"""
# Cloud cutting room

This runs on Google's computers, right next to your Drive. **The two big videos never touch your laptop.**

**Part 1 (run now):** reads both videos straight from Drive, including files too big for Drive to preview, then:
1. shows what's inside each file (length, quality, audio channels)
2. pulls the audio out of both
3. lines up the camera and the phone, so one timestamp works for both angles
4. writes the transcript with timestamps, plus a YouTube captions file (.srt)
5. downloads a small zip of text files to your laptop (a few MB)

**Part 2 (later):** cuts only the moments Claude picks, at full quality, into `_cutting_room/clips` in your Drive.

**Part 3 (optional):** makes a 1080p full-length version for YouTube.

### How to run
1. **Runtime → Change runtime type → T4 GPU → Save.**
2. Press **Runtime → Run all**. When Google asks, allow access to your Drive.
3. Leave this tab open until the last Part 1 cell says **DONE**. An hour of footage takes about 30–60 minutes, mostly reading the big file.
4. Put the downloaded `footage_text.zip` in `projects/<your-project>/text/` and tell Claude.

Before you start: in Drive, right-click the folder with your footage → **Organize → Add shortcut** → **My Drive**. If you skip it, the notebook tries Plan B (downloading the files into this Colab machine), which is slower.
""")

code(r"""
# ===== SETTINGS — leave as they are unless something is different =====
CAMERA_FILE = "CAMERA.MP4"      # the high-quality angle, and the master clock
PHONE_FILE  = "PHONE.mov"   # the second angle
CAMERA_ID   = ""   # Drive file IDs, used only by Plan B
PHONE_ID    = ""

LANGUAGE      = "en"         # "en" = English. Use None if they switch between English and Spanish a lot.
WHISPER_MODEL = "large-v3"   # best quality speech-to-text
AUDIO_STREAM  = 0            # which audio track of each file to use (0 = first)
WORK = "/content/drive/MyDrive/_cutting_room"   # everything this notebook makes goes here
""")

code(r"""
# ===== Connect to your Drive and install the tools =====
from google.colab import drive
drive.mount("/content/drive")

import os, subprocess
os.makedirs(WORK, exist_ok=True)
gpu = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True)
HAS_GPU = gpu.returncode == 0
print("GPU:", gpu.stdout.strip() if HAS_GPU else "NONE. Go to Runtime > Change runtime type > T4 GPU, then Run all again.")
!pip -q install "faster-whisper>=1.1.0" gdown
print("Ready.")
""")

code(r"""
# ===== Helpers (no need to read this) =====
import os, json, shlex, subprocess, math, time
import numpy as np
from scipy.io import wavfile
from scipy.signal import fftconvolve

HOP = 160          # 10 ms frames at 16 kHz
FPS_ENV = 100      # envelope frames per second

def run(cmd):
    # Runs a command and shows its progress in the notebook.
    print("$", shlex.join(cmd)[:240])
    try:
        ip = get_ipython()
    except NameError:
        ip = None
    if ip is not None and hasattr(ip, "system"):
        ip.system(shlex.join(cmd))
        code = ip.user_ns.get("_exit_code", 0)
    else:
        code = subprocess.run(cmd).returncode
    if code:
        raise RuntimeError(f"Command failed with code {code}")

def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", path],
                       capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(r.stderr)
    return json.loads(r.stdout)

def describe(path):
    p = probe(path)
    fmt = p["format"]
    lines = [f"{os.path.basename(path)}: {float(fmt.get('duration', 0))/60:.1f} min, "
             f"{int(fmt.get('size', 0))/1e9:.2f} GB, container {fmt.get('format_name')}"]
    for s in p["streams"]:
        if s["codec_type"] == "video":
            lines.append(f"  video: {s.get('codec_name')} {s.get('profile','')} {s.get('width')}x{s.get('height')} "
                         f"@ {s.get('avg_frame_rate')} fps, {s.get('pix_fmt')}, transfer={s.get('color_transfer','?')}")
        elif s["codec_type"] == "audio":
            lines.append(f"  audio #{s.get('index')}: {s.get('codec_name')} {s.get('channels')} ch "
                         f"@ {s.get('sample_rate')} Hz")
    return "\n".join(lines), p

def extract_audio(src, dst, stream=0):
    # 16 kHz mono WAV: what speech-to-text and syncing need. Reads the whole video once.
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        print("Already done:", dst)
        return dst
    tmp = dst + ".part.wav"
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-stats", "-y", "-i", src,
         "-map", f"0:a:{stream}", "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", tmp])
    os.replace(tmp, dst)
    return dst

def envelope(wav_path):
    # Loudness pattern every 10 ms, with slow level changes removed, so two different
    # microphones in the same room give similar patterns.
    sr, x = wavfile.read(wav_path, mmap=True)
    assert sr == 16000, sr
    n = len(x) // HOP
    out = np.empty(n, dtype=np.float32)
    step = 100_000
    for i in range(0, n, step):
        chunk = np.asarray(x[i*HOP:(i+step)*HOP], dtype=np.float32)
        m = len(chunk) // HOP
        chunk = chunk[:m*HOP].reshape(m, HOP)
        out[i:i+m] = np.log1p(np.sqrt((chunk**2).mean(axis=1)))
    trend = np.convolve(out, np.ones(FPS_ENV)/FPS_ENV, mode="same")
    e = out - trend
    return (e - e.mean()) / (e.std() + 1e-9)

def find_offset(cam_env, ph_env):
    # Returns (offset_seconds, confidence). camera_time = phone_time + offset.
    c = fftconvolve(cam_env, ph_env[::-1], mode="full")
    k = int(np.argmax(c))
    lag = k - (len(ph_env) - 1)
    guard = 2 * FPS_ENV
    rest = np.concatenate([c[:max(0, k-guard)], c[k+guard:]])
    confidence = float(c[k] / (rest.max() + 1e-9)) if len(rest) else float("inf")
    return lag / FPS_ENV, confidence

def local_offset(cam_env, ph_env, cam_t, offset, win=60.0, search=1.5):
    # Re-checks the offset near one moment (clocks drift a little over an hour).
    W, S = int(win*FPS_ENV), int(search*FPS_ENV)
    i0 = int(cam_t*FPS_ENV)
    p0 = int((cam_t - offset)*FPS_ENV)
    lo, hi = p0 - S, p0 + S + W
    if i0 < 0 or i0 + W > len(cam_env) or lo < 0 or hi > len(ph_env):
        return offset, 0.0
    seg = cam_env[i0:i0+W]
    cc = np.correlate(ph_env[lo:hi], seg, mode="valid") / W
    j = int(np.argmax(cc))
    return cam_t - (lo + j)/FPS_ENV, float(cc[j])

def ts(sec, srt=False):
    sec = max(0.0, sec)
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    if srt:
        ms = int(round((s - int(s))*1000))
        if ms == 1000:
            s, ms = s + 1, 0
        return f"{int(h):02d}:{int(m):02d}:{int(s):02d},{ms:03d}"
    return f"{int(h):02d}:{int(m):02d}:{int(s):02d}"

def parse_ts(t):
    if isinstance(t, (int, float)):
        return float(t)
    parts = [float(p) for p in str(t).replace(",", ".").split(":")]
    sec = 0.0
    for p in parts:
        sec = sec*60 + p
    return sec

def _wrap(text, max_chars):
    if len(text) <= max_chars:
        return text
    mid = len(text) // 2
    cuts = [i for i, ch in enumerate(text) if ch == " "]
    if not cuts:
        return text
    i = min(cuts, key=lambda c: abs(c - mid))
    return text[:i] + "\n" + text[i+1:]

def build_captions(words, max_chars=42, max_dur=6.0, gap=0.7):
    # Short caption cues (two lines max) from word timestamps, for YouTube .srt.
    cues, cur = [], []
    def text_of(ws):
        return " ".join(w["word"].strip() for w in ws).strip()
    def flush():
        if cur:
            cues.append({"start": cur[0]["start"], "end": cur[-1]["end"], "text": _wrap(text_of(cur), max_chars)})
            cur.clear()
    for w in words:
        t = w["word"].strip()
        if not t:
            continue
        if cur and (w["start"] - cur[-1]["end"] > gap
                    or w["end"] - cur[0]["start"] > max_dur
                    or len(text_of(cur) + " " + t) > max_chars*2):
            flush()
        cur.append(w)
        if t[-1] in ".?!" and len(text_of(cur)) > max_chars*0.6:
            flush()
    flush()
    return cues

def write_srt(cues, path):
    with open(path, "w", encoding="utf-8") as f:
        for i, c in enumerate(cues, 1):
            f.write(f"{i}\n{ts(c['start'], True)} --> {ts(c['end'], True)}\n{c['text']}\n\n")

def has_filter(name):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True)
    return f" {name} " in r.stdout

HDR_TO_SDR = ("zscale=t=linear:npl=100,format=gbrpf32le,zscale=p=bt709,"
              "tonemap=tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p")

def cut_clip(src, start, end, dst, use_gpu=False, hdr=False, stream=0):
    # Exact cut, re-encoded to plain H.264 + AAC that every editor (and HyperFrames) opens.
    vf = HDR_TO_SDR if (hdr and has_filter("zscale")) else "format=yuv420p"
    if use_gpu:
        venc = ["-c:v", "h264_nvenc", "-preset", "p6", "-rc", "vbr", "-cq", "18", "-b:v", "0"]
    else:
        venc = ["-c:v", "libx264", "-preset", "fast", "-crf", "17"]
    run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-stats", "-y",
         "-ss", f"{max(0.0, start):.3f}", "-i", src, "-t", f"{end - start:.3f}",
         "-map", "0:v:0", "-map", f"0:a:{stream}", "-vf", vf, *venc,
         "-c:a", "aac", "-b:a", "320k", "-movflags", "+faststart", dst])
    return dst

print("Helpers loaded.")
""")

code(r"""
# ===== 1. Find the two videos =====
def find_file(name):
    for root in ["/content/drive/MyDrive", "/content/drive/.shortcut-targets-by-id", "/content/drive/Shareddrives"]:
        if os.path.isdir(root):
            r = subprocess.run(["find", root, "-maxdepth", "5", "-name", name], capture_output=True, text=True)
            hits = [h for h in r.stdout.splitlines() if h.strip()]
            if hits:
                return hits[0]
    return None

CAMERA, PHONE = find_file(CAMERA_FILE), find_file(PHONE_FILE)

if not (CAMERA and PHONE):
    import shutil
    print("Not found in your Drive (did you add the folder shortcut?).")
    print("Plan B: downloading into this Colab machine. Your laptop is not used.")
    os.makedirs("/content/media", exist_ok=True)
    print(f"Free space here: {shutil.disk_usage('/content').free/1e9:.0f} GB (needs about 55 GB for both)")
    for name, fid in [(CAMERA_FILE, CAMERA_ID), (PHONE_FILE, PHONE_ID)]:
        dst = f"/content/media/{name}"
        if not os.path.exists(dst):
            run(["gdown", "--fuzzy", f"https://drive.google.com/file/d/{fid}/view", "-O", dst])
    CAMERA = CAMERA or "/content/media/" + CAMERA_FILE
    PHONE  = PHONE  or "/content/media/" + PHONE_FILE

print("Camera:", CAMERA)
print("Phone: ", PHONE)
""")

code(r"""
# ===== 2. What's inside each file =====
cam_text, cam_probe = describe(CAMERA)
ph_text, ph_probe = describe(PHONE)
print(cam_text); print(); print(ph_text)
PHONE_IS_HDR = any(s.get("color_transfer") in ("arib-std-b67", "smpte2084")
                   for s in ph_probe["streams"] if s["codec_type"] == "video")
CAM_IS_HDR = any(s.get("color_transfer") in ("arib-std-b67", "smpte2084")
                 for s in cam_probe["streams"] if s["codec_type"] == "video")
with open(f"{WORK}/probe.json", "w") as f:
    json.dump({"camera": cam_probe, "phone": ph_probe}, f, indent=1)
""")

code(r"""
# ===== 3. Pull the audio out of both (the slow part: it reads the whole file once) =====
t0 = time.time()
os.makedirs(f"{WORK}/audio", exist_ok=True)
CAM_WAV = extract_audio(CAMERA, f"{WORK}/audio/camera_16k.wav", AUDIO_STREAM)
print(f"Camera audio done in {(time.time()-t0)/60:.1f} min")
t0 = time.time()
PH_WAV = extract_audio(PHONE, f"{WORK}/audio/phone_16k.wav", AUDIO_STREAM)
print(f"Phone audio done in {(time.time()-t0)/60:.1f} min")
""")

code(r"""
# ===== 4. Line up the camera and the phone =====
cam_env, ph_env = envelope(CAM_WAV), envelope(PH_WAV)
OFFSET, conf = find_offset(cam_env, ph_env)
print(f"camera time = phone time + {OFFSET:.2f} s   (confidence {conf:.2f}; above 1.3 is solid)")

# Check the match at a few points through the recording (clocks drift slightly)
overlap_start = max(0.0, OFFSET)
overlap_end = min(len(cam_env)/FPS_ENV, len(ph_env)/FPS_ENV + OFFSET) - 60
checks = []
for frac in (0.1, 0.5, 0.9):
    t = overlap_start + frac*(overlap_end - overlap_start)
    off, score = local_offset(cam_env, ph_env, t, OFFSET)
    checks.append({"camera_time": round(t, 2), "offset": round(off, 3), "score": round(score, 3)})
    print(f"  at {ts(t)}: offset {off:.3f} s (match {score:.2f})")
sync = {"offset_seconds": OFFSET, "rule": "phone_time = camera_time - offset_seconds",
        "confidence": conf, "checks": checks,
        "camera_minutes": len(cam_env)/FPS_ENV/60, "phone_minutes": len(ph_env)/FPS_ENV/60}
with open(f"{WORK}/sync.json", "w") as f:
    json.dump(sync, f, indent=1)
""")

code(r"""
# ===== 5. Transcript with timestamps (camera clock) =====
from faster_whisper import WhisperModel

def transcribe(device, compute, model_name):
    model = WhisperModel(model_name, device=device, compute_type=compute)
    audio = wavfile.read(CAM_WAV)[1].astype(np.float32) / 32768.0   # hand the audio over directly
    segs, info = model.transcribe(audio, language=LANGUAGE, word_timestamps=True, vad_filter=True,
                                  beam_size=5, condition_on_previous_text=False)
    print("Language:", info.language, f"| audio length {info.duration/60:.1f} min")
    out, last = [], 0
    with open(f"{WORK}/segments_partial.jsonl", "w") as part:
        for s in segs:
            seg = {"start": s.start, "end": s.end, "text": s.text.strip(),
                   "words": [{"start": w.start, "end": w.end, "word": w.word} for w in (s.words or [])]}
            out.append(seg)
            part.write(json.dumps(seg) + "\n")
            if s.end - last > 300:
                last = s.end
                print(f"  ...{ts(s.end)}  {seg['text'][:80]}")
    return out

t0 = time.time()
try:
    segments = transcribe("cuda", "float16", WHISPER_MODEL) if HAS_GPU else None
except Exception as e:
    print("GPU speech-to-text failed, switching to the slower CPU route:", e)
    segments = None
if segments is None:
    segments = transcribe("cpu", "int8", "medium")
print(f"Transcribed {len(segments)} segments in {(time.time()-t0)/60:.1f} min")
""")

code(r"""
# ===== 6. Save the text files and download them =====
import zipfile
from google.colab import files

T = f"{WORK}/text"
os.makedirs(T, exist_ok=True)
words = [w for s in segments for w in s["words"]]

with open(f"{T}/transcript.txt", "w", encoding="utf-8") as f:
    f.write(f"Transcript. Times are CAMERA time ({CAMERA_FILE}).\n")
    sign = "-" if OFFSET >= 0 else "+"
    f.write(f"Phone angle ({PHONE_FILE}): phone time = camera time {sign} {abs(OFFSET):.2f} s\n")
    f.write("Speakers are not labeled.\n\n")
    for s in segments:
        f.write(f"[{ts(s['start'])}] {s['text']}\n")
write_srt(build_captions(words), f"{T}/captions_camera.srt")
with open(f"{T}/words.json", "w") as f:
    json.dump(words, f)
with open(f"{T}/segments.json", "w") as f:
    json.dump(segments, f)

zip_path = "/content/footage_text.zip"
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
    for name in ["transcript.txt", "captions_camera.srt", "words.json", "segments.json"]:
        z.write(f"{T}/{name}", name)
    z.write(f"{WORK}/sync.json", "sync.json")
    z.write(f"{WORK}/probe.json", "probe.json")
print(f"DONE. Zip is {os.path.getsize(zip_path)/1e6:.1f} MB. A copy is in Drive: {T}")
files.download(zip_path)
""")

md(r"""
---
# Part 2 — cut the clips (run after Claude sends you the clip list)

Claude reads the transcript and sends a `CLIPS = [...]` list. Paste it over the empty one below and run **only this cell**.
If Colab disconnected since Part 1, first run the Settings, Connect, Helpers, step 1 and step 2 cells again (sync is reloaded from Drive).
Clips land in **My Drive → _cutting_room → clips**. Download only the ones you're editing.
""")

code(r"""
# ===== Part 2: cut the clips =====
CLIPS = [
    # ("short-name", "start", "end")   camera times from transcript.txt, e.g. ("best-moment", "00:12:30", "00:13:45")
]
PAD = 1.0          # one extra second on each side for the edit
ANGLES = "both"    # "camera", "phone" or "both"

sync = json.load(open(f"{WORK}/sync.json"))
OFFSET = sync["offset_seconds"]
if ANGLES in ("phone", "both") and "ph_env" not in globals():
    cam_env, ph_env = envelope(f"{WORK}/audio/camera_16k.wav"), envelope(f"{WORK}/audio/phone_16k.wav")

os.makedirs(f"{WORK}/clips", exist_ok=True)
for name, a, b in CLIPS:
    start, end = parse_ts(a) - PAD, parse_ts(b) + PAD
    if ANGLES in ("camera", "both"):
        cut_clip(CAMERA, start, end, f"{WORK}/clips/{name}__camera.mp4", HAS_GPU, CAM_IS_HDR, AUDIO_STREAM)
    if ANGLES in ("phone", "both"):
        off, score = local_offset(cam_env, ph_env, max(0.0, start), OFFSET)
        if score < 0.2:
            off = OFFSET
        cut_clip(PHONE, start - off, end - off, f"{WORK}/clips/{name}__phone.mp4", HAS_GPU, PHONE_IS_HDR, AUDIO_STREAM)
    print("Cut:", name)
print("All clips are in Drive:", f"{WORK}/clips")
""")

md(r"""
---
# Part 3 (optional) — full-length 1080p version for YouTube

Makes `full_1080p.mp4` (about 4–7 GB an hour) in `_cutting_room`. Upload that to YouTube, then add
`captions_camera.srt` under **Subtitles** in YouTube Studio. The captions match because both use the camera clock.
This can take 1–3 hours on a free Colab. Keep the tab open.
""")

code(r"""
# ===== Part 3: full 1080p for YouTube =====
vf = (HDR_TO_SDR + ",scale=-2:1080") if (CAM_IS_HDR and has_filter("zscale")) else "scale=-2:1080,format=yuv420p"
venc = (["-c:v", "h264_nvenc", "-preset", "p5", "-rc", "vbr", "-cq", "21", "-b:v", "10M", "-maxrate", "16M", "-bufsize", "24M"]
        if HAS_GPU else ["-c:v", "libx264", "-preset", "veryfast", "-crf", "21"])
run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-stats", "-y", "-i", CAMERA,
     "-map", "0:v:0", "-map", f"0:a:{AUDIO_STREAM}", "-vf", vf, *venc,
     "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", f"{WORK}/full_1080p.mp4"])
print("DONE:", f"{WORK}/full_1080p.mp4")
""")

nb = {
    "nbformat": 4, "nbformat_minor": 0,
    "metadata": {
        "colab": {"provenance": [], "gpuType": "T4", "name": "cutting-room.ipynb"},
        "kernelspec": {"name": "python3", "display_name": "Python 3"},
        "language_info": {"name": "python"},
        "accelerator": "GPU",
    },
    "cells": [],
}
for c in cells:
    src = c["source"]
    lines = src.split("\n")
    c["source"] = [l + "\n" for l in lines[:-1]] + [lines[-1]]
    nb["cells"].append(c)

with open(sys.argv[1], "w") as f:
    json.dump(nb, f, indent=1)
print("wrote", sys.argv[1], len(cells), "cells")
