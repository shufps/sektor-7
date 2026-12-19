"""Bake the campaign, line of sight, art and cartridge banks."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
import json, math
import numpy as np
import renderer as b
from graphics import make_art, screen, text, frame, save

# Enemy coordinates with armour, then repair coordinates.
levels=[
("HANGAR",[
'#####VV######',
'#....##....E#',
'#.##....#.#.#',
'#.V#C##.#.V.#',
'#.......#...#',
'###...#####.#',
'##.R.R.##...#',
'#V.....#C.###',
'##.R.R....#V#',
'##..S..##...#',
'###VNV#######'],[(4,6,3),(7,4,4),(2,4,3),(7,2,4),(10,1,6)],[(3,4),(6,2)]),
("COOLING PLANT",[
"###CV######V#",
"#.....R....E#",
"#.R.R.#.#.#.#",
"#...#...#...#",
"###.##V.###.#",
"#...#...R...#",
"#.V.#.###.###",
"#...R...#...#",
"#.#.###.#.R.#",
"#S..#.......#",
"##C###NV#####"],[(1,7,3),(3,3,5),(5,1,4),(7,3,6),(5,7,4),(10,7,4),(9,1,6)],[(2,7),(4,1),(9,6)]),
("REACTOR",[
"#####VEV#####",
"#VV..R.R..VV#",
"#.##.....##.#",
"#...........#",
"##.#..R..#.##",
"#..#.....#..#",
"#V.###.###.V#",
"##...#.#...##",
"##R.##.##.R##",
"##..#...#..##",
"####..S..####",
"####CVNVC####"],[(6,7,5),(3,7,6),(9,7,6),(2,3,5),(10,3,5),(4,5,4),(8,5,4),(6,1,24)],[(4,10),(10,5),(1,5)])]
def sight(world,x,y,xx,yy):
    dx,dy=xx-x,yy-y
    dist=math.hypot(dx,dy)
    if dist<.1 or dist>5.5: return 0,0,0
    for i in range(1,64):
        if world[round(y+dy*i/64)][round(x+dx*i/64)] not in '.S':
            return 0,0,0
    a=round(math.atan2(dx,-dy)*512/math.pi)%1024
    return a%256,a//256,3 if dist<1.6 else 2 if dist<2.8 else 1

def level_data(number,name,world,guards,med):
    assert len(set(map(len,world)))==1
    cells=[(x,y) for y,row in enumerate(world) for x,t in enumerate(row) if t in '.S']
    start=next(i for i,(x,y) in enumerate(cells) if world[y][x]=='S')
    exitxy=next((x,y) for y,row in enumerate(world) for x,t in enumerate(row) if t=='E')
    print(name,len(cells),start,flush=True)
    assert len(cells)<=64
    exits=[(x,y) for x,y in cells if abs(exitxy[0]-x)+abs(exitxy[1]-y)==1]
    # Check map connectivity, including guard spawn cells.
    free=set(cells)-{g[:2] for g in guards}
    seen={cells[start]}
    while True:
        extra={(x+dx,y+dy) for x,y in seen for dx,dy in b.DIR8[::2]}&free-seen
        if not extra: break
        seen.update(extra)
    print("initially reachable",len(seen))
    floors={cells[start]}
    while True:
        new={(x+dx,y+dy) for x,y in floors for dx,dy in b.DIR8[::2]} & set(cells)-floors
        if not new:break
        floors.update(new)
    assert floors==set(cells),set(cells)-floors
    assert exits and all(g[:2] in floors for g in guards)
    pictures,pals=map(np.array,zip(*(b.cylinder(world,*q) for q in cells)))
    raw=np.array([b.tiles(pic) for pic in pictures])
    # Offsets relative to the level bank at $A000.
    out=bytearray(8192)
    def put(off,v):
        assert off+len(v)<=8192
        out[off:off+len(v)]=bytes(v)
    put(0x1000,b.routes(cells))
    for i,(x,y) in enumerate(cells):
        for j,(xx,yy,hp) in enumerate(guards):
            put(0x1200+24*i+3*j,sight(world,x,y,xx,yy))
    for i,(x,y) in enumerate(cells):
        for j,(xx,yy) in enumerate(med):
            put(0x1900+9*i+3*j,sight(world,x,y,xx,yy))
    put(0x1800,[start,len(guards),len(med),len(exits)])
    put(0x1810,[cells.index(g[:2]) for g in guards])
    put(0x1820,[g[2] for g in guards])
    put(0x1830,[cells.index(q) for q in med])
    put(0x1840,[cells.index(q) for q in exits])
    put(0x1850,[8*(x+3) for x,y in cells])
    put(0x1890,[8*(y+6)-1 for x,y in cells])
    page=screen()
    frame(page,1,1,30,27)
    text(page,3,3,f'0{number+1} / {name}')
    for y,row in enumerate(world):
        for x,t in enumerate(row):
            page[y+6,x+3]=dict(E=ord('E')+128).get(t, 158 if t not in '.S' else 159)
    for i,line in enumerate(['MAP','> YOU','X TARGET','H MEDKIT','E EXIT','','DESTROY ALL','TARGETS']):
        text(page,18,7+i,line)
    text(page,4,20,'A  FIRE    B  EMP')
    text(page,4,22,'SELECT + L/R  STRAFE')
    text(page,4,25,'START  RESUME')
    put(0x1c00,page.tobytes()+bytes([0]*8+[0x55]*8+[0]*24+[0xff]*8+[0]*16))
    meta=dict(name=name,cells=cells,start=start,world=world,guards=guards,med=med,exit=exitxy,exits=exits)
    return raw,pals,out,meta

def pack_strips(maps,pals,library):
    count=len(maps)
    vertical=maps.reshape(count,24,32,4).transpose(0,2,3,1).reshape(count,32,96)
    strips=np.concatenate([vertical,b.attrs(pals).transpose(0,2,1)],axis=-1)
    refs=bytearray()
    for block in map(bytes,strips.reshape(-1,102)):
        ix=library.setdefault(block,len(library))
        refs.extend((ix%80,ix//80))
    return refs

def between(meta,atlas,library):
    # One 8 KiB bank per deck. Routes are indexed exactly as in the game.
    # Locations are stored at twice map scale to share reverse and crossing paths.
    cells=meta['cells']
    world=meta['world']
    ids={}
    bank=bytearray(8192)
    for k,j in enumerate(b.routes(cells)):
        i=k//8
        if i==j: continue
        x,y=cells[i]
        xx,yy=cells[j]
        bank[k]=ids.setdefault((x+xx,y+yy),len(ids))
    assert len(ids)<=85
    for (x2,y2),index in ids.items():
        x,y=x2/2,y2/2
        pic,pal=b.cylinder(world,x,y)
        # Reuse the exact original patterns so stationary views never change.
        chosen=b.dist(b.tiles(pic).astype('f'),atlas).argmin(axis=1)
        refs=pack_strips(chosen.astype('uint8').reshape(1,24,128),pal[None],library)
        a=512+64*index
        bank[a:a+64]=refs
        for j,(xx,yy,_) in enumerate(meta['guards']):
            a=0x1800+24*index+3*j
            bank[a:a+3]=bytes(sight(world,x,y,xx,yy))
    print(meta['name'],len(ids),'intermediate views')
    return bank

def main():
    alllevels=[level_data(i,*level) for i,level in enumerate(levels)]
    raw=np.concatenate([l[0] for l in alllevels])
    t,inv,cnt=np.unique(raw.reshape(-1,64),axis=0,return_inverse=True,return_counts=True)
    inv=inv.reshape(-1,24,128)
    signs=inv[alllevels[0][3]['cells'].index((10,1)),11:13,44:52]
    fixed=np.unique(np.r_[0,signs.ravel(),inv[alllevels[0][3]['start'],11:13,15:17].ravel()])
    atlas,idx=b.fit(t,cnt,fixed,256)
    maps=idx[inv].astype('uint8')
    library={}
    n=0
    worlds=[]
    for raw,pals,out,meta in alllevels:
        count=len(raw)
        out[:64*count]=pack_strips(maps[n:n+count],pals,library)
        n+=count
        worlds.append(out)
    print('stationary strips',len(library))
    mids=[between(meta,atlas.astype('f'),library) for _,_,_,meta in alllevels]
    save('mid.bin',b''.join(mids))
    print('shared strips',len(library))
    assert len(library)<=1840
    packed=b''.join(b''.join(list(library)[i:i+80]).ljust(8192,b'\xff') for i in range(0,1840,80))
    save('stream.bin',packed)
    save('world.bin',b''.join(worlds))
    save('levels.json',json.dumps([l[3] for l in alllevels],indent=2).encode())
    save('atlas.bin',b.chr_bytes(atlas))
    make_art(b.chr_bytes(atlas))
if __name__=='__main__':main()
