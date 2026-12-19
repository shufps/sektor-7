"""Build cylindrical views and reduce them to the NES tile budget."""
import numpy as np
from PIL import Image, ImageDraw
from art import label, texture, weapon

TEX={k:texture(k) for k in '#NCRVE'}
GUN=weapon()
ANGLE=(np.arange(1024)+.5-128)*np.pi/512
DX,DY=np.sin(ANGLE),-np.cos(ANGLE)
DIR8=[(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1)]

def ground():
    """Floor plates and paired lamp fixtures, projected on the same cylinder."""
    depth=60/(np.arange(96)[:,None]+.5)
    x,y=np.abs(depth*DX),np.abs(depth*DY)
    u,v=np.minimum(x,y),np.maximum(x,y)
    base=np.zeros(u.shape,dtype=np.uint8)
    base[(np.abs((x%1)-.5)<.013)|(np.abs((y%1)-.5)<.013)]=1
    base[depth[:,0]>3.5]=0
    # Reinforce long contours in the projection before tile reduction.
    base[(abs(v-1.0)<.021)|(abs(v-1.5)<.055)|(abs(v-2.5)<.09)]=1
    base[(abs(u-.48)<.014)&(v<1.6)]=1
    floor=base.copy()
    floor[(v<2.1)&(abs(u-.31)<.012)]=1
    floor[(v<1.3)&(abs(u-.32)<.007)]=1
    floor[(v<1.6)&(abs(u-.36)<.019)&((v*8%1)<.55)]=2
    roof=base.copy()
    roof[(abs(u-.33)<.018)&(v<2)]=1
    strips=(abs(u-.20)<.065)&(v%1>.68)&(v%1<.92)&(v<3)
    roof[strips]=1
    lamps=strips&(abs(u-.2)<.041)&(v%1>.706)&(v%1<.89)
    roof[lamps]=3
    return np.vstack([roof[::-1],floor])

BASE=ground()
def cylinder(world,x,y):
    # Rays are unit vectors. Use radial distance here, NOT camera-axis
    # distance. The latter would introduce a seam every quarter turn.
    sx,sy=np.sign(DX).astype(int),np.sign(DY).astype(int)
    # On a cell boundary start in the open cell on the ray's side.
    # Diagonal midpoints exist only when all four cells are walkable.
    def origin(q,sign):
        low=int(q)
        return low+(sign>0).astype(int) if q!=low else np.full(1024,low)
    ix,iy=origin(x,sx),origin(y,sy)
    tx,ty=(ix+.5*sx-x)/DX,(iy+.5*sy-y)/DY
    live=np.ones(1024,bool)
    im=BASE.copy()
    hues=np.zeros((192,1024),np.uint8)
    hues[:48][im[:48]==3]=3
    while live.any():
        vx=tx<ty
        z=np.minimum(tx,ty)
        ix+=live*vx*sx
        iy+=live*~vx*sy
        for i in np.flatnonzero(live):
            k=world[iy[i]][ix[i]]
            if k in '.S': continue
            live[i]=False
            h=60/z[i]
            a=max(0,round(96-h))
            s=(DY[i]*sx[i] if vx[i] else -DX[i]*sy[i])*z[i]+.5
            # Texture coordinates stay anchored to the wall between poses.
            s+=((y%1)*sx[i] if vx[i] else -(x%1)*sy[i])
            v=((np.arange(a,192-a)+.5-96)*40/h+40).astype(int)
            col=TEX[k][v.clip(0,79),int((s%1)*96)]
            if z[i]>3 and k not in 'CE':
                col=np.choose(col,[0,0,1,2])
            elif vx[i] and k=='#':
                col=np.choose(col,[0,1,1,2])
            im[a:192-a,i]=col
            hues[a:192-a,i]={'R':2,'C':1,'E':3,'N':3}.get(k,0)
        tx+=vx/abs(DX)
        ty+=~vx/abs(DY)
    p=np.zeros((12,64),np.uint8)
    for k in (3,1,2):
        limit=12 if k==3 else 82
        p[(hues==k).reshape(12,16,64,16).sum((1,3))>=limit]=k
    # Redraw distant signs on the tile grid to keep them legible.
    pic=Image.fromarray(im)
    d=ImageDraw.Draw(pic)
    for face,(ax,ay) in enumerate(DIR8[::2]):
        c=face*256+128
        # The tile-aligned sign is applicable only on its centre line.
        if (ay and x%1) or (ax and y%1): continue
        ox=int(x)+(ax>0 and x%1!=0)
        oy=int(y)+(ay>0 and y%1!=0)
        for depth in range(1,14):
            marker=world[oy+ay*depth][ox+ax*depth]
            if marker not in '.S': break
        if marker=='C':
            size={1:5,2:2}.get(depth,1)
            for a in range(c-size*8,c+size*8,8):
                for m in (-8,0):
                    d.rectangle((a,96+m,a+7,103+m),1)
                    d.line((a,97+m,a+7,97+m),2)
                d.line([(a,96),(a+2,96),(a+3,91),(a+5,100),(a+6,96),(a+7,96)],3)
        if marker=='E':
            scale={1:4,2:2}.get(depth,1)
            a,b=c-scale*8,96-(scale*5)//2
            d.rectangle((a,b-2,a+16*scale-1,b+5*scale+1),0)
            label(d,a,b,'EXIT',3,scale)
        if marker in 'CE':
            p[5:7,c//16-1:c//16+1]=1 if marker=='C' else 3
    return np.array(pic),p

def routes(cells):
    dest=[]
    for x,y in cells:
        for a,b in DIR8:
            clear=all(q in cells for q in [(x+a,y),(x,y+b),(x+a,y+b)])
            dest.append(cells.index((x+a,y+b) if clear else (x,y)))
    return bytes(dest)

def attrs(p):
    return p[...,::2,::2]+4*p[...,::2,1::2]+16*p[...,1::2,::2]+64*p[...,1::2,1::2]

def tiles(im):
    return im.reshape(-1,8,im.shape[1]//8,8).transpose(0,2,1,3).reshape(-1,64)

def chr_bytes(t):
    return np.packbits(np.stack((t&1,t>>1),axis=1),axis=-1).tobytes()

def dist(a,b):
    return np.sum(a*a,axis=1)[:,None]+np.sum(b*b,axis=1)-2*(a@b.T)

def fit(t,counts,fixed,n):
    # Weighted farthest-first medoids. Keep the fixed patterns intact.
    x=t.astype('f')
    weight=counts.astype('f')**.72
    ids=list(fixed)
    err=dist(x,x[ids]).min(axis=1)
    while len(ids)<n:
        j=(err*weight).argmax()
        ids.append(j)
        err=np.minimum(err,dist(x,x[j:j+1])[:,0])
    c=x[ids]
    for _ in range(5):
        match=dist(x,c).argmin(axis=1)
        for j in range(len(fixed),n):
            subset=np.where(match==j)[0]
            if not len(subset): continue
            centroid=np.average(x[subset],axis=0,weights=counts[subset])
            c[j]=x[subset[((x[subset]-centroid)**2).sum(axis=1).argmin()]]
    return c.astype('uint8'),dist(x,c).argmin(axis=1)
