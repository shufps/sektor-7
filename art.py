"""Original 2-bit pixel art. Coordinates are in texels, not screen pixels."""
from PIL import Image, ImageDraw
import numpy as np

# Index 0 is shared. The RGB values are one approximation of the NTSC colours.
PAL = [15,0,16,48, 15,12,28,44, 15,6,22,39, 15,7,23,40,
       15,15,0,16, 15,15,22,39, 15,15,28,44, 15,15,7,23]
RGB = {15:'08090e', 0:'60616a', 16:'b2b6bf', 48:'fffeef', 12:'00404b',
       28:'0096a3',44:'38f4ef',6:'660e00',22:'b53120',39:'ffa347',
       7:'581d00',23:'994e00',40:'ffda46'}
COLORS = np.array([list(bytes.fromhex(RGB[i])) for i in PAL],np.uint8).reshape(-1,4,3)

FONT = dict(zip("0123456789ACEFHILMOPRSTUX-",
  "75557 26227 71747 71717 55711 74717 74757 71111 75757 75717 25755 74447 74647 74644 55755 72227 44447 57755 75557 75744 75655 74717 72222 55557 55255 00700".split()))

def label(d, x,y,s,c,scale=1):
    for ch in s:
        for j,row in enumerate(FONT[ch]):
            for i in range(3):
                if int(row)&(4>>i):
                    a,b=x+scale*i,y+scale*j
                    d.rectangle((a,b,a+scale-1,b+scale-1),c)
        x+=4*scale

def texture(kind):
    im=Image.new('L',(96,80),1)
    d=ImageDraw.Draw(im)
    r=d.rectangle
    l=d.line
    # Raised frame with a dark welded seam.
    for x in (0,80):
        r((x,0,x+15,79),0)
        r((x+2,4,x+13,74),1)
        l((x+2,6,x+2,73),2)
        for y in (8,66):
            r((x+6,y,x+9,y+3),0)
        for y in (16,56): r((x,y,x+15,y+2),0)
    for y in (0,72):
        r((0,y,95,y+7),0)
        r((2,y+2,93,y+4),1)
    r((16,8,79,71),0)
    r((18,10,77,68),1)
    l((18,68,18,10,77,10),2,width=2)
    if kind=='V':
        for y in range(16,65,8):
            r((24,y,71,y+5),0)
            l((24,y+6,71,y+6),2)
    elif kind=='C':
        r((22,15,73,56),0)
        r((25,18,70,53),2)
        r((28,20,67,51),1)
        for y in range(24,50,5): l((29,y,66,y),2)
        l([(30,36),(38,36),(43,27),(49,43),(54,33),(57,36),(65,36)],3,2)
        for x in range(32,64,6): r((x,60,x+3,62),3)
    elif kind=='R':
        r((0,0,95,79),0)
        for x in range(0,96,24):
            r((x+2,0,x+21,79),1)
            r((x+4,0,x+7,79),2)
        for y in (8,56):
            r((0,y,95,y+15),0)
            for x in range(-16,96,16):
                d.polygon([(x,y+12),(x+8,y+3),(x+15,y+3),(x+7,y+12)],2)
        r((36,28,59,51),0)
        label(d,41,31,'X',3,4)
    elif kind=='E':
        r((16,8,79,79),0)
        for x in (19,49): r((x,26,x+27,76),1)
        label(d,25,9,'EXIT',3,3)
        for x in range(20,76,8): l((x,57,x+5,50),3,3)
    else:
        d.polygon([(20,15),(75,15),(75,52),(65,62),(30,62),(20,52)],2)
        d.polygon([(20,17),(75,17),(75,50),(65,60),(30,60),(20,50)],1)
        r((30,6,65,15),0)
        r((33,8,62,11),3)
        for x in (24,68):
            for y in (22,48): r((x,y,x+2,y+2),0)
        if kind=='N':
            label(d,33,26,'07',2,4)
        else:
            for x in range(38,59,6): l((x,48,x,55),0,3)
    return np.array(im)

def helmet():
    im=Image.new('L',(32,32),1)
    d=ImageDraw.Draw(im)
    # Helmet with a recessed visor.
    d.rectangle((0,0,31,31),0)
    for y,row in enumerate([
        '....1222221.....','..12233332221...','.1222222222221..',
        '.1211111111111..','121222222222212.','121000000000012.',
        '120332222223302.','110033222233001.','110002233220001.',
        '121100000000112.','.1221101101121..','.1210122221011..',
        '.1101200002101..','..101021121010..','..101021121010..',
        '...0121111210...','....01222210....','.....000000.....']):
        for x,c in enumerate(row):
            if c!='.': d.rectangle((1+x*2,y*2,2+x*2,1+y*2),int(c))
    return np.array(im)

def weapon():
    # 8 columns by 8 rows of hardware sprites. 0 = transparent, 1 = black.
    im=Image.new('L',(64,64))
    d=ImageDraw.Draw(im)
    r=d.rectangle
    l=d.line
    def shape(points,c):
        d.polygon(points,c,outline=1,width=2)
    shape([(16,38),(46,38),(63,56),(63,64),(0,64),(0,56)],2)
    for i in range(3):
        l((1+i*5,60,12+i*4,50),3,2)
    shape([(25,8),(38,8),(43,14),(55,46),(55,64),(8,64),(8,46),(20,14)],2)
    r((29,4,34,11),1)
    r((31,6,32,8),3)
    for y in (12,16,20,24):
        r((24,y,39,y+1),1)
    for x,s in [(21,-1),(42,1)]:
        l((x,15,x+s*10,46),3,2)
        l((x+s*2,23,x+s*11,55),1,2)
    shape([(22,26),(41,26),(47,42),(47,63),(16,63),(16,42)],1)
    r((22,28,41,33),3)
    r((26,28,37,32),1)
    r((30,29,33,31),2)
    r((20,36,43,40),2)
    r((18,42,45,59),2)
    r((22,44,41,55),1)
    for x in range(24,40,4): r((x,48,x+1,51),3)
    l((19,58,44,58),3)
    for x in (10,48):
        for y in range(44,63,5): r((x,y,x+5,y+1),1)
    return np.array(im)
