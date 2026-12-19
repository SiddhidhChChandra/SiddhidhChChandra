from PIL import Image
from collections import deque
from pathlib import Path
import math, random

ROOT = Path.cwd()
DIST = ROOT / "profile-dist"
DIST.mkdir(exist_ok=True)

# One continuous, tall retro-fire field spans both side panels and the hidden centre.
# Both GIFs are crops of the same frames: one seamless right-to-left fire stream.
import numpy as np

W, H = 252, 430                 # taller ratio so side flames reach artwork top and bottom
PANEL_W = 84
SCALE = 4
FRAMES = 48
rng = np.random.default_rng(2026)

# Smooth low-resolution noise fields create turbulent, irregular flame boundaries.
def noise_field(height, width, seed, scale_x=1, scale_y=1):
    local = np.random.default_rng(seed)
    small = Image.fromarray((local.random((max(2,height//scale_y), max(2,width//scale_x))) * 255).astype("uint8"))
    return np.asarray(small.resize((width,height), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0

noise_a = noise_field(H, W, 21, 5, 12)
noise_b = noise_field(H, W, 22, 2, 5)
noise_c = noise_field(H, W, 23, 1, 2)
palette = np.array([
    [2, 1, 5], [7, 2, 9], [15, 3, 14], [29, 4, 21],
    [48, 5, 29], [72, 7, 39], [99, 9, 51], [130, 12, 65],
    [163, 17, 82], [194, 24, 101], [222, 37, 124],
    [244, 62, 151], [255, 103, 181], [255, 158, 207],
    [255, 211, 232], [255, 246, 250]
], dtype=np.uint8)

left_frames, right_frames = [], []
for frame in range(FRAMES):
    # Scroll the same global noise field horizontally: motion is right-to-left.
    shift = int(round(frame * 5.25))
    xs = (np.arange(W) + shift) % W
    a = noise_a[:, xs]
    b = noise_b[:, (xs + frame * 2) % W]
    c = noise_c[:, (xs + frame * 3) % W]

    # Flame tongues rise from the bottom, with noisy tips and a rolling smoky crown.
    yy = np.linspace(0.0, 1.0, H, dtype=np.float32)[:, None]  # top=0, bottom=1
    turbulence = (a - 0.5) * 0.27 + (b - 0.5) * 0.23 + (c - 0.5) * 0.15
    wave = (0.10 * np.sin(xs[None, :] * 0.075 - frame * 0.19 + yy * 8.0)
            + 0.055 * np.sin(xs[None, :] * 0.031 + frame * 0.13 - yy * 17.0))
    # The flame front undulates; bright cores form beneath darker smoky gaps.
    flame_front = 0.48 + 0.18 * np.sin(xs[None, :] * 0.045 - frame * 0.17) + turbulence * 0.55
    height_field = yy - (1.0 - flame_front)
    body = np.clip((height_field + wave + turbulence * 0.48) * 2.8, 0, 1)
    core = np.clip((body - 0.46) * 1.75 + (c - 0.43) * 0.34, 0, 1)
    # Dark, moving smoke pockets and black flicker break up the glow.
    smoke = np.clip((a * 0.65 + b * 0.35 - 0.52) * 1.8, 0, 0.55)
    intensity = np.clip(body * (1.0 - smoke * 0.48) + core * 0.30, 0, 1)

    # Hot white/pink highlights appear as small, irregular flame cores near the base.
    hot_mask = (intensity > 0.72) & (c > 0.70) & (yy > 0.58)
    intensity = np.clip(intensity + hot_mask.astype(np.float32) * 0.20, 0, 1)
    idx = np.clip((intensity * (len(palette) - 1)).astype(np.int16), 0, len(palette)-1)
    rgb = Image.fromarray(palette[idx], "RGB")

    # Crop left and right windows from the same full-width frame.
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
snake = ROOT / "dist" / "github-contribution-grid-snake.svg"
if snake.exists():
    (DIST / snake.name).write_bytes(snake.read_bytes())
print("Generated two pixel-wave GIFs and cleaned Dante GIF.")
