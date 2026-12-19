"""Pixel art indices. Sprites and HUD share the upper pattern table."""
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
import renderer as b
from art import PAL, helmet
def save(name,data): (Path(__file__).parent/'data'/name).write_bytes(data)
def screen(): return np.zeros((30,32),np.uint8)
def frame(p,x,y,w,h):
    p[y:y+h,x]=p[y:y+h,x+w-1]=158
    p[y,x:x+w]=p[y+h-1,x:x+w]=158
def text(p,x,y,s):
    if x is None:x=(32-len(s))//2
    assert 0 <= x and x+len(s) <= p.shape[1], s
    assert all(ch==' ' or ch in alphabet for ch in s), s
    p[y,x:x+len(s)]=[ord(a)+128 for a in s]

alphabet=dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-+./:!?<>',
'''0e11111f111111 1e11111e11111e 0f10101010100f 1e11111111111e 1f10101e10101f 1f10101e101010
0f10101711110f 1111111f111111 0e04040404040e 0702020212120c 11121418141211 1010101010101f
111b1515111111 11191513111111 0e11111111110e 1e11111e101010 0e11111115120d 1e11111e141211
0f10100e01011e 1f040404040404 1111111111110e 11111111110a04 1111111515150a 11110a040a1111
11110a04040404 1f01020408101f 0e11131519110e 040c040404040e 1e01010e10101f 1e01010e01011e
02060a121f0202 1f10101e01011e 0e10101e11110e 1f010204080808 0e11110e11110e 0e11110f01010e
0000001f000000 0004041f040400 00000000000c0c 01010204081010 000c0c000c0c00 04040404040004
0e110102040004 02040810080402 08040201020408'''.split()))
def font(ch):
    a=np.zeros((8,8),np.uint8)
    for i,v in enumerate(bytes.fromhex(alphabet.get(ch,''))):
        for j in range(5):
            if v&(16>>j): a[i,j+1]=3
    return a

def drone():
    half=[
    '      11        ','     131        ','    1331     111','   13321  111333',
    '   1322111333322','  13221133322222','  13211332222111',' 132113222111333',
    ' 122132221133333',' 121322211333222',' 111322112332111','1113222112211333',
    '1313221112113333','1323221311133333','1222211331133333',' 122211321133333',
    '  11112321113333','   1211221111333','   1321112211111','   1222211222222',
    '    111221111222','      1122211111','     12111222333','    1321 1111222',
    '    1321 1211111','    121 1321 121','   131  121  131','   11  131   121',
    '      11      11','                ','                ','                ']
    a=np.array([[int(v) if v!=' ' else 0 for v in s[:16]] for s in half],np.uint8)
    return Image.fromarray(np.hstack([a,a[:,::-1]]))

def boss():
    pic=Image.new('L',(48,40))
    d=ImageDraw.Draw(pic)
    for x in (0,38):
        d.rectangle((x,8,x+9,29),2,1,2)
        for y in range(11,26,5):d.rectangle((x+2,y,x+7,y+1),3)
    d.polygon([(2,1),(14,10),(34,10),(45,1),(39,18),(43,38),(33,29),(15,29),(4,38),(8,18)],2,1,2)
    d.rectangle((8,5,39,33),1)
    pic.paste(drone(),(8,4))
    d.rectangle((17,30,30,39),1)
    for x in range(19,30,3):d.line((x,30,x,36),3)
    return pic

def sprite_sheet():
    tiles=np.zeros((256,64),np.uint8)
    def place(i,pic):
        pat=b.tiles(np.array(pic))
        tiles[i:i+len(pat)]=pat
    gun=Image.fromarray(b.GUN).resize((48,40),0).crop((0,8,48,40))
    place(1,gun)
    for i,s in [(25,32),(41,24),(50,16)]:
        place(i,drone().resize((s,s),0))
    place(54,boss())
    for i,s in [(84,32),(100,16),(104,24)]:
        h=16 if i==104 else s
        pic=Image.new('L',(s,h))
        d=ImageDraw.Draw(pic)
        for r,v in [(s*.49,2),(s*.36,3),(s*.18,1)]:
            d.polygon([(s/2+np.cos(j*np.pi/9)*r*(.55 if j%2 else 1),
                        h/2+np.sin(j*np.pi/9)*r*h/s*(.55 if j%2 else 1)) for j in range(18)],v)
        place(i,pic)
    for i,ch in enumerate('<>X+H!'):
        tiles[110+i]=font(ch).ravel()
    pack=Image.new('L',(16,16))
    pen=ImageDraw.Draw(pack)
    pen.rectangle((1,2,14,14),2,1)
    pen.line((2,3,13,3),3)
    pen.rectangle((6,5,9,12),3)
    pen.rectangle((4,7,11,10),3)
    place(148,pack)
    tiles[154]=font('+').ravel()
    for i in range(8):
        arrow=Image.new('L',(8,8))
        pen=ImageDraw.Draw(arrow)
        pen.polygon([(3,0),(7,7),(3,5),(0,7)],3)
        place(224+i,arrow.rotate(-45*i))
    tiles[129:145]=b.tiles(helmet())
    tiles[152:154]=b.tiles(np.asarray(Image.fromarray(b.GUN).resize((48,40),0))[:8,16:32])
    for i in range(3):
        a=tiles[145+i].reshape(8,8)
        a[1:7,1:7]=i+1
        a[1,1:7]=3
    tiles[158]=np.array([2]*8+[1,1,1,1,1,1,1,0]*6+[0]*8)
    tiles[159,27]=1
    for ch in alphabet: tiles[128+ord(ch)]=font(ch).ravel()
    return tiles

def title():
    im=Image.new('L',(256,240))
    d=ImageDraw.Draw(im)
    rng=np.random.default_rng(42)
    # Backlit refinery, behind a giant hovering sentry.
    for y in range(76,156,4):d.rectangle((0,y,255,y+2),1)
    d.ellipse((76,65,179,167),2)
    for y in range(96,160,6):d.line((0,y,255,y),0)
    for x in range(0,256,8):
        top=104+int(rng.integers(0,6))*8
        d.rectangle((x,top,x+7,168),0)
        if x%24==0:
            d.rectangle((x+2,top-16,x+4,top),0)
            d.line((x+2,top-16,x+4,top-16),3)
        for y in range(top+4,160,8):
            if rng.random()<.5:d.line((x+2,y,x+5,y),2)
    for a in range(48):
        x,y=rng.integers(0,256),rng.integers(48,85)
        d.point((x,y),3)
    sentry=boss().resize((96,80),0)
    im.paste(sentry,(80,80),sentry.point(lambda x:255 if x else 0))
    def write(s,y,k,c):
        w=len(s)*6*k
        for n,ch in enumerate(s):
            a=font(ch)[:7,1:7]
            for j,i in zip(*np.where(a)):
                x=(256-w)//2+(6*n+i)*k
                d.rectangle((x,y+j*k,x+k-1,y+j*k+k-1),c)
    write('SEKTOR 07',12,4,1)
    write('SEKTOR 07',8,4,3)
    write('B L A C K O U T',48,2,3)
    for x in (6,222):
        for k in range(3):d.line((x+8*k,61,x+8*k+4,49),2,3)
    write('PRESS START',176,2,3)
    write('NORMAL      HARD',204,1,3)
    write('SELECT',222,1,2)
    p=np.zeros((15,16),np.uint8)
    p[3:5]=3
    p[5:10]=2
    p[5:10,5:11]=1
    p[11:12]=3
    p[12:]=1
    raw=b.tiles(np.asarray(im))
    t,inv,cnt=np.unique(raw,axis=0,return_counts=True,return_inverse=True)
    inv=inv.ravel()
    keep=np.unique(np.r_[inv[:320],inv[640:]])
    if len(t)>256:
        t,ix=b.fit(t,cnt,keep,256)
        inv=ix[inv]
    print('title patterns',len(t))
    return b.chr_bytes(t).ljust(4096,b'\0'),inv.astype('uint8').tobytes()+b.attrs(np.pad(p,[(0,1),(0,0)])).tobytes()

def make_art(bg):
    t,cover=title()
    # The upper HUD table is shared with sprites, including the map icons.
    save('art.chr',bg+b.chr_bytes(sprite_sheet())+t+bytes(4096))
    pages=[cover]
    for lines in [
        ['S I G N A L   L O S T','SUIT POWER DEPLETED','START / RETRY DECK'],
        ['S E K T O R   C L E A R','ALL 20 TARGETS DESTROYED','POWER RESTORED','START / TITLE'],
        ['01 / HANGAR','DESTROY ALL DRONES','THEN REACH THE EXIT','A FIRE          B EMP','START MAP','SELECT + L/R TO STRAFE'],
        ['02 / COOLING PLANT','SEVEN DRONES GUARD THE PLANT','USE EMP AGAINST HEAVY ARMOR','H MARKS MEDKITS ON THE MAP'],
        ['03 / REACTOR','THE CORE IS DORMANT','DESTROY 7 DRONES TO WAKE IT','LISTEN FOR THE WARNING TONE']]:
        p=screen()
        frame(p,0,1,32,28)
        for i,s in enumerate(lines):text(p,None,[5,10,13,16,19,21][i],s)
        if len(pages)>2:text(p,None,25,'START / BEGIN')
        if len(pages)<3:text(p,None,23,'TIME    00:00')
        pages.append(p.tobytes()+bytes([0]*8+[0xff]*8+[0]*32+[0x55]*8+[0]*8))
    save('pages.bin',b''.join(pages))
    hud=np.zeros((6,32),np.uint8)
    for i,s in [(2,'HP'),(10,'EMP'),(18,'TARGETS'),(26,'DECK')]:text(hud,i,1,s)
    hud[1:5,14:18]=np.arange(129,145).reshape(4,4)

    p=np.zeros((4,16),np.uint8)
    p[1:3,:5]=2
    p[1:3,5:7]=3
    p[1:3,7:9]=1
    p[1:3,9:12]=3
    p[1:3,12:]=1
    save('hud.bin',hud.tobytes()+b.attrs(p).tobytes())
    spr=[15,15,0,48, 15,15,22,40, 15,15,28,44, 15,15,39,48]
    palettes=[PAL[:16], [15,1,17,48,15,11,26,42,15,3,19,36,15,12,28,44],
              [15,5,21,38,15,3,20,36,15,7,23,40,15,6,22,39]]
    save('pal.bin',b''.join(bytes(q+spr) for q in palettes))
