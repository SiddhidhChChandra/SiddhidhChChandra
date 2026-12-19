from PIL import Image
import math, random
from pathlib import Path
OUT = Path("dist"); OUT.mkdir(exist_ok=True); OUT.chmod(0o755)
W, H = 72, 150
PALETTE = [(5,4,8),(12,5,10),(24,5,13),(43,6,17),(68,7,23),(94,8,29),(125,10,37),(157,13,46),(188,17,55),(220,23,65),(244,35,79)]
def render(seed, mirror=False):
    rng=random.Random(seed); noise=[[rng.random() for _ in range(W)] for _ in range(H)]; frames=[]
    for frame in range(24):
        phase=2*math.pi*frame/24; im=Image.new("RGB",(W,H)); px=im.load()
        for y in range(H):
            yn=y/(H-1)
            for x in range(W):
                xx=W-1-x if mirror else x
                a=.055*math.sin(xx*.20-phase)+.025*math.sin(xx*.47-phase*1.2)
                b=.060*math.sin(xx*.16-phase+1.3)+.022*math.sin(xx*.39-phase*.9)
                c=.050*math.sin(xx*.19-phase+2.5)+.026*math.sin(xx*.51-phase*1.1)
                d=.045*math.sin(xx*.14-phase+3.4)+.020*math.sin(xx*.35-phase)
                band=0
                if yn>.29+a: band=1
                if yn>.47+b: band=2
                if yn>.67+c: band=3
                if yn>.84+d: band=4
                n=noise[y][xx]
                band=max(0,min(4,band+(1 if n>.91 and band<4 else -1 if n<.08 and band>0 else 0)))
                idx=max(0,min(10,int(yn*6)+band+int((n-.5)*1.5)))
                col=PALETTE[idx]
                if yn>.78 and n>.94: col=(255,42,85)
                px[x,y]=col
        frames.append(im.resize((288,600),Image.Resampling.NEAREST))
    return frames
for seed,name,mirror in [(17,"pixel-wave-left.gif",False),(53,"pixel-wave-right.gif",True)]:
    frames=render(seed,mirror)
    frames[0].save(OUT/name,save_all=True,append_images=frames[1:],duration=100,loop=0,optimize=True,disposal=2)
    print("Generated",OUT/name)
