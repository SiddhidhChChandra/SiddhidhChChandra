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

# Prepare transparent Dante frames for the animated header accent.
src_path = ROOT / "dante-snake-slash.gif"
if not src_path.exists():
    raise SystemExit("Missing dante-snake-slash.gif source.")
src = Image.open(src_path)
rgba_frames = []
dante_durations = []
for frame_no in range(getattr(src, "n_frames", 1)):
    src.seek(frame_no)
    fr = src.convert("RGBA")
    fw, fh = fr.size
    px = fr.load()
    visited = bytearray(fw * fh)
    q = deque()
    def enqueue(x, y):
        idx = y * fw + x
        if visited[idx]:
            return
        r, g, b, a = px[x, y]
        if a and max(r, g, b) <= 10:
            visited[idx] = 1
            q.append((x, y))
    for x in range(fw):
        enqueue(x, 0)
        enqueue(x, fh-1)
    for y in range(fh):
        enqueue(0, y)
        enqueue(fw-1, y)
    while q:
        x, y = q.popleft()
        for nx, ny in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if 0 <= nx < fw and 0 <= ny < fh:
                enqueue(nx, ny)
    for idx, transparent in enumerate(visited):
        if transparent:
            px[idx % fw, idx // fw] = (0, 0, 0, 0)
    rgba_frames.append(fr)
    dante_durations.append(src.info.get("duration", 100))

# Refined animated name banner: one consistent premium typeface, restrained
# oxblood lighting, no blocky skyline. Dante appears as a subtle animated accent.
from PIL import ImageDraw, ImageFont

BW, BH = 1200, 300
font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf"
small_path = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
try:
    name_font = ImageFont.truetype(font_path, 78)
    small_font = ImageFont.truetype(small_path, 14)
    sub_font = ImageFont.truetype(small_path, 15)
except OSError:
    name_font = ImageFont.load_default()
    small_font = name_font
    sub_font = name_font

# Split banner: oxblood red on the LEFT for the name, pure near-black
# on the RIGHT for Dante. A crisp diagonal seam ties both halves together.
yy, xx = np.mgrid[0:BH, 0:BW]
split = 900
left_t = np.clip(xx / float(split), 0, 1)
red_stops = np.array([[105, 5, 22], [145, 7, 29], [178, 10, 38], [205, 16, 48]], dtype=np.float32)
red_pos = left_t * (len(red_stops)-1)
red_lo = np.floor(red_pos).astype(int)
red_hi = np.minimum(red_lo+1, len(red_stops)-1)
red_mix = (red_pos-red_lo)[...,None]
red_bg = red_stops[red_lo]*(1-red_mix)+red_stops[red_hi]*red_mix
black_bg = np.zeros((BH, BW, 3), dtype=np.float32)
black_bg[:] = (4, 3, 6)
# Red glow remains entirely on the name side; Dante's side stays black.
red_glow = np.exp(-(((xx-560)/360.0)**2 + ((yy-145)/210.0)**2))[:,:,None]
red_bg = np.clip(red_bg + red_glow*np.array([30, 2, 7], dtype=np.float32), 0, 255)
bg = np.where((xx < split)[:,:,None], red_bg, black_bg).astype(np.uint8)
base_banner = Image.fromarray(bg, "RGB")
bd = ImageDraw.Draw(base_banner, "RGBA")
# Slanted seam between the two halves.
bd.polygon([(870,0),(925,0),(865,300),(810,300)], fill=(0,0,0,100))
bd.line((925,0,865,300), fill=(255,65,88,150), width=2)
bd.text((72,62), "DEVELOPER  /  PROFILE", font=small_font, fill=(255,205,213,255))
bd.text((74,238), "COMPUTER SCIENCE   //   AI   //   GENAI", font=sub_font, fill=(255,190,201,255))
bd.line((74,256,790,256), fill=(255,90,112,190), width=2)
bd.line((74,260,420,260), fill=(255,160,170,130), width=1)

# Use the cleaned Dante frames already prepared above, cropped to a compact accent.
dante_rgba = rgba_frames
def make_dante_accent(index):
    src = dante_rgba[index % len(dante_rgba)]
    # Fit without distortion and preserve transparency around Dante.
    target_w, target_h = 205, 250
    scale = min(target_w/src.width, target_h/src.height)
    size = (max(1,int(src.width*scale)), max(1,int(src.height*scale)))
    return src.resize(size, Image.Resampling.LANCZOS)

def wordmark_frame(count, cursor_on=True, frame_index=0):
    im = base_banner.copy()
    d = ImageDraw.Draw(im)
    full = "MICHAEL CHOPRA"
    visible = full[:max(0,min(count,len(full)))]
    x, baseline = 72, 168
    d.text((x,baseline), visible, font=name_font, fill=(255,226,234), anchor="ls",
           stroke_width=1, stroke_fill=(91,9,31))
    box = d.textbbox((x,baseline), visible, font=name_font, anchor="ls")
    end_x = box[2]
    if cursor_on:
        d.rounded_rectangle((end_x+9,91,end_x+16,174), radius=2, fill=(255,105,145))
    accent = make_dante_accent(frame_index)
    ax = 965
    ay = (BH-accent.height)//2
    # Dark transparent-looking backing keeps the Dante cutout integrated with banner.
    d.rounded_rectangle((940,22,1180,278), radius=8, fill=(4,2,6,190), outline=(164,30,65,120), width=2)
    im.paste(accent,(ax+(205-accent.width)//2,ay),accent.getchannel("A"))
    return im

frames, durations = [], []
for n in range(1,15):
    frames.append(wordmark_frame(n, True, n*2)); durations.append(110)
for blink in range(8):
    frames.append(wordmark_frame(14, blink % 2 == 0, 28+blink*2)); durations.append(160)
frames.append(wordmark_frame(14, False, 48)); durations.append(1500)
frames[0].save(DIST/"animated-name-banner.gif", save_all=True, append_images=frames[1:],
               duration=durations, loop=0, disposal=2, optimize=True)

snake = ROOT / "dist" / "github-contribution-grid-snake.svg"
if snake.exists():
    (DIST / snake.name).write_bytes(snake.read_bytes())
print("Generated two pixel-wave GIFs and cleaned Dante GIF.")
