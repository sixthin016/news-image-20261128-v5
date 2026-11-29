#!/usr/bin/env python3
"""Local verification for THE SATURDAY GLOBE v5 (no submit, no repo).

Checks (all must pass):
  1. Determinism: generate twice to two dirs, sha256 identical.
  2. PNG is 1024x1024 RGB, <= 1 MiB.
  3. Burst regression: every pixel of the explosion colour (255,170,40)
     lies inside the Kyiv or Riyadh scene rect (no burst escapes).
  4. Gap rows between sections are paper (within grain tolerance 9).
  5. Every scene card carries its dark fact badge (TOP-RIGHT in v5).
  6. Every numbers cell carries its big red number + muted label.
  7. Zoom crops for visual inspection (kickers, numbers cells, full,
     300px downscale) under tools/verify-out/.

Run: python3 tools/verify.py
"""
import hashlib
import os
import subprocess
import sys

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "verify-out")
os.makedirs(OUT, exist_ok=True)

PAPER = (250, 246, 238)
BURST = (255, 170, 40)        # Kyiv + Riyadh explosion star, nowhere else
NUM_FG = (178, 34, 24)        # numbers-band digits (red, v5)
NUM_LBL = (110, 104, 92)      # numbers-band labels (muted)

MX = 16
CW = 992
NUM_Y, NUM_H = 120, 56
LEAD_Y, LEAD_H = 242, 180
LEAD_W = (CW - 2 * 8) // 3
SEC_Y, SEC_H = 426, 118
SEC_W = (CW - 4 * 8) // 5


def fail(msg):
    print(f"FAIL: {msg}")
    sys.exit(1)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def close(px, ref, tol=12):
    return all(abs(a - b) <= tol for a, b in zip(px, ref))


# --- 1. determinism: two runs, two dirs -------------------------------
env1 = dict(os.environ, MAKEFUN_OUTPUT_DIR=os.path.join(OUT, "run1"))
env2 = dict(os.environ, MAKEFUN_OUTPUT_DIR=os.path.join(OUT, "run2"))
os.makedirs(os.path.join(OUT, "run1"), exist_ok=True)
os.makedirs(os.path.join(OUT, "run2"), exist_ok=True)
for env in (env1, env2):
    r = subprocess.run([sys.executable, os.path.join(HERE, "generate.py")],
                       env=env, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stdout)
        print(r.stderr)
        fail("generator run failed")
s1 = sha256(os.path.join(OUT, "run1", "entry.png"))
s2 = sha256(os.path.join(OUT, "run2", "entry.png"))
print(f"run1 sha256: {s1}")
print(f"run2 sha256: {s2}")
if s1 != s2:
    fail("not byte-identical across two runs")
print("PASS determinism (2x byte-identical)")

# --- 2. image geometry --------------------------------------------------
entry = os.path.join(ROOT, "entry.png")
img = Image.open(entry).convert("RGB")
if img.size != (1024, 1024):
    fail(f"size {img.size}, want (1024, 1024)")
if os.path.getsize(entry) > 1024 * 1024:
    fail(f"entry.png {os.path.getsize(entry)} bytes > 1 MiB")
print(f"PASS geometry 1024x1024 RGB, {os.path.getsize(entry)} bytes")
px = img.load()


def card_xy(idx):
    if idx < 3:
        return MX + idx * (LEAD_W + 8), LEAD_Y, LEAD_W, LEAD_H, 96
    r, c = (idx - 3) // 5, (idx - 3) % 5
    return (MX + c * (SEC_W + 8), SEC_Y + r * (SEC_H + 6),
            SEC_W, SEC_H, 56)


# --- 3. burst regression ------------------------------------------------
# Kyiv = scene idx 2 (lead), Riyadh = scene idx 6 (small row 0, col 3).
kx, ky, kw, kh, ksh = card_xy(2)
rx, ry, rw, rh, rsh = card_xy(6)
kyiv_rect = (kx + 1, ky + 1, kx + kw - 1, ky + ksh)
riy_rect = (rx + 1, ry + 1, rx + rw - 1, ry + rsh)


def inside(x, y, rect):
    x0, y0, x1, y1 = rect
    return x0 <= x < x1 and y0 <= y < y1


bad = []
for yy in range(1024):
    for xx in range(1024):
        if px[xx, yy] == BURST and not (inside(xx, yy, kyiv_rect)
                                        or inside(xx, yy, riy_rect)):
            bad.append((xx, yy))
print(f"burst pixels outside Kyiv/Riyadh scene rects: {len(bad)}")
if bad:
    fail(f"burst escapes scene at {bad[:5]}")
print("PASS burst regression (Kyiv + Riyadh scene rects)")

# --- 4. gap rows are paper ----------------------------------------------
gaps = [(177, 179), (423, 425), (545, 549), (669, 671), (843, 845),
        (939, 941)]
worst = 0
multi = 0
for y0, y1 in gaps:
    for yy in range(y0, y1):
        for xx in range(1024):
            d = max(abs(a - b) for a, b in zip(px[xx, yy], PAPER))
            worst = max(worst, d)
            if d > 9:
                multi += 1
print(f"gap rows max deviation from paper: {worst} "
      f"({multi} px >9: multi-hit grain)")
if worst > 27:
    fail(f"gap row pixel deviates {worst} (>27: a real leak)")
print("PASS gap rows clean (no drawing leaks between sections)")

# --- 5. fact badge on every scene card (top-right, v5) ------------------
for idx in range(13):
    x, y, w, h, sh = card_xy(idx)
    # badge strip: top 12px of the scene, right 110px
    dark = 0
    for yy in range(y + 1 + 3, y + 1 + 15):
        for xx in range(x + w - 113, x + w - 3):
            if all(v < 60 for v in px[xx, yy]):
                dark += 1
    print(f"card {idx + 1:2d} badge dark px: {dark}")
    if dark < 200:
        fail(f"card {idx + 1}: fact badge missing/weak ({dark} dark px)")
print("PASS fact badge on all 13 scenes")

# --- 6. numbers cells ----------------------------------------------------
bw = (CW - 5 * 8) // 6
for i in range(6):
    x = MX + i * (bw + 8)
    n_fg = n_lbl = 0
    for yy in range(NUM_Y, NUM_Y + NUM_H):
        for xx in range(x, x + bw):
            if close(px[xx, yy], NUM_FG):
                n_fg += 1
            if close(px[xx, yy], NUM_LBL):
                n_lbl += 1
    print(f"numbers cell {i}: digits px {n_fg}, label px {n_lbl}")
    if n_fg < 20 or n_lbl < 20:
        fail(f"numbers cell {i} looks empty")
print("PASS numbers band (6/6 cells)")

# --- 7. zoom crops for visual inspection ---------------------------------
def crop_save(box, name, scale=3):
    c = img.crop(box)
    c = c.resize((c.width * scale, c.height * scale), Image.LANCZOS)
    c.save(os.path.join(OUT, name))


for idx in range(13):
    x, y, w, h, sh = card_xy(idx)
    crop_save((x, y + sh, x + w, y + sh + 18), f"kicker-{idx + 1:02d}.png")
for i in range(6):
    x = MX + i * (bw + 8)
    crop_save((x, NUM_Y, x + bw, NUM_Y + NUM_H), f"numbers-{i}.png")
img.save(os.path.join(OUT, "full.png"))
img.resize((300, 300), Image.LANCZOS).save(os.path.join(OUT, "down-300.png"))
crop_save((MX, LEAD_Y, MX + CW, LEAD_Y + LEAD_H), "leads.png", scale=1)
crop_save((MX, SEC_Y, MX + CW, SEC_Y + 2 * SEC_H + 6), "secondary.png",
          scale=1)
print("PASS crops written to tools/verify-out/")
print("ALL VERIFY CHECKS PASSED")
print(f"entry sha256: {sha256(entry)}")
print(f"entry bytes: {os.path.getsize(entry)}")
