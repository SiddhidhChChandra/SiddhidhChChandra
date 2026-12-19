from PIL import Image
from collections import deque
from pathlib import Path
import math, random

ROOT = Path.cwd()
DIST = ROOT / "profile-dist"
DIST.mkdir(exist_ok=True)

# One continuous, full-height retro fire simulation. Both panels are crops
# from the same scrolling canvas, so the visible flames stay connected in motion.
import numpy as np

PANEL_W, H, SCALE, FRAMES = 84, 350, 4, 48
W = PANEL_W * 3
rng = np.random.default_rng(20261219)
palette = np.array([
    [1,0,3], [5,1,8], [12,2,14], [23,3,21], [39,4,29],
    [58,5,39], [80,7,51], [105,10,65], [132,14,82],
    [160,19,101], [187,27,122], [211,40,145],
    [232,61,169], [249,91,191], [255,130,210],
    [255,177,229], [255,219,242], [255,249,253]
], dtype=np.uint8)

# Fixed spatial noise gives flame tongues; temporal scrolling moves the whole field left.
coarse = rng.random((H, W), dtype=np.float32)
medium = rng.random((H, W), dtype=np.float32)
fine = rng.random((H, W), dtype=np.float32)
left_frames, right_frames = [], []
Y = np.linspace(0, 1, H, dtype=np.float32)[:, None]  # 0 top, 1 bottom

for frame in range(FRAMES):
    shift = frame * 5
    xs = (np.arange(W) + shift) % W
    a = coarse[:, xs]
    b = medium[:, (xs + frame * 2) % W]
    c = fine[:, (xs + frame * 3) % W]

    # Irregular rising tongues with different heights and moving tips.
    turbulence = (a - .5) * .22 + (b - .5) * .18 + (c - .5) * .10
    tongues = (.5 + .5*np.sin(xs[None,:]*.052 - frame*.20 + Y*9.0))
    tongues2 = (.5 + .5*np.sin(xs[None,:]*.113 + frame*.14 - Y*13.0))
    tip_height = .08 + .28*tongues + .16*tongues2 + turbulence*.55
    inside_flame = np.clip((Y - tip_height) * 2.8 + .16, 0, 1)
    # Keep visible flame texture throughout the panel, with dark smoky breaks.
    glow = .12 + .60*inside_flame + .16*Y + turbulence
    smoke = np.clip((a*.58 + b*.42 - .55) * 1.8, 0, .48)
    glow *= (1.0 - smoke)
    # Hot cores and occasional white sparks, concentrated in the flame body.
    cores = np.clip((inside_flame - .58) * 1.7, 0, .30) * (c > .42)
    glow = np.clip(glow + cores, 0, 1)
    white_hot = (glow > .82) & (c > .79) & (Y > .35)
    glow[white_hot] = np.clip(glow[white_hot] + .14, 0, 1)

    idx = np.clip((glow * (len(palette)-1)).astype(np.int16), 0, len(palette)-1)
    rgb = Image.fromarray(palette[idx], "RGB")
    left = rgb.crop((0, 0, PANEL_W, H)).resize((PANEL_W*SCALE, H*SCALE), Image.Resampling.NEAREST)
    right = rgb.crop((2*PANEL_W, 0, 3*PANEL_W, H)).resize((PANEL_W*SCALE, H*SCALE), Image.Resampling.NEAREST)
    left_frames.append(left)
    right_frames.append(right)

for frames, name in [(left_frames, "pixel-fire-left.gif"), (right_frames, "pixel-fire-right.gif")]:
    frames[0].save(DIST/name, save_all=True, append_images=frames[1:], duration=85,
                   loop=0, disposal=2, optimize=False)

# Animated typewriter wordmark for the top of the profile.
# Recreates the existing oxblood banner and reveals MICHAEL CHOPRA character by character.
from PIL import ImageDraw, ImageFont

BW, BH = 1200, 300
try:
    font_main = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf", 91)
    font_script = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerifCondensed-BoldItalic.ttf", 77)
    font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 15)
    font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", 17)
except OSError:
    font_main = ImageFont.load_default()
    font_script = ImageFont.load_default()
    font_small = font_main
    font_sub = font_main

# Fixed banner background: dark oxblood gradient, pixel skyline and tiny sparks.
yy, xx = np.mgrid[0:BH, 0:BW]
t = xx / float(BW-1)
stops = np.array([[5,5,7],[22,7,14],[75,11,32],[169,22,59],[237,49,89]], dtype=np.float32)
pos = t * (len(stops)-1)
lo = np.floor(pos).astype(int)
hi = np.minimum(lo+1, len(stops)-1)
mix = (pos-lo)[...,None]
bg = (stops[lo]*(1-mix)+stops[hi]*mix).astype(np.uint8)
# subtle scanline/pixel texture
bg[yy[:, 0] % 32 == 0, :, :] = (bg[yy[:, 0] % 32 == 0, :, :] * 0.82).astype(np.uint8)
base_banner = Image.fromarray(bg, "RGB")
bd = ImageDraw.Draw(base_banner, "RGBA")
for x,y,w,h in [(96,78,12,12),(132,110,8,8),(740,54,10,10),(812,82,8,8),(1036,44,12,12),(1120,96,8,8),(920,218,10,10),(1080,194,12,12)]:
    bd.rectangle((x,y,x+w,y+h), fill=(255,107,138,170))
bd.polygon([(0,210),(96,210),(96,194),(160,194),(160,222),(224,222),(224,190),(288,190),(288,204),(352,204),(352,168),(416,168),(416,190),(480,190),(480,152),(544,152),(544,177),(608,177),(608,137),(672,137),(672,165),(736,165),(736,119),(800,119),(800,145),(864,145),(864,105),(928,105),(928,130),(992,130),(992,85),(1056,85),(1056,110),(1120,110),(1120,70),(1200,70),(1200,300),(0,300)], fill=(8,5,12,180))
bd.text((78,75), "DEVELOPER / PROFILE", font=font_small, fill=(255,195,208,255), spacing=7)
bd.text((82,222), "COMPUTER SCIENCE  //  AI  //  GENAI", font=font_sub, fill=(255,195,208,255))
for x in (82,102,122,142):
    bd.rectangle((x,246,x+12,258), fill=(255,85,121,255))

def text_width(draw, value, font):
    return draw.textbbox((0,0), value, font=font)[2]

def wordmark_frame(count, cursor_on=True):
    im = base_banner.copy()
    d = ImageDraw.Draw(im)
    first = "MICHAEL"[:min(count,7)]
    second_count = max(0, count-7)
    second = "CHOPRA"[:min(second_count,6)]
    x1, y = 75, 158
    d.text((x1,y), first, font=font_main, fill=(255,154,176), anchor="ls", stroke_width=1, stroke_fill=(62,5,23))
    x2 = 485
    if second:
        d.text((x2,y), second, font=font_script, fill=(255,241,244), anchor="ls", stroke_width=1, stroke_fill=(80,8,28))
    end_x = x2 + text_width(d, second, font_script) if second else x1 + text_width(d, first, font_main)
    if cursor_on:
        d.rectangle((end_x+7, 88, end_x+13, 165), fill=(255,224,234))
    d.line((80,180,780,180), fill=(255,85,121), width=2)
    d.line((80,186,430,186), fill=(255,178,194,120), width=1)
    return im

frames, durations = [], []
# Type each character in sequence, then blink cursor and hold the completed name.
for n in range(14):
    frames.append(wordmark_frame(n+1, True)); durations.append(105)
for blink in range(8):
    frames.append(wordmark_frame(13, blink % 2 == 0)); durations.append(170)
frames.append(wordmark_frame(13, False)); durations.append(1500)
frames[0].save(DIST/"animated-name-banner.gif", save_all=True, append_images=frames[1:],
               duration=durations, loop=0, disposal=2, optimize=True)

snake = ROOT / "dist" / "github-contribution-grid-snake.svg"
if snake.exists():
    (DIST / snake.name).write_bytes(snake.read_bytes())
print("Generated two pixel-wave GIFs and cleaned Dante GIF.")
