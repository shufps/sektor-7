"""Nestopia backend for Blackout, with audio and controller input."""
import ctypes as c
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parent
DATA=ROOT/'data'
levels=json.loads((DATA/'levels.json').read_text())
labels={s.split()[2][1:]:int(s.split()[1],16) for s in (DATA/'labels.txt').read_text().splitlines()}
def read(k): return ram[labels[k]]
sound=[]
pad=set()
def find_core():
    if len(sys.argv)>1 and not sys.argv[1].startswith('--'):
        return sys.argv[1]
    for name in ('/usr/lib/x86_64-linux-gnu/libretro/nestopia_libretro.so',
                 '/usr/lib/libretro/nestopia_libretro.so',
                 ROOT/'.local'/'nestopia_libretro.so'):
        if Path(name).is_file():
            return str(name)
    raise SystemExit('Pass the path to nestopia_libretro.so as the first argument.')
core=c.CDLL(find_core())
class Game(c.Structure):
    _fields_=[('path',c.c_char_p),('data',c.c_char_p),('size',c.c_size_t),('meta',c.c_char_p)]

@c.CFUNCTYPE(c.c_bool,c.c_uint,c.c_void_p)
def env(cmd,data):
    if cmd==9:
        c.c_char_p.from_address(data).value=b"/tmp"
        return True
    if cmd==10:
        return c.c_int.from_address(data).value==1
    if cmd==3:
        c.c_bool.from_address(data).value=False
        return True
    return False

@c.CFUNCTYPE(None,c.c_void_p,c.c_uint,c.c_uint,c.c_size_t)
def video(ptr,w,h,pitch):
    global frame
    if ptr:
        frame=np.frombuffer(c.string_at(ptr,h*pitch),'<u4').reshape(h,-1)[:,:w]&0xffffff

@c.CFUNCTYPE(c.c_int16,c.c_uint,c.c_uint,c.c_uint,c.c_uint)
def controller(port,dev,index,key):
    return int(port==0 and key in pad)

@c.CFUNCTYPE(c.c_size_t,c.c_void_p,c.c_size_t)
def batch(ptr,n):
    sound.append(c.string_at(ptr,n*4))
    return n
@c.CFUNCTYPE(None)
def poll(): pass
core.retro_set_environment(env)
core.retro_set_video_refresh(video)
core.retro_set_input_poll(poll)
core.retro_set_input_state(controller)
core.retro_set_audio_sample_batch(batch)
core.retro_init()
rom=(ROOT/'blackout.nes').read_bytes()
core.retro_load_game.restype=c.c_bool
if not core.retro_load_game(c.byref(Game(b'blackout.nes',rom,len(rom),None))):
    raise SystemExit('Nestopia could not load the ROM.')
core.retro_get_memory_data.restype=c.c_void_p
core.retro_set_controller_port_device(0,1)
ram=(c.c_uint8*2048).from_address(core.retro_get_memory_data(2))
def step(*keys):
    global pad
    sound.clear()
    pad=set(keys)
    core.retro_run()

def rgb():
    return frame.astype('<u4').view(np.uint8).reshape(240,256,4)[:,:,2::-1]


def hold(t,*keys):
    for _ in range(t):step(*keys)

def snap(name):
    Image.fromarray(rgb()).resize((768,720),0).save(str(ROOT/'data'/f'{name}.png'))
    print(name, {k:read(k) for k in ('mode','level','cell','remain','enemy','hp','emp','alert')})
def close():
    core.retro_unload_game()
    core.retro_deinit()
if __name__=='__main__':
    hold(40)
    snap('cover')
    for s in ['intro','start','map','back']:
        hold(2,3)
        hold(18)
        snap(s)
    hold(3,8)
    snap('fire')
    hold(44,8)
    snap('kill')
    hold(30,4)
    snap('move')
    close()
