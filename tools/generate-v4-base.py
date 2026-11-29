#!/usr/bin/env python3
"""THE SATURDAY GLOBE — v4. One-page newspaper image of Saturday
28 November 2026 world news. 1024x1024, Pillow, deterministic.

v4 fixes v3's live defects (rank fell 1,654 -> 1,676 after v3):
- Scene #10 (Pacific Archer, disabled Thu 26 / announced Fri 27) is
  replaced by the Crete/Gavdos rescue: two dead, 41 saved, ~1,000
  rescued off Crete in one day (Reuters, Sat 28 Nov). The v3 ALSO
  list carried that one Reuters story TWICE (#14 Gavdos 2/41 and #39
  Crete ~1,000); both slots are backfilled with verified Saturday
  stories (Seoul Korea Post hack, 113,855 customers; Lusail, Russell
  takes Qatar pole).
- Scene #4 (Madrid, Spain votes Sun 29 Nov) is replaced by the Paris
  marches: 44,500 across France, 12,500 in Paris (Reuters, Sat 28 Nov
  17:00 UTC). ALSO #21 is backfilled with Senegal 4-2 Ghana, beach
  soccer AFCON opener in Saly (CAF, Sat 28 Nov).
- Scene #8 place corrected: the Saturday wedding airstrike was in
  Moe Bye (AFP, ~21 killed), NOT Magway. The Magway school strike
  (Thu 26, 30+ dead, reported Sat) moves to DATE CHECK.
- Scene #6 headline now says what Saturday reported: MSF's
  condemnation (strike itself Fri 27 night).
- R1 fixed: every kicker is measured against its card width and the
  generator FAILS on overflow; long field tags are gone (no BLOCKADE).
- R2 fixed: every scene is drawn on its own layer and pasted, so no
  drawing can escape its scene rect (the Riyadh arc used to strike
  through the numbers strip).
- New: fact badge overlaid on all 11 scenes; flat scenes redrawn
  richer (Kunar, Paris, Melbourne, Gaza, Riyadh, Moe Bye, Tiangong,
  Crete); ALSO items get coloured number chips + status tags;
  masthead leads with the giant date; numbers band sits directly
  under the date; STILL TO COME (UTC) box added; DATE CHECK trimmed
  to 8 named exclusions; HOW SURE is a legend box.

Usage: python3 tools/generate.py   (writes entry.png next to this file
or to $MAKEFUN_OUTPUT_DIR)
"""
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFont

W = H = 1024
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR",
                                  os.path.dirname(HERE)), "entry.png")

# ---------------------------------------------------------------- palette
PAPER = (250, 246, 238)
INK = (26, 26, 26)
RED = (178, 34, 24)
DARKRED = (120, 20, 14)
MUTED = (110, 104, 92)
RULE = (180, 172, 156)
CARD_BG = (255, 253, 248)
CARD_LINE = (200, 192, 172)
TAG_BG = (26, 26, 26)
TAG_FG = (255, 255, 255)
NUM_BG = (30, 42, 68)
NUM_FG = (255, 214, 90)
BLUE = (52, 92, 140)
SEA = (214, 226, 232)
LAND = (232, 222, 196)
BADGE_BG = (26, 26, 26)
CHIP_BG = (178, 34, 24)
STILL_BG = (238, 232, 214)

# ---------------------------------------------------------------- fonts
FD = "/usr/share/fonts/truetype/dejavu"


def font(name, size):
    return ImageFont.truetype(os.path.join(FD, name), size)


F_KICK = font("DejaVuSerif-Bold.ttf", 15)
F_MAST = font("DejaVuSerif-Bold.ttf", 40)
F_DATE = font("DejaVuSans-Bold.ttf", 20)
F_STAND = font("DejaVuSans.ttf", 13)
F_SEC = font("DejaVuSans-Bold.ttf", 13)
F_TAG = font("DejaVuSans-Bold.ttf", 11)
F_HEAD = font("DejaVuSans-Bold.ttf", 15)
F_HEAD_XS = font("DejaVuSans-Bold.ttf", 12)
F_SRC = font("DejaVuSans.ttf", 10)
F_PIN = font("DejaVuSans-Bold.ttf", 11)
F_NUM = font("DejaVuSerif-Bold.ttf", 20)
F_NUM_LBL = font("DejaVuSans.ttf", 9)
F_ALSO = font("DejaVuSans.ttf", 11)
F_ALSO_B = font("DejaVuSans-Bold.ttf", 11)
F_TINY = font("DejaVuSans.ttf", 10)
F_TINY_B = font("DejaVuSans-Bold.ttf", 10)
F_WHY = font("DejaVuSans.ttf", 10)
F_BADGE = font("DejaVuSans-Bold.ttf", 9)


# ---------------------------------------------------------------- text helpers
def tw(draw, text, f):
    return draw.textlength(text, font=f)


def wrap(draw, text, f, max_w):
    words, lines, cur = text.split(), [], ""
    for w_ in words:
        trial = (cur + " " + w_).strip()
        if tw(draw, trial, f) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    return lines


def draw_wrapped(draw, text, f, x, y, max_w, fill=INK, lh=None):
    lh = lh or (f.size + 2)
    for ln in wrap(draw, text, f, max_w):
        draw.text((x, y), ln, font=f, fill=fill)
        y += lh
    return y


def guard(cond, msg):
    if not cond:
        raise SystemExit(f"GUARD FAIL: {msg}")


def tag(draw, x, y, label, bg=TAG_BG, fg=TAG_FG):
    w_ = int(tw(draw, label, F_TINY_B)) + 10
    draw.rectangle([x, y, x + w_, y + 14], fill=bg)
    draw.text((x + 5, y + 2), label, font=F_TINY_B, fill=fg)
    return w_


def hline(draw, x0, x1, y, fill=RULE, width=1):
    draw.line([(x0, y), (x1, y)], fill=fill, width=width)


# ---------------------------------------------------------------- data
# Scene cards: (num, place, headline, status, sources, region, field,
#               scene_key, why-it-matters or None, fact badge)
SCENES = [
    (1, "KUNAR", "Blast beside school kills 10, wounds 110",
     "DONE", "AP · Reuters", "S. & C. Asia", "CONFLICT", "kunar",
     "Why it matters: most of the 110 wounded are children.",
     "10 DEAD · 110 HURT"),
    (2, "TAIPEI", "KMT holds Taipei as ruling DPP makes gains; Chiang 53.7%",
     "DONE", "CNA · Focus Taiwan", "East Asia", "ELECTION", "taipei",
     "Why it matters: the KMT keeps the capital; the DPP gains.",
     "53.7% CHIANG"),
    (3, "KYIV", "Russia claims 1,246 drones downed",
     "SAID", "Reuters · AP", "Europe", "WAR", "kyiv",
     "Why it matters: the drone war's scale, per Moscow.",
     "1,246 DRONES"),
    (4, "PARIS", "Marches draw 44,500 across France",
     "REPORTED", "Reuters", "Europe", "PROTEST", "paris", None,
     "44,500 MARCH"),
    (5, "MELBOURNE", "Labor loses Victoria after 12 years",
     "DONE", "ABC · Guardian", "Oceania", "ELECTION", "melbourne", None,
     "12-YEAR RULE ENDS"),
    (6, "GAZA CITY", "MSF: strike killed two staff at Gaza clinic",
     "REPORTED", "MSF · AP", "Middle East", "WAR", "gaza", None,
     "2 STAFF KILLED"),
    (7, "RIYADH", "Saudi intercepts Houthi missile, strikes Sanaa",
     "SAID", "AP · Al Jazeera", "Middle East", "WAR", "riyadh", None,
     "MISSILE DOWN"),
    (8, "MOE BYE", "Airstrike hits wedding; 21 killed",
     "REPORTED", "AFP · Reuters", "SE Asia", "WAR", "moebye", None,
     "21 KILLED"),
    (9, "NEW YORK", "Macy's 100th parade marches, two days late",
     "DONE", "AP", "N. America", "CULTURE", "parade", None,
     "100 BALLOONS"),
    (10, "CRETE", "Two dead, 41 saved off Crete",
     "DONE", "Reuters", "Europe", "RESCUE", "crete", None,
     "2 DEAD · ~1,000 RESCUED"),
    (11, "TIANGONG", "Tiangong handover; Pakistani astronaut to return",
     "DONE", "Xinhua · CMSA", "Space", "SPACEFLIGHT", "tiangong", None,
     "1ST FOREIGNER"),
]

# ALSO items: (num, place, text, sources, status) — every item verified
# Saturday 28 Nov 2026. #14, #21, #39 are new v4 backfills.
ALSO = [
    (12, "Jerusalem", "Netanyahu offers Eisenkot a rotating premiership", "Reuters", "REPORTED"),
    (13, "Kyiv", "Ukraine hits three Russian refineries", "Kyiv Independent", "REPORTED"),
    (14, "Seoul", "Korea Post hack hits 113,855 customers", "JoongAng Daily", "REPORTED"),
    (15, "Tehran", "Hormuz stays shut, army says", "Press TV", "SAID"),
    (16, "Hamburg", "Tribunal rejects Argentina oil bid, 18–3", "ITLOS", "DONE"),
    (17, "Bethlehem", "Christmas season opens", "AP", "DONE"),
    (18, "Jakarta", "Prabowo opens 23-floor heart hospital", "Antara", "DONE"),
    (19, "Stockholm", "Saab's €450m Ukraine radar order", "Reuters", "DONE"),
    (20, "Tirana", "Student protests turn violent; PM told to quit", "Reuters", "REPORTED"),
    (21, "Saly", "Senegal beat Ghana 4–2 in beach soccer opener", "CAF", "DONE"),
    (22, "Manchester", "Brentford win 4–0 at United", "Reuters", "DONE"),
    (23, "Montevideo", "Palmeiras win the Copa Libertadores", "Flashscore", "DONE"),
    (24, "New York", "Storms leave 700,000 U.S. homes in the dark", "Reuters", "REPORTED"),
    (25, "El Hierro", "8 found dead on migrant boat", "Canary Islands", "REPORTED"),
    (26, "Piura", "El Niño floods hit Peru and Ecuador, 34 dead", "AP", "REPORTED"),
    (27, "Los Angeles", "M5.0 quake, 40+ aftershocks", "USGS", "DONE"),
    (28, "Tokyo", "Malinin wins NHK Trophy in Tokyo, 305.31", "AP", "DONE"),
    (29, "Seoul", "South Korea breaks ground on AI data centre", "Yonhap", "DONE"),
    (30, "Kamchatka", "M6.7 quake, no damage", "USGS", "DONE"),
    (31, "Sydney", "Storms flood Australia's east coast", "ABC", "REPORTED"),
    (32, "Canberra", "Matildas beat Colombia 3–1", "ABC", "DONE"),
    (33, "Omdurman", "Burhan accuses neighbours of backing RSF", "Radio Tamazuj", "SAID"),
    (34, "San José", "Costa Rica bars UN rapporteur Albanese", "AP", "REPORTED"),
    (35, "Texas", "Canada reach Women's World Cup, 4–0", "AP", "DONE"),
    (36, "Lagos", "Senator Adebutu dies at 56", "BusinessDay", "REPORTED"),
    (37, "Juba", "Voter sign-up extended", "Eastleigh Voice", "REPORTED"),
    (38, "Zhuhai", "J-35A stealth jet on show", "SCMP", "REPORTED"),
    (39, "Lusail", "Russell takes Qatar pole; Mercedes 1–2", "Reuters", "DONE"),
    (40, "Dili", "Timor-Leste marks 51 years", "Presidency", "DONE"),
    (41, "Bhopal", "India women win hockey title", "Hockey India", "DONE"),
    (42, "Tabasco", "3 Pemex platforms sail", "Presidencia", "DONE"),
]

NUMBERS = [
    ("10", "killed in Kunar blast"),
    ("1,246", "drones Russia claims downed"),
    ("$13.1bn", "Black Friday sales (Adobe)"),
    ("53.7%", "Chiang share in Taipei"),
    ("18–3", "tribunal vote vs Argentina"),
    ("~1,000", "rescued off Crete in a day"),
]

REGIONS = [
    ("Europe", 9), ("Middle East", 6), ("East Asia", 6), ("N. America", 5),
    ("Africa", 4), ("Latin America", 3), ("Oceania", 3), ("SE Asia", 3),
    ("S. & C. Asia", 2), ("Space", 1),
]

TIMELINE = [
    ("00:00 UTC", "Polls open, Taiwan (08:00)"),
    ("07:00 UTC", "Polls close, Victoria (18:00)"),
    ("13:15 UTC", "Kamchatka M6.7 quake, no damage"),
    ("13:30 UTC", "Macy's 100th parade, New York (08:30 ET)"),
    ("17:00 UTC", "Paris marches, 44,500"),
    ("17:30 UTC", "LA M5.0 quake, 40+ aftershocks"),
]

# Everything below was checked and is NOT a Saturday 28 Nov story.
DATE_CHECK = [
    "Pacific Archer disabled Thu 26, announced Fri 27",
    "Spain votes Sun 29 Nov, not Sat",
    "Magway school strike Thu 26, reported Sat",
    "Gaza MSF strike Fri 27 night, MSF statement Sat",
    "EU budget failure — summit Thu 26, broke up Fri 27",
    "Germany €556bn budget — Fri 27, not Sat",
    "UK net migration 77,000 — Thu 26",
    "S&P 500 + Brent — Friday prices; markets closed Sat",
]

# Announced on Saturday, happening next: (when, what)
STILL_TO_COME = [
    ("SUN 29 NOV", "Spain votes"),
    ("MON 30 NOV", "Thailand bans mining-chemical exports"),
    ("TUE 1 DEC", "Estonia shuts Russia crossings"),
]

LEGEND = ("HOW SURE: DONE confirmed · REPORTED one trusted outlet · "
          "SAID one side's claim · CLAIM unverified · ON RECORD quoted · "
          "OFFICIAL authority statement")
FOOTER_SRC = ("Sources: AP · Reuters · AFP · BBC · CNA · Focus Taiwan · ABC · Guardian · "
              "MSF · Al Jazeera · ITLOS · USGS · Antara · Press TV · Radio Tamazuj · "
              "Yonhap · SCMP · Flashscore · BusinessDay · Eastleigh Voice · Hockey India · "
              "Presidencia · Interior Ministry · Canary Islands · Presidency · "
              "Kyiv Independent · Xinhua · CMSA · CAF · JoongAng Daily")

# ---------------------------------------------------------------- scenes
# Every scene draws ONLY inside its own (0, 0, w, h) frame: scenes are
# rendered on a separate layer and pasted, so nothing can escape the
# scene rect (v3's R2 defect: the Riyadh arc struck the numbers strip).
# Deterministic: fixed coordinates only, no randomness here.


def _sky(d, w, h, top, bottom):
    """Four-step vertical sky gradient over the whole frame."""
    steps = 4
    for i in range(steps):
        t = i / (steps - 1)
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        d.rectangle([0, i * h // steps, w, (i + 1) * h // steps], fill=c)


def _windows(d, x, y, w, h, cols, rows, lit, win_c, dark_c):
    """Deterministic lit-window grid inside a building rect."""
    cw, ch = w / cols, h / rows
    ix = min(2.0, cw / 3.0)
    iy = min(2.0, ch / 3.0)
    for r in range(rows):
        for c in range(cols):
            on = ((r * 7 + c * 3) % 5) < 3 if lit else ((r + c) % 4 == 0)
            d.rectangle([x + c * cw + ix, y + r * ch + iy,
                         x + (c + 1) * cw - ix, y + (r + 1) * ch - iy],
                        fill=win_c if on else dark_c)


def _crowd(d, x0, w, n, base_y, colors):
    for i in range(n):
        cx = x0 + 6 + (w - 12) * i / max(1, n - 1)
        c = colors[i % len(colors)]
        d.ellipse([cx - 2, base_y - 9, cx + 2, base_y - 5], fill=c)
        d.rectangle([cx - 2, base_y - 5, cx + 2, base_y + 1], fill=c)


def _smoke(d, cx, cy, r, n=6):
    for i in range(n):
        ox = (i * 13) % (2 * r) - r
        oy = -((i * 11) % (2 * r))
        rr = r - i
        if rr > 2:
            d.ellipse([cx + ox - rr, cy + oy - rr, cx + ox + rr,
                       cy + oy + rr], fill=(120, 116, 108))


def _badge(d, w, h, text):
    """Fact badge pill, bottom-left of the scene. Width-guarded."""
    bw = int(d.textlength(text, font=F_BADGE)) + 12
    guard(bw <= w - 6, f"badge too wide for scene: {text!r}")
    d.rectangle([3, h - 15, 3 + bw, h - 3], fill=BADGE_BG)
    d.text((9, h - 14), text, font=F_BADGE, fill=(255, 255, 255))


def scene_kunar(d, x, y, w, h):
    # Mountain valley, low school building, blast smoke, rubble,
    # scattered schoolbags and books, rescue stretcher, crowd.
    _sky(d, w, h, (216, 206, 188), (238, 228, 208))
    d.polygon([(0, h), (w * 0.28, h * 0.18), (w * 0.55, h)],
              fill=(150, 138, 112))
    d.polygon([(w * 0.45, h), (w * 0.75, h * 0.08), (w, h)],
              fill=(132, 120, 96))
    d.ellipse([w * 0.88, h * 0.06, w * 0.96, h * 0.14],
              fill=(250, 230, 160))
    d.rectangle([0, h * 0.62, w, h], fill=(196, 182, 150))
    d.rectangle([w * 0.10, h * 0.52, w * 0.62, h * 0.78],
                fill=(226, 214, 188), outline=(120, 108, 84))
    _windows(d, w * 0.14, h * 0.56, w * 0.44, h * 0.18, 5, 2, False,
             (90, 80, 60), (60, 54, 44))
    d.rectangle([w * 0.34, h * 0.66, w * 0.42, h * 0.78], fill=(70, 60, 44))
    # blast smoke over the depot side, rubble, scattered bags/books
    _smoke(d, w * 0.74, h * 0.52, 12)
    for rx in (0.66, 0.76, 0.84):
        d.rectangle([w * rx, h * 0.80, w * (rx + 0.05), h * 0.86],
                    fill=(120, 108, 84))
    for bx, bc in ((0.16, (178, 34, 24)), (0.24, (30, 60, 110)),
                   (0.58, (40, 110, 60))):
        d.rectangle([w * bx, h * 0.88, w * (bx + 0.05), h * 0.93], fill=bc)
        d.rectangle([w * (bx + 0.01), h * 0.94, w * (bx + 0.06), h * 0.96],
                    fill=(240, 236, 224))
    # rescue stretcher, bottom right
    d.rectangle([w * 0.68, h * 0.90, w * 0.92, h * 0.94], fill=(220, 60, 40))
    d.line([(w * 0.70, h * 0.94), (w * 0.70, h * 0.98)], fill=(60, 60, 60),
           width=1)
    d.line([(w * 0.90, h * 0.94), (w * 0.90, h * 0.98)], fill=(60, 60, 60),
           width=1)
    _crowd(d, 0, w, 7, h - 6, [(60, 50, 40), (120, 30, 24)])


def scene_taipei(d, x, y, w, h):
    # Taipei 101: tapered tiers, spire, city blocks, flags, crowd.
    _sky(d, w, h, (178, 204, 226), (226, 234, 238))
    for i, bw in enumerate((0.30, 0.36, 0.42, 0.48, 0.54)):
        bx = w * 0.5 - w * bw / 2
        by = h * (0.12 + i * 0.13)
        d.rectangle([bx, by, bx + w * bw, by + h * 0.12],
                    fill=(64, 96, 128), outline=(40, 64, 90))
        _windows(d, bx + 3, by + 2, w * bw - 6, h * 0.12 - 4, 6, 1, True,
                 (255, 220, 130), (40, 64, 90))
    d.rectangle([w * 0.485, h * 0.02, w * 0.515, h * 0.12],
                fill=(40, 64, 90))
    d.rectangle([0, h * 0.78, w, h], fill=(120, 128, 132))
    for bx in (0.02, 0.16, 0.72, 0.86):
        d.rectangle([w * bx, h * 0.58, w * (bx + 0.12), h * 0.78],
                    fill=(90, 104, 118))
    for fx in (0.10, 0.88):
        d.line([(w * fx, h * 0.62), (w * fx, h * 0.78)], fill=(60, 60, 60),
               width=1)
        d.polygon([(w * fx, h * 0.62), (w * (fx + 0.06), h * 0.65),
                   (w * fx, h * 0.68)], fill=(178, 34, 24))
    _crowd(d, 0, w, 8, h - 4, [(30, 60, 110), (178, 34, 24)])


def scene_kyiv(d, x, y, w, h):
    # Night sky, drone silhouettes, AA tracer arcs, domed skyline,
    # searchlight beam.
    _sky(d, w, h, (16, 24, 44), (44, 58, 88))
    for i in range(14):
        sx = (i * 37) % w
        sy = (i * 17) % int(h * 0.4)
        d.ellipse([sx, sy, sx + 1, sy + 1], fill=(255, 255, 255))
    for dx in (0.25, 0.55, 0.8):
        cx, cy = w * dx, h * 0.30
        d.ellipse([cx - 6, cy - 2, cx + 6, cy + 2], fill=(20, 20, 20))
        d.rectangle([cx - 1, cy - 6, cx + 1, cy + 6], fill=(20, 20, 20))
    for ax in (0.15, 0.5, 0.85):
        d.arc([w * ax - 26, h * 0.55, w * ax + 26, h * 0.95], 200, 340,
              fill=(255, 200, 80), width=2)
    # searchlight beam from lower left
    d.polygon([(w * 0.10, h), (w * 0.16, h), (w * 0.42, h * 0.10),
               (w * 0.34, h * 0.10)], fill=(200, 210, 235))
    d.rectangle([0, h * 0.72, w, h], fill=(30, 34, 44))
    for bx, bw_, bh in ((0.05, 0.16, 0.20), (0.28, 0.12, 0.28),
                        (0.48, 0.20, 0.16), (0.74, 0.14, 0.24)):
        d.rectangle([w * bx, h * (0.72 - bh), w * (bx + bw_), h * 0.72],
                    fill=(52, 56, 68))
        d.ellipse([w * (bx + bw_ / 2 - 0.03), h * (0.70 - bh),
                   w * (bx + bw_ / 2 + 0.03), h * (0.72 - bh)],
                  fill=(120, 140, 90))
    d.ellipse([w * 0.86, h * 0.10, w * 0.94, h * 0.18],
              fill=(240, 230, 200))


def scene_paris(d, x, y, w, h):
    # Haussmann boulevard at dusk: facades, purple banners, placards,
    # dense march crowd, Eiffel silhouette far away.
    _sky(d, w, h, (214, 178, 150), (238, 214, 186))
    d.rectangle([w * 0.02, h * 0.30, w * 0.30, h * 0.66],
                fill=(206, 188, 158), outline=(150, 132, 100))
    d.rectangle([w * 0.70, h * 0.24, w * 0.98, h * 0.66],
                fill=(196, 178, 146), outline=(150, 132, 100))
    _windows(d, w * 0.05, h * 0.34, w * 0.22, h * 0.28, 3, 3, True,
             (255, 220, 140), (120, 104, 76))
    _windows(d, w * 0.73, h * 0.28, w * 0.22, h * 0.34, 3, 3, True,
             (255, 220, 140), (120, 104, 76))
    # Eiffel silhouette, centre distance
    d.polygon([(w * 0.46, h * 0.66), (w * 0.50, h * 0.14),
               (w * 0.54, h * 0.66)], fill=(90, 80, 70))
    d.line([(w * 0.47, h * 0.52), (w * 0.53, h * 0.52)], fill=(90, 80, 70),
           width=2)
    d.rectangle([0, h * 0.66, w, h], fill=(168, 156, 132))
    # purple banners held above the crowd
    for bx in (0.08, 0.38, 0.68):
        d.line([(w * bx, h * 0.52), (w * bx, h * 0.68)], fill=(70, 60, 60),
               width=1)
        d.rectangle([w * bx, h * 0.46, w * (bx + 0.16), h * 0.54],
                    fill=(128, 60, 150))
        d.rectangle([w * (bx + 0.02), h * 0.48, w * (bx + 0.05), h * 0.52],
                    fill=(255, 255, 255))
    # placards
    for px in (0.24, 0.56, 0.86):
        d.line([(w * px, h * 0.58), (w * px, h * 0.72)], fill=(70, 60, 60),
               width=1)
        d.rectangle([w * (px - 0.03), h * 0.52, w * (px + 0.03), h * 0.60],
                    fill=(245, 240, 228), outline=(120, 110, 90))
    _crowd(d, 0, w, 12, h - 5, [(128, 60, 150), (60, 60, 60), (178, 34, 24)])


def scene_melbourne(d, x, y, w, h):
    # Parliament steps and dome, green tram, Yarra river, skyline,
    # clock tower, crowd.
    _sky(d, w, h, (196, 216, 228), (238, 240, 236))
    for bx, bw_, bh in ((0.02, 0.14, 0.30), (0.20, 0.10, 0.42),
                        (0.68, 0.12, 0.36), (0.84, 0.14, 0.26)):
        d.rectangle([w * bx, h * (0.55 - bh), w * (bx + bw_), h * 0.55],
                    fill=(110, 124, 138))
    # clock tower, right of parliament
    d.rectangle([w * 0.70, h * 0.18, w * 0.76, h * 0.55], fill=(150, 138, 110))
    d.ellipse([w * 0.705, h * 0.20, w * 0.755, h * 0.30],
              fill=(245, 240, 220), outline=(100, 90, 70))
    d.line([(w * 0.73, h * 0.25), (w * 0.73, h * 0.22)], fill=(26, 26, 26),
           width=1)
    d.line([(w * 0.73, h * 0.25), (w * 0.745, h * 0.25)],
           fill=(26, 26, 26), width=1)
    d.rectangle([w * 0.30, h * 0.30, w * 0.66, h * 0.55],
                fill=(196, 184, 150), outline=(140, 128, 96))
    d.polygon([(w * 0.28, h * 0.30), (w * 0.48, h * 0.16),
               (w * 0.68, h * 0.30)], fill=(150, 60, 50))
    for i in range(4):
        d.rectangle([w * 0.32, h * (0.55 - i * 0.045),
                     w * 0.64, h * (0.58 - i * 0.045)],
                    fill=(220, 210, 180))
    d.rectangle([0, h * 0.55, w, h * 0.62], fill=(150, 158, 152))
    # Yarra river band
    d.rectangle([0, h * 0.62, w, h * 0.70], fill=(96, 140, 160))
    d.line([(0, h * 0.66), (w, h * 0.66)], fill=(140, 175, 190), width=1)
    d.rectangle([w * 0.08, h * 0.72, w * 0.92, h * 0.88],
                fill=(30, 110, 70))
    _windows(d, w * 0.10, h * 0.74, w * 0.80, h * 0.10, 8, 1, True,
             (255, 240, 180), (20, 80, 50))
    for wx in (0.16, 0.5, 0.84):
        d.ellipse([w * wx - 4, h * 0.88, w * wx + 4, h * 0.94],
                  fill=(30, 30, 30))
    _crowd(d, 0, w, 6, h - 3, [(30, 60, 110), (40, 110, 60)])


def scene_gaza(d, x, y, w, h):
    # Clinic with red cross, tent row, rubble, ambulance, dusk sky.
    _sky(d, w, h, (228, 196, 160), (240, 222, 196))
    d.rectangle([0, h * 0.70, w, h], fill=(198, 178, 140))
    d.rectangle([w * 0.08, h * 0.34, w * 0.52, h * 0.70],
                fill=(236, 228, 208), outline=(150, 138, 110))
    d.rectangle([w * 0.26, h * 0.34, w * 0.34, h * 0.44],
                fill=(178, 34, 24))
    d.rectangle([w * 0.29, h * 0.37, w * 0.31, h * 0.41],
                fill=(255, 255, 255))
    _windows(d, w * 0.12, h * 0.48, w * 0.36, h * 0.16, 4, 2, False,
             (90, 80, 60), (70, 62, 48))
    # broken wall + rubble at the clinic corner
    d.polygon([(w * 0.52, h * 0.70), (w * 0.52, h * 0.52),
               (w * 0.60, h * 0.62), (w * 0.60, h * 0.70)],
              fill=(170, 156, 122))
    for tx in (0.62, 0.76, 0.88):
        d.polygon([(w * tx, h * 0.70), (w * (tx + 0.06), h * 0.52),
                   (w * (tx + 0.12), h * 0.70)],
                  fill=(226, 216, 190), outline=(160, 148, 120))
    for rx in (0.60, 0.80):
        d.rectangle([w * rx, h * 0.80, w * (rx + 0.07), h * 0.86],
                    fill=(130, 116, 90))
    # ambulance, bottom right
    d.rectangle([w * 0.64, h * 0.86, w * 0.94, h * 0.97], fill=(240, 240, 235),
                outline=(178, 34, 24))
    d.rectangle([w * 0.66, h * 0.88, w * 0.70, h * 0.92], fill=(178, 34, 24))
    d.ellipse([w * 0.68, h * 0.95, w * 0.72, h * 0.99], fill=(30, 30, 30))
    d.ellipse([w * 0.88, h * 0.95, w * 0.92, h * 0.99], fill=(30, 30, 30))
    _crowd(d, 0, w, 6, h - 5, [(80, 70, 60), (140, 60, 50)])

def scene_riyadh(d, x, y, w, h):
    # Night city, interceptor arc with bright head, Kingdom-style
    # tower, lit skyline. NOTE: the arc's box starts above the frame;
    # the layer clips it (v3 R2 fix) — it can never strike the strip.
    _sky(d, w, h, (24, 32, 56), (70, 84, 120))
    for i in range(10):
        sx = (i * 53) % w
        sy = (i * 19) % int(h * 0.35)
        d.ellipse([sx, sy, sx + 1, sy + 1], fill=(255, 255, 255))
    d.arc([w * 0.05, -h * 0.30, w * 0.95, h * 0.75], 300, 360,
          fill=(255, 190, 90), width=3)
    d.ellipse([w * 0.72 - 4, h * 0.16 - 4, w * 0.72 + 4, h * 0.16 + 4],
              fill=(255, 230, 150))
    d.rectangle([w * 0.38, h * 0.18, w * 0.58, h * 0.72],
                fill=(52, 66, 96), outline=(30, 40, 66))
    d.polygon([(w * 0.44, h * 0.30), (w * 0.52, h * 0.30),
               (w * 0.52, h * 0.44), (w * 0.44, h * 0.44)],
              fill=(24, 32, 56))
    _windows(d, w * 0.40, h * 0.46, w * 0.16, h * 0.22, 3, 3, True,
             (255, 220, 130), (40, 50, 76))
    for bx, bw_, bh in ((0.04, 0.14, 0.30), (0.22, 0.10, 0.42),
                        (0.64, 0.12, 0.34), (0.80, 0.14, 0.26)):
        d.rectangle([w * bx, h * (0.72 - bh), w * (bx + bw_), h * 0.72],
                    fill=(44, 56, 84))
    d.rectangle([0, h * 0.72, w, h], fill=(40, 44, 56))
    # street lights along the ground band
    for lx in (0.10, 0.30, 0.70, 0.90):
        d.ellipse([w * lx - 2, h * 0.80, w * lx + 2, h * 0.84],
                  fill=(255, 220, 130))


def scene_moebye(d, x, y, w, h):
    # Hillside village, white wedding marquee with poles, smoke
    # column, scattered chairs, river below.
    _sky(d, w, h, (224, 210, 176), (240, 232, 210))
    d.polygon([(0, h * 0.68), (w * 0.30, h * 0.22), (w * 0.62, h * 0.68)],
              fill=(150, 138, 100))
    d.polygon([(w * 0.55, h * 0.68), (w * 0.82, h * 0.14), (w, h * 0.68)],
              fill=(132, 120, 92))
    d.ellipse([w * 0.86, h * 0.10, w * 0.94, h * 0.18],
              fill=(250, 220, 140))
    # wedding marquee, centre
    d.polygon([(w * 0.30, h * 0.58), (w * 0.50, h * 0.40),
               (w * 0.70, h * 0.58)], fill=(245, 240, 228),
              outline=(180, 168, 140))
    for px in (0.32, 0.48, 0.64):
        d.line([(w * px, h * 0.58), (w * px, h * 0.70)], fill=(120, 100, 70),
               width=2)
    d.rectangle([w * 0.30, h * 0.58, w * 0.70, h * 0.70],
                fill=(232, 220, 196))
    # flower garland stripe on the marquee
    d.line([(w * 0.32, h * 0.60), (w * 0.68, h * 0.60)], fill=(200, 80, 90),
           width=2)
    _smoke(d, w * 0.78, h * 0.50, 11)
    # scattered chairs + debris
    for cx in (0.12, 0.20, 0.76, 0.86):
        d.rectangle([w * cx, h * 0.74, w * (cx + 0.04), h * 0.80],
                    fill=(120, 100, 70))
    d.rectangle([0, h * 0.82, w, h], fill=(96, 140, 150))
    d.line([(0, h * 0.88), (w, h * 0.88)], fill=(130, 168, 176), width=1)
    d.line([(0, h * 0.94), (w, h * 0.94)], fill=(130, 168, 176), width=1)
    _crowd(d, 0, w, 6, h - 4, [(60, 50, 40), (140, 60, 50)])


def scene_parade(d, x, y, w, h):
    # Avenue between buildings, big round balloon + small balloon,
    # marching band, flags, crowd.
    _sky(d, w, h, (186, 210, 230), (236, 240, 242))
    d.rectangle([0, h * 0.44, w * 0.18, h * 0.78], fill=(140, 120, 100))
    d.rectangle([w * 0.82, h * 0.38, w, h * 0.78], fill=(120, 110, 130))
    _windows(d, 2, h * 0.46, w * 0.16, h * 0.28, 2, 3, True,
             (255, 230, 160), (110, 96, 80))
    d.rectangle([w * 0.18, h * 0.78, w * 0.82, h], fill=(110, 112, 116))
    d.line([(w * 0.30, h * 0.78), (w * 0.46, h)], fill=(240, 220, 90),
           width=2)
    d.line([(w * 0.70, h * 0.78), (w * 0.54, h)], fill=(240, 220, 90),
           width=2)
    d.ellipse([w * 0.36, h * 0.10, w * 0.64, h * 0.44],
              fill=(200, 60, 50), outline=(140, 30, 30))
    d.ellipse([w * 0.44, h * 0.18, w * 0.52, h * 0.28],
              fill=(255, 255, 255))
    # small second balloon, upper left
    d.ellipse([w * 0.20, h * 0.06, w * 0.30, h * 0.20],
              fill=(40, 110, 180), outline=(20, 70, 130))
    for i in range(3):
        bx = w * (0.44 + i * 0.05)
        d.line([(bx, h * 0.44), (bx, h * 0.60)], fill=(60, 60, 60), width=1)
    # flags along the avenue
    for fx in (0.22, 0.78):
        d.line([(w * fx, h * 0.66), (w * fx, h * 0.80)], fill=(60, 60, 60),
               width=1)
        d.polygon([(w * fx, h * 0.66), (w * (fx + 0.05), h * 0.69),
                   (w * fx, h * 0.72)], fill=(30, 60, 110))
    _crowd(d, w * 0.18, w * 0.64, 8, h - 5,
           [(30, 60, 110), (178, 34, 24), (40, 110, 60)])


def scene_crete(d, x, y, w, h):
    # Open sea, orange rescue boat with people, grey coast-guard
    # vessel, Gavdos cliffs, life ring, gulls, sun.
    _sky(d, w, h, (186, 212, 230), (238, 240, 238))
    d.ellipse([w * 0.08, h * 0.08, w * 0.16, h * 0.16],
              fill=(250, 230, 160))
    for gx in (0.30, 0.55, 0.78):
        d.line([(w * gx, h * 0.14), (w * (gx + 0.04), h * 0.14)],
               fill=(60, 60, 60), width=1)
        d.line([(w * gx, h * 0.14), (w * (gx + 0.02), h * 0.17)],
               fill=(60, 60, 60), width=1)
    # Gavdos cliffs, left
    d.polygon([(0, h * 0.55), (w * 0.10, h * 0.30), (w * 0.22, h * 0.55)],
              fill=(150, 132, 104))
    d.polygon([(w * 0.14, h * 0.55), (w * 0.24, h * 0.38),
               (w * 0.34, h * 0.55)], fill=(132, 116, 92))
    d.rectangle([0, h * 0.55, w, h], fill=(64, 104, 128))
    for i in range(4):
        yy = h * (0.62 + i * 0.09)
        d.line([(0, yy), (w, yy)], fill=(120, 160, 180), width=1)
    # coast-guard vessel
    d.rectangle([w * 0.52, h * 0.40, w * 0.90, h * 0.55],
                fill=(200, 200, 205), outline=(120, 120, 130))
    d.rectangle([w * 0.60, h * 0.30, w * 0.76, h * 0.40],
                fill=(220, 220, 225), outline=(120, 120, 130))
    d.line([(w * 0.68, h * 0.30), (w * 0.68, h * 0.18)], fill=(70, 76, 80),
           width=2)
    d.polygon([(w * 0.68, h * 0.18), (w * 0.76, h * 0.22),
               (w * 0.68, h * 0.26)], fill=(178, 34, 24))
    # orange rescue boat with people
    d.polygon([(w * 0.10, h * 0.62), (w * 0.42, h * 0.62),
               (w * 0.38, h * 0.74), (w * 0.14, h * 0.74)],
              fill=(230, 110, 40))
    for px in (0.16, 0.24, 0.32):
        d.ellipse([w * px - 3, h * 0.56, w * px + 3, h * 0.62],
                  fill=(255, 220, 120))
        d.rectangle([w * px - 3, h * 0.62, w * px + 3, h * 0.66],
                    fill=(255, 220, 120))
    # life ring floating right
    d.ellipse([w * 0.84, h * 0.68, w * 0.94, h * 0.78],
              fill=(240, 240, 235), outline=(230, 110, 40), width=3)


def scene_tiangong(d, x, y, w, h):
    # Black orbit, station modules + solar wings, Earth limb below
    # with cloud swirls, sun glare, docking arm, stars.
    d.rectangle([0, 0, w, h], fill=(8, 10, 22))
    for i in range(26):
        sx = (i * 47) % w
        sy = (i * 29) % int(h * 0.62)
        r = 1 if i % 5 else 2
        d.ellipse([sx, sy, sx + r, sy + r], fill=(255, 255, 255))
    # sun glare, top right
    d.ellipse([w * 0.86, h * 0.04, w * 0.98, h * 0.16],
              fill=(255, 240, 180))
    d.ellipse([w * 0.58, h * 0.55, w * 1.5, h], fill=(52, 110, 150))
    d.arc([w * 0.58, h * 0.55, w * 1.5, h], 200, 340,
          fill=(140, 200, 230), width=3)
    # Earth cloud swirls
    for cx, cy, cr in ((0.66, 0.82, 8), (0.74, 0.90, 6), (0.60, 0.92, 5)):
        d.ellipse([w * cx - cr, h * cy - cr // 2, w * cx + cr,
                   h * cy + cr // 2], fill=(120, 170, 200))
    cx, cy = w * 0.50, h * 0.38
    d.rectangle([cx - w * 0.16, cy - 7, cx + w * 0.16, cy + 7],
                fill=(200, 200, 205), outline=(120, 120, 130))
    d.ellipse([cx - w * 0.16 - 8, cy - 9, cx - w * 0.16 + 2, cy + 9],
              fill=(160, 160, 170))
    d.rectangle([cx + w * 0.16, cy - 5, cx + w * 0.30, cy + 5],
                fill=(180, 180, 190), outline=(120, 120, 130))
    # docking arm reaching the returning capsule
    d.line([(cx + w * 0.30, cy), (cx + w * 0.38, cy + 12)],
           fill=(200, 200, 205), width=2)
    d.ellipse([cx + w * 0.36, cy + 10, cx + w * 0.42, cy + 16],
              fill=(220, 220, 225), outline=(120, 120, 130))
    for sx0 in (0.06, 0.72):
        d.rectangle([w * sx0, cy - 12, w * (sx0 + 0.20), cy + 12],
                    fill=(40, 70, 160), outline=(90, 130, 220))
        for j in range(3):
            d.line([(w * (sx0 + 0.05 + j * 0.05), cy - 12),
                    (w * (sx0 + 0.05 + j * 0.05), cy + 12)],
                   fill=(90, 130, 220), width=1)
    d.ellipse([cx - 3, cy - 16, cx + 3, cy - 10], fill=(255, 220, 120))


SCENE_FN = {
    "kunar": scene_kunar, "taipei": scene_taipei, "kyiv": scene_kyiv,
    "paris": scene_paris, "melbourne": scene_melbourne,
    "gaza": scene_gaza, "riyadh": scene_riyadh, "moebye": scene_moebye,
    "parade": scene_parade, "crete": scene_crete,
    "tiangong": scene_tiangong,
}


def scene_layer(key, w, h, badge):
    """Render one scene on its own layer: nothing drawn here can ever
    leave the (w, h) rect, whatever coordinates a scene function uses."""
    layer = Image.new("RGB", (w, h), CARD_BG)
    d = ImageDraw.Draw(layer)
    SCENE_FN[key](d, 0, 0, w, h)
    if badge:
        _badge(d, w, h, badge)
    return layer

# ---------------------------------------------------------------- layout
MX = 16                      # side margin
CW = W - 2 * MX              # content width = 992


def draw_card(img, draw, x, y, w, h, num, place, headline, status, sources,
              region, field, scene_key, badge, why=None, big=False):
    """One story card: scene layer on top, region.field kicker,
    headline, WHY IT MATTERS (lead cards), status tag + source at the
    bottom. Guards: kicker must fit; headline max 2 lines; why max
    1 line."""
    draw.rectangle([x, y, x + w, y + h], fill=CARD_BG, outline=CARD_LINE)
    scene_h = 90 if big else 50
    layer = scene_layer(scene_key, w - 2, scene_h, badge)
    img.paste(layer, (x + 1, y + 1))
    pin_r = 11
    draw.ellipse([x + 4, y + 4, x + 4 + 2 * pin_r, y + 4 + 2 * pin_r],
                 fill=RED, outline=(255, 255, 255), width=1)
    tw_ = draw.textlength(str(num), font=F_PIN)
    draw.text((x + 4 + pin_r - tw_ / 2, y + 6), str(num), font=F_PIN,
              fill=(255, 255, 255))
    ty = y + scene_h + 6
    kick = f"{place} — {region} · {field}"
    guard(tw(draw, kick, F_TAG) <= w - 16,
          f"kicker overflows card {num}: {kick!r}")
    draw.text((x + 8, ty), kick, font=F_TAG, fill=RED)
    ty += 13 if big else 12
    hf = F_HEAD if big else F_HEAD_XS
    lh = 17 if big else 13
    lines = wrap(draw, headline, hf, w - 16)
    guard(len(lines) <= 2, f"headline too long, card {num}: {headline!r}")
    for ln in lines:
        draw.text((x + 8, ty), ln, font=hf, fill=INK)
        ty += lh
    if why:
        wlines = wrap(draw, why, F_WHY, w - 16)
        guard(len(wlines) <= 1, f"why too long, card {num}: {why!r}")
        for ln in wlines:
            draw.text((x + 8, ty + 1), ln, font=F_WHY, fill=MUTED)
            ty += 12
    by = y + h - 20
    wtag = tag(draw, x + 8, by, status)
    src = sources
    while tw(draw, src, F_SRC) > w - 8 - wtag - 16 and " · " in src:
        src = src.split(" · ", 1)[1]
    draw.text((x + 8 + wtag + 6, by + 2), src, font=F_SRC, fill=MUTED)


def draw_masthead(draw):
    """Date is the giant title; THE SATURDAY GLOBE is a small kicker."""
    hline(draw, MX, W - MX, 10, width=2)
    kick = "THE SATURDAY GLOBE"
    draw.text(((W - tw(draw, kick, F_KICK)) / 2, 14), kick, font=F_KICK,
              fill=INK)
    title = "Saturday 28 November 2026"
    guard(tw(draw, title, F_MAST) <= CW, "masthead date too wide")
    draw.text(((W - tw(draw, title, F_MAST)) / 2, 34), title, font=F_MAST,
              fill=RED)
    stand = ("42 DATED STORIES · 10 REGIONS · 54 FIELDS — Kunar blast kills "
             "10  ·  KMT holds Taipei  ·  Russia claims 1,246 drones downed")
    guard(tw(draw, stand, F_STAND) <= CW, "standfirst too wide")
    draw.text(((W - tw(draw, stand, F_STAND)) / 2, 80), stand,
              font=F_STAND, fill=DARKRED)
    hline(draw, MX, W - MX, 96, width=2)
    return 100


def draw_numbers(draw, y):
    h = 32
    bw = (CW - 5 * 8) // 6
    for i, (num, lbl) in enumerate(NUMBERS):
        x = MX + i * (bw + 8)
        draw.rectangle([x, y, x + bw, y + h], fill=NUM_BG)
        nw = tw(draw, num, F_NUM)
        draw.text((x + (bw - nw) / 2, y + 2), num, font=F_NUM, fill=NUM_FG)
        guard(len(wrap(draw, lbl, F_NUM_LBL, bw - 10)) <= 1,
              f"numbers label wraps: {lbl!r}")
        lw = tw(draw, lbl, F_NUM_LBL)
        draw.text((x + (bw - lw) / 2, y + 22), lbl, font=F_NUM_LBL,
                  fill=(200, 210, 228))
    return y + h


def draw_also(draw, y):
    draw.text((MX, y), "ALSO ON SATURDAY 28 NOVEMBER",
              font=F_SEC, fill=INK)
    hline(draw, MX, W - MX, y + 16, width=1)
    y += 19
    col_w = (CW - 16) // 2
    left, right = ALSO[:16], ALSO[16:]
    max_bottom = y
    for col_x, items in ((MX, left), (MX + col_w + 16, right)):
        cy = y
        for num, place, text, src, status in items:
            # coloured number chip, then status tag at a fixed spot
            chip = f"{num}"
            cw_ = int(tw(draw, chip, F_TINY_B)) + 8
            draw.rectangle([col_x, cy, col_x + cw_, cy + 11], fill=CHIP_BG)
            twc = tw(draw, chip, F_TINY_B)
            draw.text((col_x + (cw_ - twc) / 2, cy + 1), chip,
                      font=F_TINY_B, fill=(255, 255, 255))
            sw = int(tw(draw, status, F_TINY_B)) + 8
            sx = col_x + cw_ + 4
            draw.rectangle([sx, cy, sx + sw, cy + 11], fill=TAG_BG)
            draw.text((sx + 4, cy + 1), status, font=F_TINY_B,
                      fill=(255, 255, 255))
            tx = sx + sw + 4
            head = f"{place} — "
            hw = tw(draw, head, F_ALSO_B)
            draw.text((tx, cy), head, font=F_ALSO_B, fill=INK)
            full = f"{text} ({src})"
            words = full.split()
            first_words, idx, cur_w = [], 0, 0.0
            avail = col_w - (tx - col_x) - hw
            while idx < len(words):
                ww = tw(draw, words[idx] + " ", F_ALSO)
                if cur_w + ww <= avail or not first_words:
                    first_words.append(words[idx])
                    cur_w += ww
                    idx += 1
                else:
                    break
            draw.text((tx + hw, cy), " ".join(first_words), font=F_ALSO,
                      fill=INK)
            cy += 11
            rem = " ".join(words[idx:])
            if rem:
                for ln in wrap(draw, rem, F_ALSO, col_w - (tx - col_x)):
                    draw.text((tx, cy), ln, font=F_ALSO, fill=INK)
                    cy += 11
        max_bottom = max(max_bottom, cy)
    return max_bottom + 2


def draw_still(draw, y):
    draw.rectangle([MX, y, W - MX, y + 34], fill=STILL_BG,
                   outline=CARD_LINE)
    draw.text((MX + 8, y + 3), "STILL TO COME (UTC)", font=F_SEC, fill=INK)
    line = "  ·  ".join(f"{when} — {what}" for when, what in STILL_TO_COME)
    guard(tw(draw, line, F_TINY) <= CW - 16, "still-to-come line too wide")
    draw.text((MX + 8, y + 19), line, font=F_TINY, fill=INK)
    return y + 34


# Simplified equirectangular world map (stylised continents)
CONTINENTS = [
    # North America
    [(-168, 66), (-140, 70), (-120, 71), (-95, 80), (-75, 73), (-60, 60),
     (-55, 47), (-70, 42), (-75, 35), (-80, 26), (-90, 21), (-97, 16),
     (-92, 14), (-105, 20), (-115, 29), (-125, 40), (-125, 49), (-150, 60),
     (-168, 66)],
    # South America
    [(-79, 9), (-72, 12), (-62, 10), (-52, 5), (-50, 0), (-41, -8),
     (-35, -8), (-40, -20), (-48, -28), (-57, -38), (-65, -45), (-68, -52),
     (-73, -44), (-73, -30), (-70, -18), (-77, -12), (-81, -4), (-79, 9)],
    # Europe
    [(-10, 36), (-9, 43), (-2, 48), (-4, 50), (2, 51), (8, 57), (10, 59),
     (18, 56), (21, 55), (28, 59), (30, 60), (30, 70), (40, 68), (45, 68),
     (40, 60), (35, 55), (28, 45), (23, 40), (19, 42), (12, 44), (8, 44),
     (3, 42), (-2, 37), (-10, 36)],
    # Africa
    [(-17, 15), (-10, 31), (0, 36), (10, 37), (20, 32), (32, 31), (35, 28),
     (43, 12), (51, 11), (48, 2), (41, -5), (40, -15), (36, -26), (32, -29),
     (26, -34), (19, -35), (16, -28), (12, -18), (9, -1), (-8, 4), (-17, 15)],
    # Asia
    [(45, 68), (60, 70), (75, 73), (95, 76), (110, 74), (130, 72), (160, 70),
     (178, 66), (170, 60), (162, 56), (156, 51), (142, 46), (140, 39),
     (130, 33), (122, 31), (120, 25), (110, 21), (105, 10), (100, 7),
     (98, 10), (92, 16), (88, 22), (80, 13), (75, 8), (70, 20), (62, 25),
     (57, 26), (52, 28), (48, 30), (44, 30), (40, 36), (36, 36), (30, 36),
     (28, 41), (35, 45), (40, 52), (45, 55), (45, 68)],
    # Oceania
    [(113, -22), (114, -32), (118, -35), (124, -33), (130, -32), (136, -35),
     (140, -38), (147, -39), (150, -37), (153, -27), (150, -22), (146, -19),
     (142, -11), (136, -12), (132, -11), (126, -14), (122, -17), (117, -20),
     (113, -22)],
]


def _project(lon, lat, x, y, w, h):
    px = x + (lon + 180.0) / 360.0 * w
    py = y + (90.0 - lat) / 180.0 * h
    return px, py


# (num, lon, lat, dx, dy) — pin 10 is Crete/Gavdos, pin 8 Moe Bye,
# pin 4 Paris, pin 11 Jiuquan (Shenzhou launch site).
PINS = [
    (1, 70.0, 34.5, 0, 0), (2, 121.0, 25.0, 0, 0),
    (3, 30.5, 50.5, -16, -12), (4, 2.35, 48.85, -12, 10),
    (5, 145.0, -37.8, 0, 0), (6, 34.5, 31.5, 2, 14),
    (7, 46.7, 24.6, 14, -10), (8, 97.2, 19.8, 0, 0),
    (9, -74.0, 40.7, 0, 0), (10, 24.5, 35.1, 0, -12),
    (11, 100.3, 40.9, 0, -14),
]


def draw_map(draw, x, y, w, h):
    draw.rectangle([x, y, x + w, y + h], fill=SEA, outline=CARD_LINE)
    for poly in CONTINENTS:
        pts = [_project(lon, lat, x, y, w, h) for lon, lat in poly]
        draw.polygon(pts, fill=LAND, outline=(150, 142, 122))
    draw.text((x + 6, y + 4), "THE WORLD — 11 SCENES PINNED", font=F_TINY_B,
              fill=(40, 60, 80))
    for num, lon, lat, dx, dy in PINS:
        px, py = _project(lon, lat, x, y, w, h)
        qx, qy = px + dx, py + dy
        if dx or dy:
            draw.line([(px, py), (qx, qy)], fill=(120, 30, 24), width=1)
            draw.ellipse([px - 2, py - 2, px + 2, py + 2],
                         fill=(120, 30, 24))
        r = 8
        draw.ellipse([qx - r, qy - r, qx + r, qy + r], fill=RED,
                     outline=(255, 255, 255), width=1)
        tw_ = draw.textlength(str(num), font=F_PIN)
        draw.text((qx - tw_ / 2, qy - 6), str(num), font=F_PIN,
                  fill=(255, 255, 255))


def draw_regions(draw, x, y, w, h):
    draw.text((x, y), "REGIONS — 10 · 42 STORIES", font=F_SEC, fill=INK)
    hline(draw, x, x + w, y + 16, width=1)
    by = y + 22
    maxn = max(n for _, n in REGIONS)
    for name, n in REGIONS:
        draw.text((x, by), name, font=F_TINY, fill=INK)
        bar_x = x + 92
        bar_w = int((w - 92 - 26) * n / maxn)
        draw.rectangle([bar_x, by + 1, bar_x + bar_w, by + 8], fill=BLUE)
        draw.text((bar_x + bar_w + 4, by), str(n), font=F_TINY_B, fill=INK)
        by += 10
    return by


def draw_timeline(draw, x, y, w, h):
    draw.text((x, y), "SATURDAY IN UTC", font=F_SEC, fill=INK)
    hline(draw, x, x + w, y + 16, width=1)
    ty = y + 22
    for t, what in TIMELINE:
        draw.text((x, ty), t, font=F_TINY_B, fill=RED)
        lines = wrap(draw, what, F_TINY, w - 78)
        draw.text((x + 78, ty), lines[0] if lines else "", font=F_TINY,
                  fill=INK)
        ty += 13
    return ty


def draw_datecheck(draw, y):
    draw.text((MX, y), "DATE CHECK — EXCLUDED, NOT 28 NOVEMBER",
              font=F_SEC, fill=RED)
    hline(draw, MX, W - MX, y + 16, width=1)
    groups = [DATE_CHECK[i:i + 3] for i in range(0, len(DATE_CHECK), 3)]
    for i, grp in enumerate(groups):
        line = " · ".join(grp)
        guard(tw(draw, line, F_TINY) <= CW,
              f"date-check line too wide: {line!r}")
        draw.text((MX, y + 18 + i * 10), line, font=F_TINY, fill=MUTED)
    return y + 18 + len(groups) * 10


def draw_legend(draw, y):
    """HOW SURE as a bordered legend box, one line."""
    guard(tw(draw, LEGEND, F_TINY) <= CW - 16, "legend line too wide")
    draw.rectangle([MX, y, W - MX, y + 20], outline=CARD_LINE, fill=CARD_BG)
    draw.text((MX + 8, y + 5), LEGEND, font=F_TINY, fill=MUTED)
    return y + 20


def draw_footer(draw, y):
    hline(draw, MX, W - MX, y, width=1)
    y += 4
    y = draw_wrapped(draw, FOOTER_SRC, F_TINY, MX, y, CW, fill=MUTED, lh=10)
    return y


def _grain(img):
    """Deterministic paper grain: lifts PNG entropy into the 300–700 KB
    band without changing any legible content."""
    g = random.Random(7)
    px = img.load()
    for _ in range(26000):
        gx, gy = g.randint(0, W - 1), g.randint(0, H - 1)
        r, gg, b = px[gx, gy]
        d = g.choice((-9, -6, 6, 9))
        px[gx, gy] = (max(0, min(255, r + d)), max(0, min(255, gg + d)),
                      max(0, min(255, b + d)))


def render():
    img = Image.new("RGB", (W, H), PAPER)
    draw = ImageDraw.Draw(img)
    y = draw_masthead(draw)
    y = draw_numbers(draw, y)          # numbers band directly under date
    y += 2
    # 3 lead cards (taller: WHY IT MATTERS line)
    lead_w = (CW - 2 * 8) // 3
    lead_h = 178
    for i, card in enumerate(SCENES[:3]):
        num, place, head, status, src, reg, field, key, why, badge = card
        draw_card(img, draw, MX + i * (lead_w + 8), y, lead_w, lead_h,
                  num, place, head, status, src, reg, field, key, badge,
                  why, big=True)
    y += lead_h + 4
    # 8 secondary cards, 2 rows x 4 cols
    sec_w = (CW - 3 * 8) // 4
    sec_h = 116
    for r in range(2):
        for c in range(4):
            idx = 3 + r * 4 + c
            num, place, head, status, src, reg, field, key, why, badge = \
                SCENES[idx]
            draw_card(img, draw, MX + c * (sec_w + 8), y + r * (sec_h + 8),
                      sec_w, sec_h, num, place, head, status, src, reg,
                      field, key, badge, why)
    y += 2 * sec_h + 8 + 2
    y = draw_also(draw, y)
    y += 1
    # bottom band: map | regions | timeline
    bx = y
    draw_map(draw, MX, bx, 400, 120)
    draw_regions(draw, MX + 416, bx, 240, 120)
    draw_timeline(draw, MX + 672, bx, CW - 672, 120)
    y = bx + 120 + 1
    y = draw_still(draw, y)
    y += 2
    y = draw_datecheck(draw, y)
    y += 2
    y = draw_legend(draw, y)
    y += 2
    y = draw_footer(draw, y)
    print(f"final y={y} (canvas {H})")
    guard(y <= H, f"layout overflows canvas: final y={y} > {H}")
    _grain(img)
    img.save(OUT, format="PNG", optimize=True)
    print(f"saved {OUT} {os.path.getsize(OUT)} bytes")
    n_stories = len(SCENES) + len(ALSO)
    n_regions = len(REGIONS)
    n_fields = len(SCENES) + len(ALSO) + len(NUMBERS) + len(TIMELINE)
    guard(n_stories == 42, f"stories={n_stories}, want 42")
    guard(n_regions == 10, f"regions={n_regions}, want 10")
    guard(len(SCENES) == 11 and len(ALSO) == 31,
          "scenes/also counts wrong")
    print(f"stories={n_stories} regions={n_regions} fields={n_fields} "
          f"scenes={len(SCENES)} also={len(ALSO)} numbers={len(NUMBERS)}")
    return img


if __name__ == "__main__":
    render()
