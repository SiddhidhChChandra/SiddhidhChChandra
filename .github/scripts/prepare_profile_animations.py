from PIL import Image
from collections import deque
from pathlib import Path
import math, random

ROOT = Path.cwd()
DIST = ROOT / "profile-dist"
DIST.mkdir(exist_ok=True)

# Broad horizontal pixel bands that travel sideways. No flame tongues/shapes.
W, H = 84, 325
COLORS = [
    (5, 3, 8), (13, 4, 11), (27, 5, 15), (48, 6, 20),
    (73, 7, 25), (101, 8, 31), (132, 10, 39), (164, 13, 48),
    (194, 18, 57), (222, 25, 68), (245, 39, 82), (255, 75, 111)
]

def make_wave(seed, mirror=False):
    rng = random.Random(seed)
    jitter = [[rng.choice([-2,-1,0,0,0,1,2]) for _ in range(W)] for _ in range(5)]
    frames = []
    for frame in range(32):
        phase = 2 * math.pi * frame / 32
        im = Image.new("RGB", (W,H))
        px = im.load()
        for x in range(W):
            xx = W-1-x if mirror else x
            bounds = []
            for k, base in enumerate([32, 57, 83, 109, 133]):
                drift = (5 + (k%2)) * math.sin(xx*0.105 - phase + k*0.82)
                ripple = 2.5 * math.sin(xx*0.235 - phase*1.15 + k*1.4)
                bounds.append(int(base + drift + ripple + jitter[k][xx]))
            for y in range(H):
                band = sum(y >= edge for edge in bounds)
                grad = int((y/(H-1))*4.0)
                idx = max(0, min(len(COLORS)-1, grad + band))
                px[x,y] = COLORS[idx]
        frames.append(im.resize((336,1300), Image.Resampling.NEAREST))
    return frames

for seed,name,mirror in [(31,"pixel-wave-left.gif",False),(73,"pixel-wave-right.gif",True)]:
    frames = make_wave(seed,mirror)
    frames[0].save(DIST/name,save_all=True,append_images=frames[1:],duration=95,loop=0,disposal=2,optimize=False)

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

# One global palette prevents per-frame palette flashes. Palette index 0 is transparency.
samples=[]
for fr in rgba_frames:
    rgb=Image.new("RGB",fr.size,(20,4,10))
    rgb.paste(fr.convert("RGB"),mask=fr.getchannel("A"))
    samples.append(rgb)
sheet=Image.new("RGB",(samples[0].width, samples[0].height*len(samples)),(20,4,10))
for i,im in enumerate(samples): sheet.paste(im,(0,i*im.height))
global_pal=sheet.quantize(colors=255,method=Image.Quantize.FASTOCTREE)
palette=global_pal.getpalette()[:]
palette=palette+[0]*(768-len(palette))
palette[0:3]=[20,4,10]
pal_img=Image.new("P",(1,1)); pal_img.putpalette(palette)
encoded=[]
for fr in rgba_frames:
    rgb=Image.new("RGB",fr.size,(20,4,10))
    rgb.paste(fr.convert("RGB"),mask=fr.getchannel("A"))
    p=rgb.quantize(palette=pal_img,dither=Image.Dither.NONE)
    mask=fr.getchannel("A").point(lambda a:255 if a==0 else 0)
    p.paste(0,mask=mask)
    p.putpalette(palette)
    encoded.append(p)
encoded[0].save(DIST/"dante-snake-slash-clean.gif",save_all=True,append_images=encoded[1:],
                duration=durations,loop=0,transparency=0,disposal=2,optimize=False)
snake = ROOT / "dist" / "github-contribution-grid-snake.svg"
if snake.exists():
    (DIST / snake.name).write_bytes(snake.read_bytes())
print("Generated two pixel-wave GIFs and cleaned Dante GIF.")
