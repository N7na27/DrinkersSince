"""Synthesise the cap-twist sound for slide 2 (intro-play), timed to its CSS animation.

The cap spins two turns in 0-0.756 s (ease-in-out), pops off at about 0.8 s, then glides right.
Writes cap-twist.wav next to this script. Run: python3 cap-twist-sound.py
"""
import os, wave
import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
DUR = 1.6
rng = np.random.default_rng(7)
t = np.arange(int(SR * DUR)) / SR
out = np.zeros_like(t)

def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)

def lp(x, f, order=2):
    return sosfilt(butter(order, f, btype="low", fs=SR, output="sos"), x)

def ease(p):  # CSS ease-in-out, close enough
    return p * p * (3 - 2 * p)

SPIN = 0.756
# angle over time (two turns), and its speed
ang = np.where(t < SPIN, ease(np.clip(t / SPIN, 0, 1)) * 720, 720)
speed = np.gradient(ang, 1 / SR)

# 1) ratchet clicks: one every 22 degrees of turn, each a tiny plastic tick
STEP = 22
ticks = np.searchsorted(ang, np.arange(STEP, 720, STEP))
for k, i in enumerate(ticks):
    n = int(0.012 * SR)
    seg = np.arange(n) / SR
    f = rng.uniform(2600, 3600)
    body = np.sin(2 * np.pi * f * seg) * np.exp(-seg * 900)
    knock = np.sin(2 * np.pi * rng.uniform(700, 950) * seg) * np.exp(-seg * 500) * 0.6
    burst = bp(rng.standard_normal(n), 2000, 9000) * np.exp(-seg * 1600) * 0.7
    amp = 0.35 + 0.65 * min(1, speed[i] / speed.max() * 1.4)
    amp *= rng.uniform(0.75, 1.0)
    out[i:i + n] += (body + knock + burst) * amp * 0.9

# 2) friction: a soft grainy rasp that follows how fast the cap is turning
rasp = bp(rng.standard_normal(len(t)), 900, 4500, 2)
grain = 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 47 * t + 3 * np.sin(2 * np.pi * 9 * t)))
out += rasp * grain * (speed / speed.max()) * 0.09

# 3) the pop as the thread lets go: a dull thock, a bright snap and a short breath of air
P = 0.80
i0 = int(P * SR)
n = int(0.25 * SR)
seg = np.arange(n) / SR
f0 = 210 * np.exp(-seg * 9) + 95
thock = np.sin(2 * np.pi * np.cumsum(f0) / SR) * np.exp(-seg * 32)
snap = bp(rng.standard_normal(n), 1800, 7000) * np.exp(-seg * 260)
air = bp(rng.standard_normal(n), 3000, 11000) * np.exp(-((seg - 0.03) ** 2) / (2 * 0.025 ** 2)) * 0.35
out[i0:i0 + n] += thock * 0.45 + snap * 0.3 + air * 0.6

# 4) a faint whoosh as the cap glides off to the right (0.95 to 1.3 s)
w = bp(rng.standard_normal(len(t)), 400, 2500)
env = np.exp(-((t - 1.1) ** 2) / (2 * 0.12 ** 2))
out += w * env * 0.05

# gentle room so it doesn't sound dry
ir_n = int(0.18 * SR)
ir = rng.standard_normal(ir_n) * np.exp(-np.arange(ir_n) / SR * 28)
ir = lp(ir, 5000)
wet = np.convolve(out, ir)[: len(out)]
out = out + wet / np.abs(wet).max() * np.abs(out).max() * 0.12

# fade the tail, normalise to -1 dBFS
out *= np.clip((DUR - t) / 0.2, 0, 1)
out = out / np.abs(out).max() * 0.89

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cap-twist.wav")
with wave.open(path, "wb") as f:
    f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR)
    f.writeframes((out * 32767).astype("<i2").tobytes())
print("wrote", path, round(DUR, 2), "s")
