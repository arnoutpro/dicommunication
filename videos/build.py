#!/usr/bin/env python3
"""Build one video: narration (Kokoro, British English) -> screen recording -> mixed mp4 + captions.
usage: build.py 01_connect_first_pacs [--voice bf_emma]"""
import re, json, os, subprocess, sys, wave, shutil, pathlib
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro

HERE = pathlib.Path(__file__).parent
MODELS = pathlib.Path(os.environ.get("KOKORO_DIR", "/tmp/claude-0/s/436087868667/scratchpad/tts"))
LEAD = 3.0  # seconds of silent, still screen before the narration starts
PRON = [(r"\bP A C S\b", "packs"), (r"\bPACS\b", "packs"), (r"\bDicom(?=\b|tag|munication)", "die-com"), (r"\bDICOM\b", "die-com"), (r"\bFHIR\b", "fire")]
def spoken(t):
    """Spoken spelling: how the voice should say words that are written differently."""
    for a, b in PRON: t = re.sub(a, b, t)
    return t

name = sys.argv[1]
voice = sys.argv[sys.argv.index("--voice") + 1] if "--voice" in sys.argv else "bf_emma"
speed = float(os.environ.get("SPEED", 0.865))
base = os.environ.get("BASE", "http://127.0.0.1:8080")

meta = json.loads(subprocess.check_output(
    ["node", "-e", f"const m=require('./{name}.js');console.log(JSON.stringify({{slug:m.slug,title:m.title,scenes:m.scenes.map(s=>({{id:s.id,say:s.say,cap:s.cap}}))}}))"], cwd=HERE))
out = HERE / "out" / (meta["slug"] + os.environ.get("OUT_SUFFIX", "")); out.mkdir(parents=True, exist_ok=True)
aud = out / "audio"; aud.mkdir(exist_ok=True)

k = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
durs = {}
for s in meta["scenes"]:
    wav, txt = aud / f"{s['id']}.wav", aud / f"{s['id']}.{voice}.txt"
    if wav.exists() and txt.exists() and txt.read_text() == f"{speed}|{spoken(s['say'])}":
        info = sf.info(wav); durs[s["id"]] = info.duration; continue
    samples, sr = k.create(spoken(s["say"]), voice=voice, speed=speed, lang="en-gb")
    sf.write(wav, samples, sr); txt.write_text(f"{speed}|{spoken(s['say'])}"); durs[s["id"]] = len(samples) / sr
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
    ms = int((t["start"] + LEAD) * 1000)
    filt.append(f"[{i+1}:a]adelay={ms}|{ms}[a{i}]"); labels.append(f"[a{i}]")
filt.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0,loudnorm=I=-16:TP=-1.5[aout]")
final = out / f"{meta['slug']}.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out / "raw.webm"), *inputs,
    "-filter_complex", f"[0:v]tpad=start_duration={LEAD}:start_mode=clone[v];" + ";".join(filt), "-map", "[v]", "-map", "[aout]",
    "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30",
    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", str(final)], check=True)

def ts(x):
    h, r = divmod(x, 3600); m, s = divmod(r, 60); return f"{int(h):02}:{int(m):02}:{s:06.3f}".replace(".", ",")
def caption_text(s):
    t = (s.get('cap') or s['say']).replace('P A C S','PACS').replace('fire tab','FHIR tab').replace('seven-zip','7z')
    for a, b in [('C T ','CT '),('C T','CT'),('D I M S E','DIMSE'),('D I C O M D I R','DICOMDIR'),('U I Ds','UIDs'),('New U I D','New UID'),('Same U I D','Same UID'),
                 ('P D Fs','PDFs'),('C T head','CT head'),('I Ds','IDs'),('patient I D','patient ID'),('external patient I D','external patient ID'),('ARNPRO test bench','ARNPRO^TESTBENCH'),
                 ('M R I','MRI'),('M R','MR'),('H L 7','HL7'),('M L L P','MLLP'),('I S Link','IS Link'),('A C K','ACK'),('A A','AA'),('R I S','RIS'),('Host I P','Host IP'),('M S H 10','MSH-10'),('M S H 7','MSH-7'),('M S H 3','MSH-3'),('O R C 1','ORC-1'),('O R C 9','ORC-9'),('O R C 5','ORC-5'),('O B R 31','OBR-31'),('O B R 25','OBR-25'),('O R C','ORC'),('O B R','OBR'),('N W','NW'),('S C','SC'),('C A','CA'),('X O','XO'),('X X','XX'),('Control I D','Control ID'),('control I D','control ID'),('virtual I P','virtual IP'),('I P','IP'),('A E','AE'),('I T','IT'),('C-echo','C-ECHO'),('C-find','C-FIND'),('C-store','C-STORE'),('C-get','C-GET'),('C D','CD'),('I D','ID')]:
        t = t.replace(a, b)
    return t

def split_cues(text, a, e):
    """Short cues for YouTube: sentences, long ones broken at commas, at most two lines of about 42 characters."""
    import textwrap
    parts = []
    for sent in re.split(r"(?<=[.!?])\s+", text):
        cur = ""
        for w in re.split(r"(?<=,)\s+", sent):
            if cur and len(cur) + len(w) + 1 > 84: parts.append(cur); cur = w
            else: cur = (cur + " " + w).strip()
        if cur: parts.append(cur)
    tot = sum(map(len, parts)); t = a; dur = e - a - 0.05; cues = []
    for x in parts:
        d = dur * len(x) / tot
        lines = textwrap.wrap(x, 42)
        if len(lines) > 2: lines = textwrap.wrap(x, len(x) // 2 + 8)
        cues.append((t, t + d, "\n".join(lines))); t += d
    return cues

srt = []; n = 0
for s, t in zip(meta["scenes"], tl["timeline"]):
    for a, e, txt in split_cues(caption_text(s), t['start'] + LEAD, t['start'] + LEAD + durs[s['id']]):
        n += 1; srt.append(f"{n}\n{ts(a)} --> {ts(e)}\n{txt}\n")
(out / f"{meta['slug']}.srt").write_text("\n".join(srt), encoding="utf-8")
print("done", final, f"{tl['total']:.1f}s")
