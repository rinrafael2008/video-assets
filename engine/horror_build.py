#!/usr/bin/env python3
"""Dark-horror short, one command: narration (per-line voice/fx) -> word timings -> sound design -> frames -> mp4 (all free, no stock, no credits).

    python3 -I engine/horror_build.py projects/<slug> --sheet      # ~20 s: renders a contact sheet of key frames (no video), for checking layout and cues
    python3 -I engine/horror_build.py projects/<slug>              # final 1080x1920 mp4 + out/<slug>.sheet.png

Project folder:
  script.json  {"voice","speed","lines":[[text, pause_after, {"voice","speed","fx":"whisper"}], ...], "pron":{}, "show":{}}
  scenes.py    TOTAL, SHEET (list of seconds for the contact sheet), frame(c, t) -> post-fx dict (bloom/ab/flash/fade), uses horror.* helpers; reads words.json
  audio.py     cues() -> [(kind, seconds)], optional bed(mix, total, add), SOUNDS {kind: (fn, gain)}, VOICE_FX(voice)->voice
"""
import os, sys, json, time, subprocess, importlib.util, multiprocessing as mp
import numpy as np, soundfile as sf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import horror
from horror import W, H, FPS


def whisper_fx(y, sr):
    from scipy.signal import butter, sosfilt, stft, istft
    f, t, Z = stft(y, fs=sr, nperseg=1024, noverlap=768)
    r = np.random.RandomState(7)
    Z2 = np.abs(Z) * np.exp(1j * r.uniform(0, 2 * np.pi, Z.shape))                       # keep the spectral envelope, throw the pitch away
    _, w = istft(Z2, fs=sr, nperseg=1024, noverlap=768)
    w = w[:len(y)].astype(np.float32)
    w = sosfilt(butter(2, 180, "high", fs=sr, output="sos"), w)
    w = sosfilt(butter(4, 5200, "low", fs=sr, output="sos"), w)
    hiss = sosfilt(butter(2, 3000, "high", fs=sr, output="sos"), r.standard_normal(len(w)).astype(np.float32))
    env = np.convolve(np.abs(y), np.ones(int(sr * 0.03)) / int(sr * 0.03), mode="same")
    w = w + hiss * env * 0.35
    n = int(sr * 0.12); ir = np.zeros(n, dtype=np.float32)
    for d, g in ((0.013, 0.35), (0.029, 0.24), (0.051, 0.14), (0.083, 0.08)): ir[int(d * sr)] = g
    w = w + np.convolve(w, ir)[:len(w)] * 0.7
    return (w / (np.max(np.abs(w)) + 1e-9) * 0.9).astype(np.float32)


def narrate(proj):
    from kokoro_onnx import Kokoro
    sc = json.load(open(os.path.join(proj, "script.json")))
    d = os.environ.get("KOKORO_DIR", "/home/claude/work")
    k = Kokoro(os.path.join(d, "kokoro-v1.0.onnx"), os.path.join(d, "voices-v1.0.bin"))
    chunks, meta, t, sr_out = [], [], 0.0, 24000
    for ln in sc["lines"]:
        text, pause = ln[0], ln[1]; o = ln[2] if len(ln) > 2 else {}
        s, sr = k.create(text, voice=o.get("voice", sc.get("voice", "am_adam")), speed=o.get("speed", sc.get("speed", 1.0)), lang="en-us")
        s = np.asarray(s, dtype=np.float32); sr_out = sr
        s = s / max(1e-6, np.max(np.abs(s)))
        if o.get("fx") == "whisper": s = whisper_fx(s, sr) * 0.8
        s = s * o.get("gain", 1.0)
        dur = len(s) / sr
        meta.append({"text": text, "start": round(t, 3), "end": round(t + dur, 3)})
        chunks.append(s); t += dur
        if pause: chunks.append(np.zeros(int(sr * pause), dtype=np.float32)); t += pause
    a = np.concatenate(chunks)
    wav = os.path.join(proj, "narration.wav"); sf.write(wav, a * 0.95, sr_out)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-codec:a", "libmp3lame", "-q:a", "3", os.path.join(proj, "narration.mp3")], check=True)
    json.dump({"total": round(t, 3), "lines": meta}, open(os.path.join(proj, "narration_meta.json"), "w"), indent=1)
    return t


def load_module(name, path):
    sp = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(sp)
    sys.path.insert(0, os.path.dirname(path)); sp.loader.exec_module(m); return m


_M = _DIR = None


def _work(a):
    i, f0, f1, out_dir = a
    seg = os.path.join(out_dir, f"seg{i}.mp4")
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", seg], stdin=subprocess.PIPE)
    import skia
    surf = skia.Surface(W, H); cv = surf.getCanvas(); t0 = time.time()
    for f in range(f0, f1):
        t = (f + 0.5) / FPS
        cv.clear(skia.ColorBLACK)
        fx = _M.frame(cv, t)
        ff.stdin.write(horror.post(surf.makeImageSnapshot().toarray(), fx, f).tobytes())
        if (f - f0) % 120 == 0: print(f"seg{i} frame {f}/{f1} ({time.time() - t0:.0f}s)", flush=True)
    ff.stdin.close(); ff.wait()


def render_still(m, t, frame_no=0):
    import skia
    surf = skia.Surface(W, H); cv = surf.getCanvas(); cv.clear(skia.ColorBLACK)
    fx = m.frame(cv, t)
    return horror.post(surf.makeImageSnapshot().toarray(), fx, frame_no)[..., ::-1]          # BGR -> RGB


def sheet_from_frames(m, times, png):
    from PIL import Image
    ims = [Image.fromarray(render_still(m, t, i)).resize((360, 640)) for i, t in enumerate(times[:12])]
    cols = 4; rows = (len(ims) + cols - 1) // cols
    sh = Image.new("RGB", (360 * cols, 640 * rows), "white")
    for i, im in enumerate(ims): sh.paste(im, ((i % cols) * 360, (i // cols) * 640))
    sh.save(png)


def main():
    global _M
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    proj = os.path.abspath(args[0]); slug = os.path.basename(proj.rstrip("/")); T0 = time.time()
    out_dir = os.path.join(proj, "out"); os.makedirs(out_dir, exist_ok=True)
    script = os.path.join(proj, "script.json"); wav = os.path.join(proj, "narration.wav"); words = os.path.join(proj, "words.json")
    force = "--force" in sys.argv
    if force or not (os.path.exists(wav) and os.path.getmtime(wav) >= os.path.getmtime(script)):
        print(f"[{time.time() - T0:5.1f}s] narration {narrate(proj):.1f}s", flush=True)
    if force or not (os.path.exists(words) and os.path.getmtime(words) >= os.path.getmtime(wav)):
        import align; align.align(proj); print(f"[{time.time() - T0:5.1f}s] word timings", flush=True)
    _M = scenes = load_module("scenes", os.path.join(proj, "scenes.py"))
    if "--sheet" in sys.argv:
        sheet_from_frames(scenes, scenes.SHEET, os.path.join(out_dir, f"{slug}.sheet.png")); print(f"[{time.time() - T0:5.1f}s] sheet -> {out_dir}/{slug}.sheet.png"); return
    audio = load_module("audio", os.path.join(proj, "audio.py")); import sfx
    for k, (fn, g) in getattr(audio, "SOUNDS", {}).items(): sfx.LIB[k] = fn; sfx.GAIN[k] = g
    for k, g in getattr(audio, "GAINS", {}).items(): sfx.GAIN[k] = g
    aac = os.path.join(out_dir, "mix.m4a")
    sfx.mix_from_cues(wav, scenes.TOTAL, audio.cues(), aac, workdir=out_dir, music_fn=getattr(audio, "bed", None), voice_fx=getattr(audio, "VOICE_FX", None), master=getattr(audio, "MASTER", None))
    print(f"[{time.time() - T0:5.1f}s] audio mix", flush=True)
    n = int(round(scenes.TOTAL * FPS)); f0, f1 = 0, n
    if "--frames" in sys.argv: k = sys.argv.index("--frames"); f0, f1 = int(sys.argv[k + 1]), int(sys.argv[k + 2])
    nproc = max(2, min(int(os.environ.get("NPROC", os.cpu_count() or 2)), 4)); bounds = [round(f0 + (f1 - f0) * k / nproc) for k in range(nproc + 1)]
    with mp.get_context("fork").Pool(nproc) as p: p.map(_work, [(i, bounds[i], bounds[i + 1], out_dir) for i in range(nproc)])
    print(f"[{time.time() - T0:5.1f}s] rendered {f1 - f0} frames", flush=True)
    open(f"{out_dir}/list.txt", "w").write("".join(f"file '{out_dir}/seg{i}.mp4'\n" for i in range(nproc)))
    out = os.path.join(out_dir, f"{slug}.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{out_dir}/list.txt"]
    cmd += ["-i", aac, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "copy", "-shortest"] if "--frames" not in sys.argv else ["-c:v", "copy"]
    subprocess.run(cmd + ["-movflags", "+faststart", out], check=True)
    pr = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "csv=p=0", out], capture_output=True, text=True).stdout.split()
    print(f"[{time.time() - T0:5.1f}s] wrote {out} {pr}", flush=True)
    if "--frames" not in sys.argv:                  # hosting copy: ~17 MB for 35 s (GitHub limit is 100 MB per file, the raw render can be 300+ MB)
        small = os.path.join(out_dir, f"{slug}-small.mp4")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-c:v", "libx264", "-crf", "25", "-preset", "medium", "-maxrate", "6M", "-bufsize", "12M",
                        "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", small], check=True)
        print(f"[{time.time() - T0:5.1f}s] wrote {small} ({os.path.getsize(small) / 1e6:.1f} MB)", flush=True)
    from PIL import Image
    ims = []
    for t in scenes.SHEET[:12]:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{min(t, scenes.TOTAL - 0.1):.3f}", "-i", out, "-frames:v", "1", "-vf", "scale=360:-2", "/tmp/_f.png"], check=True)
        ims.append(Image.open("/tmp/_f.png").convert("RGB").copy())
    cols = 4; rows = (len(ims) + cols - 1) // cols; w, h = ims[0].size
    sh = Image.new("RGB", (w * cols, h * rows), "white")
    for i, im in enumerate(ims): sh.paste(im, ((i % cols) * w, (i // cols) * h))
    sh.save(os.path.join(out_dir, f"{slug}.sheet.png"))


if __name__ == "__main__":
    main()
