from pathlib import Path
from PIL import Image
import os

ROOT = Path.cwd()
DIST = ROOT / "dist"
DIST.mkdir(exist_ok=True)
os.chmod(DIST, 0o755)
source = ROOT / "dante-snake-slash.gif"
target = DIST / "dante-snake-slash-clean.gif"
if not source.exists():
    raise SystemExit("dante-snake-slash.gif is missing.")

src = Image.open(source)
frames = []
durations = []
for i in range(getattr(src, "n_frames", 1)):
    src.seek(i)
    frame = src.convert("RGBA")
    px = frame.load()
    for y in range(frame.height):
        for x in range(frame.width):
            r, g, b, a = px[x, y]
            # The source has intermittent opaque black matte patches.
            # Remove only near-pure black; preserve Dante's dark crimson silhouette.
            if a and max(r, g, b) <= 5:
                px[x, y] = (0, 0, 0, 0)
    frames.append(frame)
    durations.append(src.info.get("duration", 150))

# Build palette GIF frames with one reserved transparent palette entry.
palette_frames = []
for frame in frames:
    rgb = Image.new("RGB", frame.size, (12, 3, 8))
    alpha = frame.getchannel("A")
    rgb.paste(frame.convert("RGB"), mask=alpha)
    pal = rgb.quantize(colors=255, method=Image.Quantize.FASTOCTREE)
    colors = pal.getpalette() or []
    colors += [0] * (768 - len(colors))
    colors[765:768] = [0, 0, 0]
    pal.putpalette(colors)
    transparent_mask = alpha.point(lambda value: 255 if value == 0 else 0)
    pal.paste(255, mask=transparent_mask)
    palette_frames.append(pal)

palette_frames[0].save(
    target, save_all=True, append_images=palette_frames[1:],
    duration=durations, loop=0, transparency=255,
    disposal=2, optimize=False
)
print("Generated", target, target.stat().st_size)
