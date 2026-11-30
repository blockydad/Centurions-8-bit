"""Title preview (ANTIC mode 4 characters: 5 colors per scanline, 4-px cells pick PF2 or PF3) from the globe logo art (docs/reference/title_reference_globe.png).
Usage: python3 tools/title/title_globe.py <ref.png> <out.png>
ANTIC mode E, 160x192, background color fixed, 3 playfield colors chosen per
scanline (color registers rewritten every line). Palette approximates NTSC GTIA."""
import numpy as np, sys
from PIL import Image
pal=[]
for h in range(16):
    for l in range(8):
        y=0.05+l/7*0.9
        if h==0: r=g=b=y
        else:
            ang=(h-1)/15*2*np.pi+np.radians(-58); s=0.36
            i_=s*np.cos(ang); q=s*np.sin(ang)
            r=y+0.956*i_+0.621*q; g=y-0.272*i_-0.647*q; b=y-1.106*i_+1.703*q
        pal.append([min(1,max(0,c))*255 for c in (r,g,b)])
pal=np.array(pal)
def snap(c): return pal[np.argmin(((pal-c)**2).sum(1))]
BG=np.array([20,24,90.])                        # dark navy backdrop
bak=snap(BG)
from PIL import ImageFilter
ref=Image.open(sys.argv[1]).convert('RGBA')
# Pre-process: the letter faces and their 3D sides are nearly the same red in
# the art; at 160 px they merge. Exaggerate brightness differences (darker
# sides get darker) and sharpen edges before reducing.
_rgb=np.asarray(ref.convert('RGB').filter(ImageFilter.UnsharpMask(radius=2,percent=180,threshold=2))).astype(float)
_L=_rgb@np.array([0.299,0.587,0.114])+1e-3
_rgb=np.clip(_rgb*((_L/255)**0.7)[...,None]*1.15,0,255)
ref=Image.fromarray(np.dstack([_rgb,np.asarray(ref)[...,3]]).astype(np.uint8),'RGBA')
# fit to 192 rows keeping the art's shape: mode-E pixels are 2x as wide as tall
w=int(round(ref.width/ref.height*192/2))
canvas=Image.new('RGBA',(160,192),tuple(int(v) for v in bak)+(255,))
art=ref.resize((w,192),Image.LANCZOS)
canvas.alpha_composite(art,((160-w)//2,0))
a=np.asarray(canvas.convert('RGB')).astype(float)
M=np.array([[0.299,0.587,0.114],[0.5,-0.42,-0.08],[-0.17,-0.33,0.5]])
WT=np.array([3.0,1.0,1.0])                      # luminance errors count 3x: keeps edges
def dist(p,c): return ((((p[:,None]-c[None])@M.T)**2)*WT).sum(2)
def kq(px,k,seed):
    cent=seed.copy()
    for _ in range(10):
        d=dist(px,cent); lab=d.argmin(1)
        for j in range(k):
            if (lab==j).any(): cent[j]=px[lab==j].mean(0)
        cent=np.array([snap(c) for c in cent])
    return cent
out=np.zeros_like(a); prev=None
for y in range(192):
    row=a[y]; fg=row[((row-bak)**2).sum(1)>40**2]
    if len(fg)<3: out[y]=bak; continue
    srt=fg[np.argsort(fg@M[0])]; seed=srt[[len(srt)//8,3*len(srt)//8,5*len(srt)//8,7*len(srt)//8]]
    pf=kq(fg,4,seed); prev=pf
    A=np.vstack([bak[None],pf[[0,1,2]]]); B=np.vstack([bak[None],pf[[0,1,3]]])
    for cx in range(0,160,4):
        seg=row[cx:cx+4]; ea=dist(seg,A).min(1).sum(); eb=dist(seg,B).min(1).sum()
        c=A if ea<=eb else B; out[y,cx:cx+4]=c[dist(seg,c).argmin(1)]
img=Image.fromarray(out.astype(np.uint8)).resize((640,384),Image.NEAREST)
_o=Image.open(sys.argv[1]).convert('RGBA'); orig=Image.new('RGBA',_o.size,tuple(int(v) for v in BG)+(255,)); orig.alpha_composite(_o)
orig=orig.convert('RGB').resize((int(ref.width*384/ref.height),384),Image.LANCZOS)
sheet=Image.new('RGB',(640,800),(30,30,30)); sheet.paste(orig,((640-orig.width)//2,0)); sheet.paste(img,(0,416))
sheet.save(sys.argv[2])
