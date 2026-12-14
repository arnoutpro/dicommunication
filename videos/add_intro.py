#!/usr/bin/env python3
"""Puts the branded intro in front of every finished video, and shifts its captions to match.
usage: add_intro.py            (all videos)   or   add_intro.py 03-store-images-with-c-store"""
import re, subprocess, sys, pathlib, os, shutil
HERE = pathlib.Path(__file__).parent; OUT = HERE / "out"; INTRO_LEN = 7.0
SUBTITLES = {
 "11-how-hl7-reaches-vue-pacs-through-is-link": "How HL7 reaches Vue PACS through IS Link",
 "00-introduction": "An overview of the DICOM connectivity and PACS admin toolkit",
 "01-connect-first-pacs": "Connect your first PACS and verify it with C-ECHO",
 "02-find-studies-with-c-find": "Find studies on a PACS with C-FIND",
 "03-store-images-with-c-store": "Test C-STORE and send an image to a PACS",
 "04-anonymize-a-study": "Anonymise a DICOM study",
 "05-automate-with-the-router": "Automate DICOM forwarding with the Router",
 "06-black-out-burned-in-text": "Black out burned-in patient data in images",
 "07-copy-studies-with-dicom-send": "Copy studies between archives with Dicom Send",
 "08-import-a-cd-or-folder-with-dicom-import": "Import a CD or folder, and attach it to an order",
 "09-read-and-send-hl7-messages": "Read, check and send HL7 messages",
 "10-read-and-check-fhir-resources": "Read, check and scrub FHIR resources",
}
def ts(x):
    h, r = divmod(x, 3600); m, s = divmod(r, 60); return f"{int(h):02}:{int(m):02}:{s:06.3f}".replace(".", ",")
def tosec(t): h, m, s = t.replace(",", ".").split(":"); return int(h) * 3600 + int(m) * 60 + float(s)
env = {**os.environ, "NODE_PATH": subprocess.check_output(["npm", "root", "-g"], text=True).strip()}
names = sys.argv[1:] or list(SUBTITLES)
for slug in names:
    d = OUT / slug; src = d / f"{slug}.mp4"
    if not src.exists(): print("missing", src); continue
    intro = d / "intro.mp4"
    subprocess.run(["node", str(HERE / "intro/make_intro.js"), SUBTITLES[slug], str(intro)], check=True, env=env)
    final = d / f"{slug}-with-intro.mp4"
    fc = ("[0:v]fps=30,format=yuv420p[v0];[1:v]fps=30,format=yuv420p[v1];[v0][v1]concat=n=2:v=1:a=0[v];"
          "[0:a]aresample=48000,aformat=channel_layouts=stereo[a0];[1:a]aresample=48000,aformat=channel_layouts=stereo[a1];[a0][a1]concat=n=2:v=0:a=1[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(intro), "-i", str(src), "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(final)], check=True)
    srt = (d / f"{slug}.srt").read_text(encoding="utf-8")
    shifted = re.sub(r"(\d\d:\d\d:\d\d,\d{3}) --> (\d\d:\d\d:\d\d,\d{3})", lambda m: f"{ts(tosec(m[1]) + INTRO_LEN)} --> {ts(tosec(m[2]) + INTRO_LEN)}", srt)
    (d / f"{slug}-with-intro.srt").write_text(shifted, encoding="utf-8")
    print("done", final, flush=True)
print("ALLDONE")
