"""A short, soft sound for the intro: a slow warm swell and three glassy chimes. Synthesised, no samples."""
import sys, numpy as np, wave
out, dur = sys.argv[1], float(sys.argv[2]); sr = 44100
t = np.arange(int(sr * dur)) / sr
def env(a, r, start, end):
    e = np.zeros_like(t); m = (t >= start) & (t < end)
    x = t[m] - start; L = end - start
    e[m] = np.minimum(1, x / a) * np.minimum(1, (L - x) / r); return e
pad = sum(np.sin(2*np.pi*f*t) * g for f, g in [(110, .5), (164.8, .35), (220, .3), (277.2, .22), (329.6, .18)]) * env(1.6, 1.4, 0, dur - .1) * .22
def chime(f, at, g=.5):
    x = np.clip(t - at, 0, None); live = (t >= at)
    return live * g * (np.sin(2*np.pi*f*x) + .4*np.sin(2*np.pi*f*2.01*x) + .15*np.sin(2*np.pi*f*3.02*x)) * np.exp(-x * 2.6) * np.minimum(1, x / .004)
sig = pad + chime(880, .5, .35) + chime(1318.5, 1.3, .3) + chime(1760, 2.6, .25) + chime(2217, 3.2, .18)
sig *= np.minimum(1, (dur - t) / .5)
sig = sig / np.abs(sig).max() * .55
if len(sys.argv) > 3 and sys.argv[3] == 'silent': sig = sig * 0  # the intro is silent; a silent track keeps it joinable to the videos
st = np.stack([sig, np.roll(sig, 40)], 1)
with wave.open(out, 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((st * 32767).astype('<i2').tobytes())
