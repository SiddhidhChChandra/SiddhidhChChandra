from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
import io, os, shutil, tempfile

ROOT=Path.cwd(); DIST=ROOT/"dist"; DIST.mkdir(exist_ok=True); os.chmod(DIST,0o755); snake=DIST/"github-contribution-grid-snake.svg"
dante=ROOT/"dante-snake-slash.gif"; out=DIST/"dante-contribution-battle.gif"
if not snake.exists(): raise SystemExit("Contribution snake SVG was not generated.")
if not dante.exists(): raise SystemExit("dante-snake-slash.gif is missing from repository root.")

# Turn only the pure-black matte transparent; retain Dante's near-black silhouette.
overlay=DIST/"dante-overlay.gif"; src=Image.open(dante); rgba_frames=[]
for i in range(getattr(src,"n_frames",1)):
    src.seek(i); frame=src.convert("RGBA"); px=frame.load()
    for y in range(frame.height):
        for x in range(frame.width):
            r,g,b,a=px[x,y]
            if r<=2 and g<=2 and b<=2: px[x,y]=(0,0,0,0)
    rgba_frames.append(frame)
pal_frames=[]
for frame in rgba_frames:
    rgb=Image.new("RGB",frame.size,(0,0,0)); rgb.paste(frame.convert("RGB"),mask=frame.getchannel("A"))
    pal=rgb.quantize(colors=255,method=Image.Quantize.FASTOCTREE)
    palette=pal.getpalette() or []; pal.putpalette(palette+[0]*(768-len(palette)))
    mask=frame.getchannel("A").point(lambda v:255 if v==0 else 0); pal.paste(255,mask=mask)
    pal_frames.append(pal)
pal_frames[0].save(overlay,save_all=True,append_images=pal_frames[1:],duration=src.info.get("duration",120),loop=0,transparency=255,disposal=2,optimize=False)

html=f"""<!doctype html><html><head><meta charset='utf-8'><style>
*{{box-sizing:border-box}} html,body{{margin:0;width:880px;height:230px;background:#080609;overflow:hidden}}
.stage{{position:relative;width:880px;height:230px;background:linear-gradient(90deg,#080609,#260914 50%,#080609);overflow:hidden}}
.snake{{position:absolute;left:0;top:18px;width:880px;height:192px}}
.dante{{position:absolute;top:24px;left:-170px;width:170px;height:160px;object-fit:contain;z-index:3;animation:slash 17.3s linear infinite;filter:drop-shadow(0 0 9px #e13a5b)}}
@keyframes slash{{0%{{transform:translateX(0) scale(.92);opacity:0}}4%{{opacity:1}}48%{{transform:translateX(530px) scale(1.08);opacity:1}}54%{{transform:translateX(610px) scale(1.1);opacity:1}}62%{{transform:translateX(740px) scale(.98);opacity:.9}}70%,100%{{transform:translateX(1060px) scale(.9);opacity:0}}}}
.slash{{position:absolute;z-index:2;left:0;top:105px;width:100%;height:3px;background:linear-gradient(90deg,transparent,#ff5278,#ffd2dc,transparent);opacity:0;transform:rotate(-8deg);animation:flash 17.3s linear infinite;box-shadow:0 0 12px #ff315f}}
@keyframes flash{{0%,48%,58%,100%{{opacity:0}}51%{{opacity:1}}53%{{opacity:.75}}}}
.caption{{position:absolute;bottom:0;left:0;width:100%;text-align:center;color:#ff8fa8;font:11px monospace;letter-spacing:3px}}
</style></head><body><div class='stage'><img class='snake' src='file://{snake.as_posix()}'/><div class='slash'></div><img class='dante' src='file://{overlay.as_posix()}'/><div class='caption'>DANTE // CONTRIBUTION BATTLE</div></div></body></html>"""
with tempfile.NamedTemporaryFile("w",suffix=".html",delete=False) as f: f.write(html); html_path=Path(f.name)
frames=[]
with sync_playwright() as p:
    browser=p.chromium.launch(); page=browser.new_page(viewport={"width":880,"height":230},device_scale_factor=1)
    page.goto(html_path.as_uri()); page.wait_for_function("() => [...document.images].every(i => i.complete && i.naturalWidth > 0)",timeout=30000); page.wait_for_timeout(500)
    for _ in range(72):
        frames.append(Image.open(io.BytesIO(page.screenshot())).convert("RGB")); page.wait_for_timeout(240)
    browser.close()
pal=[f.quantize(colors=128,method=Image.Quantize.FASTOCTREE) for f in frames]
tmp=Path("/tmp/dante-contribution-battle.gif")
pal[0].save(tmp,save_all=True,append_images=pal[1:],duration=240,loop=0,optimize=True,disposal=2)
DIST.mkdir(parents=True,exist_ok=True); os.chmod(DIST,0o755)
if out.exists(): out.unlink()
shutil.copyfile(tmp,out)
print(f"Wrote {out} ({out.stat().st_size} bytes)")
