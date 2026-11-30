"""Title-screen preview: converts the reference poster to what an 800XL can show.
Usage: python3 tools/title/title_preview.py <reference.png> <out.png>
Logo rows: 4 colors per scanline (per-line color changes). Subtitle: hand-drawn
pixel font. Hero rows: one deliberately chosen palette per hero column
(mid-scanline color-register rewrites). Palette is an approximation of NTSC GTIA."""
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
import numpy as np, sys
from PIL import Image
a=np.asarray(Image.open(sys.argv[1]).convert('RGB').resize((160,192),Image.LANCZOS)).astype(float)
bak=snap(np.median(a[:8].reshape(-1,3),0))
def kq(px,k,seed):
    cent=seed.copy()
    for _ in range(8):
        d=((px[:,None]-cent[None])**2).sum(2); lab=d.argmin(1)
        for j in range(k):
            if (lab==j).any(): cent[j]=px[lab==j].mean(0)
        cent=np.array([snap(c) for c in cent])
    return cent
def mapz(px,c): return c[((px[:,None]-c[None])**2).sum(2).argmin(1)]
r,g,b=a[...,0],a[...,1],a[...,2]
mx=a.max(2); mn=a.min(2); sat=(mx-mn)/(mx+1)
yellow=(r>170)&(g>150)&(b<120)
dark=mx<60
bglike=(b>r+15)&(b>g+15)&~((r>150)&(g>150)&(b>170))   # blue/purple bg + lavender rays
redray=(r>g+40)&(r>110)&(b>60)                        # red rays (pinkish, not the orange logo)
out=np.zeros_like(a); out[:]=bak
CUT=78; HERO=99
# Zone: logo (per-scanline 4-color conversion, rays behind the letters kept)
prev=None
for y in range(CUT):
    row=a[y]; seed=prev if prev is not None else row[np.linspace(0,159,3).astype(int)]
    pf=kq(row,3,seed); prev=pf; out[y]=mapz(row,np.vstack([bak[None],pf]))
# Zone: subtitle band - drop letter underside + rays; keep only POWER XTREME text
sub_y=snap(np.array([235,225,60])); sub_k=snap(np.array([20,20,20])); sub_o=snap(np.array([200,120,30]))
for y in range(CUT,HERO):
    for x in range(160):
        near=yellow[max(0,y-1):y+2,max(0,x-1):x+2].any()
        if 42<=x<=122 and y>=80 and (yellow[y,x] or (near and mx[y,x]<110)):
            out[y,x]=sub_y if yellow[y,x] else sub_k
        # outer C and S letter tails that dip below the cut
        elif (x<32 or x>136) and y<90 and not bglike[y,x]:
            out[y,x]=mapz(a[y,x][None],np.vstack([bak[None],prev]))[0]
# Zone: heroes - each hero column gets its own deliberately chosen palette
# (mid-scanline color-register rewrites); background and rays removed
S=lambda c: snap(np.array(c,float))
heroes=[((10,56), [S([235,235,250]),S([70,110,230]),S([25,25,60])]),     # Ace: white/blue/navy
        ((56,106),[S([150,235,60]), S([60,130,40]), S([25,25,25])]),     # Max: lime/green/black
        ((106,158),[S([240,180,40]),S([110,100,80]),S([25,25,25])])]    # Jake: gold/gray/black
skin=S([230,170,130])
for y in range(HERO,192):
    for (x0,x1),pal3 in heroes:
        for x in range(x0,x1):
            p=a[y,x]
            bgc=np.array([37,36,126]); rays=np.array([[184,85,86],[125,85,127],[138,79,101],[15,72,124],[54,70,76],[80,82,75],[83,86,122],[20,38,151],[74,90,176]])
            if ((p-bgc)**2).sum()<30**2: continue
            if y<124 and (((rays-p)**2).sum(1)<(34 if y<112 else 24)**2).any(): continue
            if p[0]>180 and 120<p[1]<200 and p[2]<160 and y<118: out[y,x]=skin; continue
            out[y,x]=pal3[((np.array(pal3)-p)**2).sum(1).argmin()]

F={'P':["1110","1001","1001","1110","1000","1000","1000"],'O':["0110","1001","1001","1001","1001","1001","0110"],
 'W':["10001","10001","10001","10101","10101","11011","10001"],'E':["1111","1000","1000","1110","1000","1000","1111"],
 'R':["1110","1001","1001","1110","1010","1001","1001"],'X':["100001","100001","010010","001100","010010","100001","100001"],
 'T':["11111","00100","00100","00100","00100","00100","00100"],'M':["10001","11011","10101","10101","10001","10001","10001"]}
for y in range(78,99):
    for x in range(36,128):
        if not ((x<32 or x>136)): out[y,x]=bak
word="POWERXTREME"; widths=[len(F[c][0]) for c in word]
total=sum(widths)+len(word)-1; x=82-total//2
mask=np.zeros((192,160),bool)
for c,w in zip(word,widths):
    cx=x+w/2; top=int(round(81+((cx-82)/42)**2*10))-(2 if c=='X' else 0)
    rows=F[c] if c!='X' else F[c][:1]+F[c]+F[c][-1:]+[]
    for j,row in enumerate(rows):
        for i,bit in enumerate(row):
            if bit=='1': mask[top+j,x+i]=True
    x+=w+1
outline=np.zeros_like(mask)
for dy in (-1,0,1):
    for dx in (-1,0,1): outline|=np.roll(np.roll(mask,dy,0),dx,1)
out[outline&~mask]=sub_k; out[mask]=sub_y
img=Image.fromarray(out.astype(np.uint8)).resize((640,384),Image.NEAREST)
orig=Image.open(sys.argv[1]).convert('RGB').resize((640,384),Image.LANCZOS)
sheet=Image.new('RGB',(640,800),(30,30,30)); sheet.paste(orig,(0,0)); sheet.paste(img,(0,416)); sheet.save(sys.argv[2])

