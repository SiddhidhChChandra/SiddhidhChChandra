from PIL import Image
from collections import deque
from pathlib import Path
import math, random

ROOT = Path.cwd()
DIST = ROOT / "profile-dist"
DIST.mkdir(exist_ok=True)

# One continuous retro fire simulation. The left and right GIFs are crops
# of a single global canvas and therefore never repeat or drift out of sync.
import numpy as np

PANEL_W, H, SCALE, FRAMES = 84, 275, 4, 48
W = PANEL_W * 3
rng = np.random.default_rng(20261219)

# Doom-style heat propagation: hot fuel at the bottom cools as it rises.
# Horizontal drift is biased left, with turbulent sideways displacement.
heat = np.zeros((H, W), dtype=np.float32)
palette = np.array([
    [0,0,2], [3,1,5], [8,2,10], [16,3,16], [29,4,23],
    [48,5,31], [70,7,42], [94,9,54], [120,12,68],
    [148,16,84], [177,22,103], [204,31,125],
    [229,48,151], [247,79,177], [255,124,203],
    [255,181,226], [255,226,241], [255,250,252]
], dtype=np.uint8)

left_frames, right_frames = [], []
for frame in range(FRAMES):
    # Multiple simulation steps per displayed frame create fluid rising motion.
    for _ in range(5):
        heat[-1, :] = rng.uniform(185, 255, W)
        heat[-2, :] = np.maximum(heat[-2, :], rng.uniform(145, 235, W))
        new = np.zeros_like(heat)
        # Each cell inherits heat from below with cooling and slight lateral wind.
        for y in range(H - 1):
            wind = (rng.random(W) * 3.0).astype(np.int32)
            src = (np.arange(W) + wind - 1) % W  # drift left/up
            cooling = rng.uniform(5.0, 26.0, W)
            new[y, :] = np.maximum(0, heat[y+1, src] - cooling)
        heat = new

    # Add smoky black gaps and flickering highlights without breaking flame shape.
    display = heat.copy()
    smoke = rng.random((H, W)) < 0.055
    display[smoke] *= rng.uniform(0.12, 0.42, smoke.sum())
    hot = (display > 218) & (rng.random((H, W)) > 0.72)
    display[hot] = np.minimum(255, display[hot] + 35)
    idx = np.clip((display / 255.0 * (len(palette)-1)).astype(np.int16), 0, len(palette)-1)
    rgb = Image.fromarray(palette[idx], "RGB")

    # A single continuous canvas: side windows are not mirrored or duplicated.
    left = rgb.crop((0, 0, PANEL_W, H)).resize((PANEL_W*SCALE, H*SCALE), Image.Resampling.NEAREST)
    right = rgb.crop((2*PANEL_W, 0, 3*PANEL_W, H)).resize((PANEL_W*SCALE, H*SCALE), Image.Resampling.NEAREST)
    left_frames.append(left)
    right_frames.append(right)

for frames, name in [(left_frames, "pixel-fire-left.gif"), (right_frames, "pixel-fire-right.gif")]:
    frames[0].save(DIST/name, save_all=True, append_images=frames[1:], duration=85,
                   loop=0, disposal=2, optimize=False)

# Clean Dante source GIF: remove only near-black matte pixels connected to frame edges,
# preserve the dark silhouette, then encode every frame against one shared palette.
src_path = ROOT / "dante-snake-slash.gif"
if not src_path.exists():
    raise SystemExit("Missing dante-snake-slash.gif source.")
src = Image.open(src_path)
rgba_frames, durations = [], []
for i in range(getattr(src,"n_frames",1)):
    src.seek(i)
    frame = src.convert("RGBA")
    w,h = frame.size
    pix = frame.load()
    seen = bytearray(w*h)
    q = deque()
    def add(x,y):
        idx=y*w+x
        if not seen[idx]:
            r,g,b,a=pix[x,y]
            if a and max(r,g,b) <= 9:
                seen[idx]=1; q.append((x,y))
    for x in range(w):
        add(x,0); add(x,h-1)
    for y in range(h):
        add(0,y); add(w-1,y)
    while q:
        x,y=q.popleft()
        for nx,ny in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            if 0<=nx<w and 0<=ny<h: add(nx,ny)
    for idx,connected in enumerate(seen):
        if connected:
            x=idx%w; y=idx//w
            pix[x,y]=(0,0,0,0)
    rgba_frames.append(frame)
    durations.append(src.info.get("duration",120))

# Composite every frame onto the same dark oxblood canvas.
# Opaque frames + a shared palette + disposal=1 prevent transparent-black flashes.
samples=[]
for fr in rgba_frames:
    rgb=Image.new("RGB",fr.size,(8,3,8))
    rgb.paste(fr.convert("RGB"),mask=fr.getchannel("A"))
    samples.append(rgb)
sheet=Image.new("RGB",(samples[0].width, samples[0].height*len(samples)),(8,3,8))
for i,im in enumerate(samples): sheet.paste(im,(0,i*im.height))
global_pal=sheet.quantize(colors=256,method=Image.Quantize.FASTOCTREE)
palette=global_pal.getpalette()[:]
palette=palette+[0]*(768-len(palette))
pal_img=Image.new("P",(1,1)); pal_img.putpalette(palette)
encoded=[]
for rgb in samples:
    p=rgb.quantize(palette=pal_img,dither=Image.Dither.NONE)
    p.putpalette(palette)
    encoded.append(p)
encoded[0].save(DIST/"dante-snake-slash-clean.gif",save_all=True,append_images=encoded[1:],
                duration=durations,loop=0,disposal=1,optimize=False)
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
bg[(yy % 32 == 0), :, :] = (bg[(yy % 32 == 0), :, :] * 0.82).astype(np.uint8)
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
