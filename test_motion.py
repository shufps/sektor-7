"""Check timing and streamed pixels during turning and walking in Nestopia."""
import numpy as np
from functools import lru_cache

import nes

# Decode the on-cartridge strip library independently of the 6502 ring buffer.
world=(nes.DATA/'world.bin').read_bytes()
mid=(nes.DATA/'mid.bin').read_bytes()
blocks=np.fromfile(nes.DATA/'stream.bin',np.uint8)
colors=np.fromfile(nes.DATA/'pal.bin',np.uint8)[:16].reshape(4,4)
planes=np.unpackbits(np.fromfile(nes.DATA/'atlas.bin',np.uint8)).reshape(256,2,8,8)
tiles=planes[:,0]+planes[:,1]*2
cells=nes.levels[0]['cells']
directions=[(0,-1),(1,-1),(1,0),(1,1),(0,1),(-1,1),(-1,0),(-1,-1)]
palette={}
checked=0

@lru_cache(None)
def tops(half,i):
    data,offset=(mid,512) if half else (world,0)
    a=offset+i*64
    parts=[]
    for slot,bank in zip(data[a:a+64:2],data[a+1:a+64:2]):
        k=bank*8192+slot*102
        ids=blocks[k:k+96].reshape(4,24).T[:8]
        y,x=np.indices(ids.shape)
        attr=(blocks[k+96+y//4]>>(2*(x//2)+4*(y%4//2)))&3
        parts.append(colors[attr[:,:,None,None],tiles[ids]].transpose(0,2,1,3).reshape(64,32))
    return np.hstack(parts)

def check(cell,angle,half=False):
    global checked
    # Above the drones, each pixel is an unoccluded part of the cylinder.
    expected=tops(half,cell)[:,(angle+np.arange(256))%1024]
    actual=nes.frame[:64]
    for code in np.unique(expected):
        px=actual[expected==code]
        if code not in palette:palette[code]=px[0]
        assert np.all(px==palette[code]),(checked,cell,angle,half,code)
    assert (nes.read('shownX')+256*(nes.read('shownCtrl')&1))==angle%512
    checked+=1

def turn(cell,angle,key,n):
    for frame in range(n):
        nes.step(key)
        check(cell,angle)
        angle=(angle+(1 if key==7 else -1)*[3,5,8,10][min(frame,3)])%1024
    nes.step()
    check(cell,angle)
    return angle

def walk(cell,angle,keys,direction,turning=0):
    x,y=cells[cell]
    dx,dy=directions[direction]
    dest=cells.index([x+dx,y+dy])
    midway=mid[8*cell+direction]
    assert midway==mid[8*dest+(direction^4)]
    for i in range(12):
        if i<10: nes.step(*keys)
        else: nes.step()
        if i<5: check(cell,angle)
        elif i<10: check(midway,angle+turning*16,True)
        elif i==10: check(dest,angle+turning*66)
        else: check(dest,angle+turning*86)

    assert nes.read('cell')==dest
    return dest,(angle+turning*86)%1024

def run():
    nes.hold(35)
    for _ in range(2):
        nes.hold(2,3)
        nes.hold(18)
    # Clear the initial drone with EMP, wait for the palette to settle.
    nes.step(0)
    nes.hold(36)
    cell=nes.read('cell')
    angle=turn(cell,0,7,27)
    assert angle==256
    angle=turn(cell,angle,6,27)
    assert angle==0
    for key in [6,7]:
        angle=turn(cell,angle,key,165)
    assert angle==0
    cell,angle=walk(cell,angle,[4],0)
    cell,angle=walk(cell,angle,[4],0)
    cell,angle=walk(cell,angle,[2,6],6)
    cell,angle=walk(cell,angle,[2,7],2)
    cell,angle=walk(cell,angle,[5],4)
    cell,angle=walk(cell,angle,[4,6],0,-1)
    angle=turn(cell,angle,7,10)
    assert angle==0
    for _ in range(2):cell,angle=walk(cell,angle,[4],0)
    angle=turn(cell,angle,7,14)
    cell,angle=walk(cell,angle,[4],1)
    cell,angle=walk(cell,angle,[5],5)
    assert cells[cell]==[4,5]
    # Even a one-frame Start press halfway through a transfer must survive.
    nes.step(5)
    nes.step(3)
    nes.hold(15)
    assert nes.read('mode')==3
    print(checked,'frames OK, 90 degrees in 27 frames, midpoint at 5, destination at 10')

try:run()
finally:nes.close()
