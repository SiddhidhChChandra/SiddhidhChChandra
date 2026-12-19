from PIL import Image
from collections import deque
from pathlib import Path
import math, random

ROOT = Path.cwd()
DIST = ROOT / "profile-dist"
DIST.mkdir(exist_ok=True)

# One continuous retro-fire field spans both side panels and the hidden centre.
# The two exported GIFs are crops from the SAME frames, so motion stays phase-locked.
import numpy as np

W, H = 252, 325                 # three 84px panels: left, hidden centre, right
PANEL_W = 84
SCALE = 4
FRAMES = 40
rng = np.random.default_rng(2026)

# Build a deterministic, tiled pixel-noise field. Coarse and fine layers create
# chunky smoke, irregular flame tongues and the dark flicker seen in retro fire.
coarse = rng.random((H, W), dtype=np.float32)
fine = rng.random((H, W), dtype=np.float32)
mid = rng.random((H, W), dtype=np.float32)
# Brightness rises from the lower edge; turbulent boundaries break up the gradient.
yy = np.linspace(0, 1, H, dtype=np.float32)[:, None]
base = np.clip((yy - 0.10) / 0.90, 0, 1)
palette = np.array([
    [3, 2, 6], [8, 3, 9], [17, 4, 13], [31, 5, 18],
    [51, 6, 24], [76, 7, 31], [105, 9, 39], [137, 12, 48],
    [169, 16, 58], [199, 22, 68], [226, 31, 80], [250, 48, 98],
    [255, 91, 125]
], dtype=np.uint8)

left_frames, right_frames = [], []
for frame in range(FRAMES):
    # Right-to-left movement: sample progressively farther right in the tiled field.
    shift = int(round(frame * 5.0))
    xs = (np.arange(W) + shift) % W
    a = coarse[:, xs]
    b = fine[:, (xs * 3 + frame * 2) % W]
    c = mid[:, (xs * 2 + frame) % W]
    flicker = (a - 0.5) * 0.46 + (b - 0.5) * 0.25 + (c - 0.5) * 0.18
    # Irregular rising tongues and smoky dark pockets, with slow vertical drift.
    tongue = np.sin((xs[None, :] * 0.075) + (yy * 13.0) - frame * 0.24)
    turbulence = np.sin((xs[None, :] * 0.031) - (yy * 19.0) + frame * 0.17)
    intensity = base + flicker + 0.11 * tongue + 0.08 * turbulence
    intensity = np.clip((intensity - 0.13) * 1.28, 0, 1)
    # Quantize to a small palette for authentic chunky pixel-art rendering.
    idx = np.clip((intensity * (len(palette) - 1)).astype(np.int16), 0, len(palette)-1)
    rgb = Image.fromarray(palette[idx], "RGB")
    # Export matching time slices from one global fire canvas.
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
