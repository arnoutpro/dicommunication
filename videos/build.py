#!/usr/bin/env python3
"""Build one video: narration (Kokoro, British English) -> screen recording -> mixed mp4 + captions.
usage: build.py 01_connect_first_pacs [--voice bf_emma]"""
import re, json, os, subprocess, sys, wave, shutil, pathlib
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

HERE = pathlib.Path(__file__).parent
MODELS = pathlib.Path(os.environ.get("KOKORO_DIR", "/tmp/claude-0/s/436087868667/scratchpad/tts"))
name = sys.argv[1]
voice = sys.argv[sys.argv.index("--voice") + 1] if "--voice" in sys.argv else "bf_emma"
speed = 0.95
base = os.environ.get("BASE", "http://127.0.0.1:8080")

meta = json.loads(subprocess.check_output(
    ["node", "-e", f"const m=require('./{name}.js');console.log(JSON.stringify({{slug:m.slug,title:m.title,scenes:m.scenes.map(s=>({{id:s.id,say:s.say,cap:s.cap}}))}}))"], cwd=HERE))
out = HERE / "out" / meta["slug"]; out.mkdir(parents=True, exist_ok=True)
aud = out / "audio"; aud.mkdir(exist_ok=True)

k = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
durs = {}
for s in meta["scenes"]:
    wav, txt = aud / f"{s['id']}.wav", aud / f"{s['id']}.{voice}.txt"
    if wav.exists() and txt.exists() and txt.read_text() == spoken(s["say"]):
        info = sf.info(wav); durs[s["id"]] = info.duration; continue
    samples, sr = k.create(spoken(s["say"]), voice=voice, speed=speed, lang="en-gb")
    sf.write(wav, samples, sr); txt.write_text(spoken(s["say"])); durs[s["id"]] = len(samples) / sr
(out / "durations.json").write_text(json.dumps(durs))

driver = f"""
const record=require('./lib/runner.js');const m=require('./{name}.js');
process.env.BASE='{base}';
record({{scenes:m.scenes,durations:require('{out}/durations.json'),outDir:'{out}',baseUrl:'{base}'}}).catch(e=>{{console.error(e);process.exit(1)}});
"""
subprocess.run(["node", "-e", driver], cwd=HERE, check=True,
               env={**os.environ, "NODE_PATH": subprocess.check_output(["npm", "root", "-g"], text=True).strip()})

tl = json.loads((out / "timeline.json").read_text())
inputs, filt, labels = [], [], []
for i, t in enumerate(tl["timeline"]):
    inputs += ["-i", str(aud / f"{t['id']}.wav")]
    ms = int(t["start"] * 1000)
    filt.append(f"[{i+1}:a]adelay={ms}|{ms}[a{i}]"); labels.append(f"[a{i}]")
filt.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,loudnorm=I=-16:TP=-1.5[aout]")
final = out / f"{meta['slug']}.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out / "raw.webm"), *inputs,
    "-filter_complex", ";".join(filt), "-map", "0:v", "-map", "[aout]",
    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(final)], check=True)

PRON = [(r"\bP A C S\b", "packs"), (r"\bPACS\b", "packs"), (r"\bDicom(?=\b|tag|munication)", "die-com"), (r"\bDICOM\b", "die-com")]
def spoken(t):
    """Spoken spelling: how the voice should say words that are written differently."""
    for a, b in PRON: t = re.sub(a, b, t)
    return t

def ts(x):
    h, r = divmod(x, 3600); m, s = divmod(r, 60); return f"{int(h):02}:{int(m):02}:{s:06.3f}".replace(".", ",")
srt = []
for i, (s, t) in enumerate(zip(meta["scenes"], tl["timeline"]), 1):
    srt.append(f"{i}\n{ts(t['start'])} --> {ts(t['start'] + durs[s['id']])}\n{(s.get('cap') or s['say']).replace('P A C S','PACS').replace('fire tab','FHIR tab').replace('seven-zip','7z').replace('C T ','CT ').replace('C T','CT').replace('D I M S E','DIMSE').replace('U I Ds','UIDs').replace('New U I D','New UID').replace('Same U I D','Same UID').replace('P D Fs','PDFs').replace('C T head','CT head').replace('I Ds','IDs').replace('U I Ds','UIDs').replace('patient I D','patient ID').replace('ARNPRO test bench','ARNPRO^TESTBENCH').replace('M R I','MRI').replace('H L 7','HL7').replace('M L L P','MLLP').replace('I P','IP').replace('A E','AE').replace('I T','IT').replace('D I M S E','DIMSE').replace('C-echo','C-ECHO')}\n")
(out / f"{meta['slug']}.srt").write_text("\n".join(srt))
print("done", final, f"{tl['total']:.1f}s")
