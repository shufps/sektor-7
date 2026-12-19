"""Play from the title through the ending using controller inputs only."""
from nes import *
from collections import deque
from subprocess import Popen,PIPE
import tempfile

A,B,UP,LEFT,RIGHT,SELECT,START=8,0,4,6,7,2,3
movie='--record' in sys.argv
samples=0
audio=tempfile.TemporaryFile()
video=None
if movie:
    video=Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
        '-s','256x240','-framerate','60','-i','-','-vf','scale=878:720:flags=neighbor,setsar=1',
        '-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p',
        str(DATA/'run.mp4')],stdin=PIPE)
def play(n,*keys):
    global samples
    for _ in range(n):
        step(*keys)
        if movie and not video.stdin.closed:
            video.stdin.write(rgb().tobytes())
            audio.write(b''.join(sound))
        samples+=1
def press(key):
    play(2,key)
    play(15)
def orient(d):
    angle=read('angle')+256*(read('quadrant')%4)
    delta=(d*256-angle+512)%1024-512
    # Match the game's tap ramp followed by ten pixels per frame.
    frames=min(range(54),key=lambda n:abs(abs(delta)-([0,3,8][n] if n<3 else 16+10*(n-3))))
    play(frames,RIGHT if delta>=0 else LEFT)
    play(4)
def require(mode):
    assert read('mode')==mode,(read('mode'),mode,read('level'),read('cell'))
def begin(hard=False):
    hold(32)
    require(0)
    if hard:press(SELECT)
    assert read('hard')==hard
    play(66)
    press(START)
    require(1)
def deck(n):
    meta=levels[n]
    cells=list(map(tuple,meta['cells']))
    guards=meta['guards']
    dirs=[(0,-1),(1,0),(0,1),(-1,0)]
    exits=set(map(tuple,meta['exits']))
    assert read('level')==n
    play(46)
    press(START)
    require(2)
    if n==0:
        snap('start')
        press(START)
        require(3)
        snap('map')
        play(50)
        press(START)
        require(2)
    for count in range(120):
        if read('mode')!=2:break
        state=cells[read('cell')]
        enemies={tuple(g[:2]):i for i,g in enumerate(guards) if ram[0x510+i]}
        assert len(enemies)==read('remain')
        q=deque([(state,[])])
        seen={state}
        while q:
            pos,path=q.popleft()
            if pos in enemies and enemies[pos]==7 and len(enemies)>1:continue
            if (pos in enemies if enemies else pos in exits):break
            for d,(a,b) in enumerate(dirs):
                dest=(pos[0]+a,pos[1]+b)
                if dest in seen or dest not in cells:continue
                seen.add(dest)
                q.append((dest,path+[(d,dest)]))
        else:
            raise RuntimeError(f'unreachable {enemies} from {state}')
        if not path:
            play(18)
            continue
        d,dest=path[0]
        orient(d)
        if dest in enemies:
            target=enemies[dest]
            print(n,state,'aiming at',dest,'target',target,'seen',read('enemy'), 'hp',read('hp'))
            assert read('enemy')==target and read('best')<16
            if guards[target][2]>10:
                snap('boss')
                play(10 if read("hard") else 36)
            elif target==0 and n==0:
                snap('guard')
                play(9)
            if read('emp') and guards[target][2]>=5:
                press(B)
                if target==7 and read('hard'):
                    play(6)
                    press(B)
            for _ in range(400):
                if not ram[0x510+target]:break
                play(1,A)
            assert ram[0x510+target]==0
            play(21)
        else:
            play(2,UP)
            play(13)
            assert read('mode')!=2 or cells[read('cell')]==dest,(state,dest,cells[read('cell')])
    play(10)
    require(1 if n<2 else 5)
    assert read('remain')==0
    print('Cleared deck',n+1,samples)
def campaign():
    begin('--hard' in sys.argv)
    for n in range(3):deck(n)
    snap('ending')
    play(105)
    print(samples,'frames')
    if movie:
        video.stdin.close()
        assert video.wait()==0
        audio.seek(0)
        import subprocess
        subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(DATA/'run.mp4'),'-f','s16le','-ar','48000','-ac','2','-i','pipe:0','-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart',str(ROOT/'blackout.mp4')],stdin=audio,check=True)
        (DATA/'run.mp4').unlink()
    press(START)
    require(0)
    press(START)
    press(START)
    play(1200)
    require(4)
    snap('lost')
    press(START)
    require(2)
    assert read('hp')==9
    print('Defeat and retry OK')

try:campaign()
finally:
    close()
    audio.close()
