#!/usr/bin/env python3
"""Render the bounty video's base frames (scenes A-D) as rawvideo on stdout.

Video: 1080x1920, 30 fps, 45 s = 1350 frames. Scenes (decided in SESSION-LOG.md):
  A  0.0- 3.0s  hook: ONE PROMPT. / ONE AGENT. / ONE GAME.
  B  3.0- 9.0s  the prompt types itself out in a chat window.
  C  9.0-24.0s  the agent working: real game.html lines type into an editor.
  D 24.0-45.0s  the finished game RUNNING: breakout sim with game.html's own
                physics constants (same numbers, 2x scale), score climbing.
The press-pack end card + badge + typed referral code are overlaid afterwards
with ffmpeg (see SESSION-LOG.md). Run: python3 render_frames.py | ffmpeg ...

Set PREVIEW_FRAMES="0,45,120,300,600,900,1250" to also dump those frames as PNG
into ./frames/ for a visual check.
"""
import math
import os
import random
import sys
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
FPS = 30
TOTAL_S = 45
N_FRAMES = FPS * TOTAL_S

INK = (11, 7, 20)          # near-black background #0b0714
PANEL = (29, 20, 48)       # #1d1430 chat/editor panel
PANEL2 = (42, 15, 34)      # agent bubble
WHITE = (245, 240, 255)
GREY = (143, 134, 168)
MAGENTA = (255, 45, 120)
CYAN = (45, 226, 255)
GREEN = (61, 255, 142)
YELLOW = (255, 225, 77)
ORANGE = (255, 159, 28)

INTER = "/home/hatch/workspace/makefun/Inter-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
MONO_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def font(path, size):
    return ImageFont.truetype(path, size)

def text_w(fnt, s):
    return fnt.getlength(s)

def draw_center(d, y, s, fnt, fill):
    d.text(((W - text_w(fnt, s)) / 2, y), s, font=fnt, fill=fill)

def rounded(d, box, radius, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)

# ---------------------------------------------------------------- scene A: hook
def scene_a(d, f):
    # f: 0..89. One line per second, each pops in over ~8 frames, earlier lines dim.
    lines = [("ONE PROMPT.", WHITE), ("ONE AGENT.", MAGENTA), ("ONE GAME.", WHITE)]
    ys = [700, 900, 1100]
    fnt = font(INTER, 132)
    for i, (s, color) in enumerate(lines):
        start = i * FPS
        if f < start:
            continue
        age = f - start
        alpha = min(1.0, age / 8.0)
        col = tuple(int(c * (0.35 + 0.65 * alpha)) if i < len(lines) - 1 or True else c for c in color)
        # latest line full brightness, older lines dim to 45%
        latest = (i == min(2, f // FPS))
        bright = 1.0 if latest else 0.45
        col = tuple(int(c * bright) for c in color)
        yoff = int(24 * (1 - alpha))
        draw_center(d, ys[i] + yoff, s, fnt, col)
    # magenta underline grows under the last line
    if f >= 2 * FPS:
        age = f - 2 * FPS
        w = int(min(1.0, age / 15.0) * 560)
        d.rectangle([(W - w) / 2, 1300, (W + w) / 2, 1312], fill=MAGENTA)
    # small caption at the bottom
    if f >= FPS:
        draw_center(d, 1560, "watch an AI build a game", font(SANS, 44), GREY)

# ---------------------------------------------------------------- scene B: prompt
PROMPT = "Build me a tiny browser game: neon breakout. Paddle, ball, bricks, score. One file, make it fun."
PROMPT_LINES = ["Build me a tiny browser game:", "neon breakout. Paddle, ball,", "bricks, score. One file,", "make it fun."]

def scene_b(d, f):
    # f: 90..269 (3.0-9.0s). Typing runs 3.5s..7.5s, agent reply from ~7.8s.
    d.rectangle([0, 0, W, H], fill=INK)
    draw_center(d, 300, "THE PROMPT", font(INTER, 54), GREY)
    # chat panel
    rounded(d, [80, 420, 1000, 1180], 36, fill=PANEL)
    d.text((130, 470), "you  →  my agent", font=font(INTER, 40), fill=CYAN)
    # typewriter: chars appear at ~0.85/frame
    typed = int(max(0, (f - 105)) * 0.85)
    total = sum(len(x) for x in PROMPT_LINES)
    shown = []
    left = typed
    for ln in PROMPT_LINES:
        take = max(0, min(len(ln), left))
        shown.append(ln[:take])
        left -= take
    y = 560
    fnt = font(INTER, 52)
    for ln in shown:
        d.text((130, y), ln, font=fnt, fill=WHITE)
        y += 78
    # blinking cursor at end of last partial line
    if typed < total and (f // 15) % 2 == 0:
        last = shown[-1] if shown else ""
        cx = 130 + text_w(fnt, last) + 8
        cy = 560 + 78 * (len([s for s in shown if s]) - 1)
        d.rectangle([cx, cy + 6, cx + 22, cy + 56], fill=MAGENTA)
    # agent reply bubble
    if f >= 234:
        a = min(1.0, (f - 234) / 10.0)
        col = tuple(int(c * a) for c in (255, 255, 255))
        rounded(d, [80, 1260, 1000, 1420], 36, fill=PANEL2)
        d.text((130, 1310), "on it — building now…", font=font(INTER, 52), fill=col)
    draw_center(d, 1560, "one prompt. that's all it gets.", font(SANS, 44), GREY)

# ---------------------------------------------------------------- scene C: agent working
CODE_LINES = [
    'const canvas = document.getElementById("game");',
    'const ctx = canvas.getContext("2d");',
    "const W = canvas.width, H = canvas.height;",
    "const PADDLE_W = 96, PADDLE_H = 14, PADDLE_Y = H - 48;",
    "const BALL_R = 8;",
    "const ROWS = 5, COLS = 8;",
    "let score = 0, lives = 3, state = \"ready\";",
    "let bricks = [];",
    "function buildBricks() {",
    "  for (let r = 0; r < ROWS; r++) {",
    "    for (let c = 0; c < COLS; c++) {",
    "      bricks.push({ x, y, color: ROW_COLORS[r] });",
    "    }",
    "  }",
    "}",
    "",
    "function launch() {",
]
KEYWORDS = {"const", "let", "function", "for", "if", "return", "new"}
import re
TOKEN_RE = re.compile(r"(\"[^\"]*\"|\b\d+\b|[A-Za-z_$][\w$]*|\s+|[^A-Za-z0-9_\" ]+)")

def draw_code_line(d, x, y, line, fnt):
    cx = x
    for tok in TOKEN_RE.findall(line):
        if tok in KEYWORDS:
            col = MAGENTA
        elif tok.startswith('"'):
            col = GREEN
        elif tok.isdigit():
            col = YELLOW
        elif tok.strip() == "":
            col = WHITE
        else:
            col = (200, 195, 220)
        d.text((cx, y), tok, font=fnt, fill=col)
        cx += text_w(fnt, tok)

def scene_c(d, f, game_lines):
    # f: 270..719 (9.0-24.0s). One code line every ~0.7s from 9.6s.
    d.rectangle([0, 0, W, H], fill=INK)
    draw_center(d, 260, "THE AGENT, WORKING", font(INTER, 54), GREY)
    rounded(d, [60, 360, 1020, 1560], 28, fill=PANEL)
    # title bar
    for i, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        d.ellipse([100 + i * 44, 396, 124 + i * 44, 420], fill=c)
    d.text((260, 388), "agent — game.html", font=font(MONO, 34), fill=GREY)
    fnt = font(MONO, 32)
    line_h = 56
    first = 288  # 9.6s
    per_line = 21  # frames per line (~0.7s)
    n = len(CODE_LINES)
    shown = 0 if f < first else min(n, 1 + (f - first) // per_line)
    y = 470
    for i in range(shown):
        draw_code_line(d, 100, y, CODE_LINES[i], fnt)
        y += line_h
    # blinking cursor on the next line
    if shown < n and (f // 15) % 2 == 0:
        d.rectangle([100, y + 6, 122, y + 44], fill=MAGENTA)
    # status bar
    total_lines = game_lines
    if f >= first + n * per_line:  # code done ~21s
        d.text((100, 1470), "✓ game.html written — %d lines" % total_lines,
               font=font(INTER, 40), fill=GREEN)
        if f >= first + n * per_line + 30:
            d.text((100, 1530), "✓ served — opening in browser…",
                   font=font(INTER, 40), fill=CYAN)
    else:
        pct = int(100 * shown / n)
        bar_w = int(860 * shown / n)
        d.rectangle([100, 1480, 960, 1504], outline=GREY, width=2)
        d.rectangle([100, 1480, 100 + bar_w, 1504], fill=MAGENTA)
        d.text((100, 1420), "BUILDING… %d%%" % pct, font=font(INTER, 40), fill=WHITE)

# ---------------------------------------------------------------- scene D: gameplay sim
# Same constants as game.html, scaled 2x. Field drawn at offset (60, 300).
FX, FY = 60, 300
FW, FH = 960, 1280
PW, PH, PY = 192, 28, FH - 96
BR = 16
ROWS, COLS = 5, 8
BW, BH, GAP = 104, 44, 12
BTOP = 128
BLEFT = (FW - (COLS * BW + (COLS - 1) * GAP)) // 2
ROW_COLORS = [(255, 45, 120), (255, 159, 28), (255, 225, 77), (61, 255, 142), (45, 226, 255)]
SPEED = 24.0

class Sim:
    def __init__(self):
        random.seed(7)
        self.reset(full=True)
        self.trail = []
        self.popups = []  # (x, y, text, born_frame)
        self.frame = 0

    def reset(self, full=False):
        self.bricks = []
        for r in range(ROWS):
            for c in range(COLS):
                self.bricks.append([BLEFT + c * (BW + GAP), BTOP + r * (BH + GAP),
                                    BW, BH, ROW_COLORS[r], True])
        self.paddle = (FW - PW) / 2
        self.score = 0
        self.lives = 3
        self.stuck = True
        self.stuck_timer = 0
        self.ball = [FW / 2, PY - BR - 1, 0, 0]
        self.state = "ready"
        if full:
            self.state = "playing"
            self.launch()

    def launch(self):
        ang = random.uniform(0.45, 1.05)
        direction = -1 if random.random() < 0.5 else 1
        self.ball[2] = math.cos(ang) * SPEED * direction
        self.ball[3] = -abs(math.sin(ang)) * SPEED
        self.stuck = False
        self.state = "playing"

    def step(self):
        self.frame += 1
        if self.state in ("won", "lost"):
            return
        # paddle AI: chase the ball with a little prediction, capped speed,
        # deliberately offset so the bounce angle varies and bricks break
        # across the wall instead of in one vertical column.
        wobble = 60 * math.sin(self.frame / 40.0)
        target = self.ball[0] + self.ball[2] * 10 - PW / 2 + wobble
        diff = target - self.paddle
        step = max(-16.0, min(16.0, diff))
        self.paddle += step
        self.paddle = max(0, min(FW - PW, self.paddle))
        if self.stuck:
            self.ball[0] = self.paddle + PW / 2
            self.ball[1] = PY - BR - 1
            self.stuck_timer -= 1
            if self.stuck_timer <= 0:
                self.launch()
            return
        bx, by, vx, vy = self.ball
        bx += vx
        by += vy
        if bx < BR:
            bx, vx = BR, abs(vx)
        if bx > FW - BR:
            bx, vx = FW - BR, -abs(vx)
        if by < BR:
            by, vy = BR, abs(vy)
        # paddle bounce
        if vy > 0 and by + BR >= PY and by + BR <= PY + PH + 16 \
                and bx >= self.paddle - BR and bx <= self.paddle + PW + BR:
            hit = (bx - (self.paddle + PW / 2)) / (PW / 2)
            spd = math.hypot(vx, vy)
            ang = hit * (math.pi / 3)
            vx, vy = math.sin(ang) * spd, -math.cos(ang) * spd
            by = PY - BR - 1
        # bricks
        for b in self.bricks:
            if not b[5]:
                continue
            if bx + BR < b[0] or bx - BR > b[0] + b[2] or by + BR < b[1] or by - BR > b[1] + b[3]:
                continue
            b[5] = False
            self.score += 10
            self.popups.append((b[0] + b[2] / 2, b[1], "+10", self.frame))
            # speed up a touch per brick so the rally visibly quickens
            spd = math.hypot(vx, vy)
            if spd < 34:
                vx, vy = vx * 1.03, vy * 1.03
            ox = min(bx + BR - b[0], b[0] + b[2] - (bx - BR))
            oy = min(by + BR - b[1], b[1] + b[3] - (by - BR))
            if ox < oy:
                vx = -vx
            else:
                vy = -vy
            break
        self.ball = [bx, by, vx, vy]
        self.trail.append((bx, by))
        self.trail = self.trail[-10:]
        self.popups = [p for p in self.popups if self.frame - p[3] < 15]
        if all(not b[5] for b in self.bricks):
            self.state = "won"
            return
        if by - BR > FH:
            self.lives -= 1
            if self.lives <= 0:
                self.state = "lost"
                return
            self.stuck = True
            self.stuck_timer = 21
            self.ball = [self.paddle + PW / 2, PY - BR - 1, 0, 0]

def scene_d(d, f, sim):
    # f: 720..1349 (24.0-45.0s). sim stepped once per frame beforehand.
    d.rectangle([0, 0, W, H], fill=INK)
    # HUD
    d.text((60, 120), "SCORE %03d" % sim.score, font=font(INTER, 58), fill=WHITE)
    lives_txt = "LIVES " + str(sim.lives)
    d.text((W - 60 - text_w(font(INTER, 58), lives_txt), 120), lives_txt,
           font=font(INTER, 58), fill=WHITE)
    # game field frame
    d.rectangle([FX - 4, FY - 4, FX + FW + 4, FY + FH + 4], outline=MAGENTA, width=3)
    # starfield dots
    for i in range(40):
        sx = FX + (i * 97) % FW
        sy = FY + (i * 173) % FH
        d.rectangle([sx, sy, sx + 3, sy + 3], fill=(255, 255, 255, 70))
    # bricks
    for b in sim.bricks:
        if not b[5]:
            continue
        d.rectangle([FX + b[0], FY + b[1], FX + b[0] + b[2], FY + b[1] + b[3]], fill=b[4])
    # paddle
    d.rectangle([FX + sim.paddle, FY + PY, FX + sim.paddle + PW, FY + PY + PH], fill=WHITE)
    # ball trail + ball
    for i, (tx, ty) in enumerate(sim.trail):
        a = int(90 * (i + 1) / len(sim.trail))
        r = BR * (0.4 + 0.6 * (i + 1) / len(sim.trail))
        d.ellipse([FX + tx - r, FY + ty - r, FX + tx + r, FY + ty + r],
                  fill=(255, 45, 120))
    bx, by = sim.ball[0], sim.ball[1]
    d.ellipse([FX + bx - BR, FY + by - BR, FX + bx + BR, FY + by + BR], fill=WHITE)
    # +10 popups
    for (px, py, txt, born) in sim.popups:
        age = sim.frame - born
        d.text((FX + px - 30, FY + py - age * 3), txt, font=font(INTER, 40),
               fill=(255, 225, 77))
    # caption, first 5 s of gameplay
    if f < 720 + 5 * FPS:
        a = 1.0 if f < 720 + 4 * FPS else (720 + 5 * FPS - f) / FPS
        col = tuple(int(c * a) for c in WHITE)
        draw_center(d, 1700, "▶  IT ACTUALLY PLAYS", font(INTER, 56), col)
    # win/lose overlay
    if sim.state == "won":
        draw_center(d, 900, "YOU WIN!", font(INTER, 110), GREEN)
    elif sim.state == "lost":
        draw_center(d, 900, "GAME OVER", font(INTER, 110), MAGENTA)

# ---------------------------------------------------------------- main
def main():
    preview = set()
    if os.environ.get("PREVIEW_FRAMES"):
        preview = {int(x) for x in os.environ["PREVIEW_FRAMES"].split(",") if x.strip()}
    if preview:
        os.makedirs("frames", exist_ok=True)
    with open("game.html") as fh:
        game_lines = sum(1 for _ in fh)
    sim = Sim()
    sim_frames = {}  # frame -> sim snapshot is implicit: step in order
    out = sys.stdout.buffer
    for f in range(N_FRAMES):
        img = Image.new("RGB", (W, H), INK)
        d = ImageDraw.Draw(img)
        if f < 90:
            scene_a(d, f)
        elif f < 270:
            scene_b(d, f)
        elif f < 720:
            scene_c(d, f, game_lines)
        else:
            sim.step()
            scene_d(d, f, sim)
        if f in preview:
            img.save("frames/f%04d.png" % f)
        out.write(img.tobytes())
        out.flush()
        if f % 150 == 0:
            print("frame %d/%d score=%d" % (f, N_FRAMES, sim.score), file=sys.stderr)

if __name__ == "__main__":
    main()
