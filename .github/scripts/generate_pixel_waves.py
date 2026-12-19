from PIL import Image
import math, random
from pathlib import Path

OUT = Path("dist")
OUT.mkdir(exist_ok=True)
OUT.chmod(0o755)
W, H = 72, 150
PALETTE = [
    (5, 3, 8), (13, 4, 11), (27, 5, 15), (48, 6, 20),
    (73, 7, 25), (101, 8, 31), (132, 10, 39), (164, 13, 48),
    (194, 18, 57), (222, 25, 68), (245, 39, 82)
]

def render(seed, mirror=False):
    rng = random.Random(seed)
    edge_noise = [[rng.choice([-2, -1, 0, 0, 0, 1, 2]) for _ in range(W)] for _ in range(5)]
    frames = []
    for frame in range(24):
        phase = 2 * math.pi * frame / 24
        im = Image.new("RGB", (W, H))
        px = im.load()
        for x in range(W):
            xx = W - 1 - x if mirror else x
            # Wide, stepped horizontal bands drift sideways like a slow pixelated heat wave.
            boundaries = []
            for k, base in enumerate([38, 65, 91, 117, 139]):
                amp = [5, 6, 5, 6, 4][k]
                drift = amp * math.sin(xx * .105 - phase + k * .85)
                ripple = 2 * math.sin(xx * .24 - phase * 1.1 + k)
                boundaries.append(int(base + drift + ripple + edge_noise[k][xx]))
            for y in range(H):
                band = sum(y >= edge for edge in boundaries)
                gradient = int(y / (H - 1) * 4.5)
                idx = max(0, min(10, gradient + band))
                px[x, y] = PALETTE[idx]
        frames.append(im.resize((288, 600), Image.Resampling.NEAREST))
    return frames

for seed, name, mirror in [(8, "pixel-wave-left.gif", False), (19, "pixel-wave-right.gif", True)]:
    frames = render(seed, mirror)
    frames[0].save(OUT / name, save_all=True, append_images=frames[1:],
                   duration=100, loop=0, optimize=True, disposal=2)
    print("Generated", OUT / name)
