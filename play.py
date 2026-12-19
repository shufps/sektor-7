"""Small Nestopia frontend. The game loop, graphics and sound run in the ROM."""
import ctypes as c
from ctypes.util import find_library
from time import perf_counter
import tkinter as tk
from PIL import Image, ImageTk
import numpy as np
import nes

# A queued SDL audio device plays the stereo samples supplied by Nestopia.
class AudioSpec(c.Structure):
    _fields_=[('freq',c.c_int),('format',c.c_uint16),('channels',c.c_uint8),
              ('silence',c.c_uint8),('samples',c.c_uint16),('padding',c.c_uint16),
              ('size',c.c_uint32),('callback',c.c_void_p),('userdata',c.c_void_p)]

class Audio:
    device=0
    muted=False
    def __init__(self):
        lib=find_library('SDL2-2.0')
        if not lib: return
        self.sdl=c.CDLL(lib)
        if self.sdl.SDL_Init(16)!=0: return
        wanted=AudioSpec(48000,0x8010,2,0,1024)
        self.device=self.sdl.SDL_OpenAudioDevice(None,0,c.byref(wanted),None,0)
        if self.device:self.sdl.SDL_PauseAudioDevice(self.device,0)
    def queue(self):
        if not self.device or self.muted: return
        if self.sdl.SDL_GetQueuedAudioSize(self.device)>16000:
            self.sdl.SDL_ClearQueuedAudio(self.device)
        pcm=(np.frombuffer(b''.join(nes.sound),np.int16)//3).tobytes()
        self.sdl.SDL_QueueAudio(self.device,pcm,len(pcm))
    def close(self):
        if self.device:
            self.sdl.SDL_CloseAudioDevice(self.device)
            self.sdl.SDL_Quit()

keys={'left':6,'right':7,'up':4,'down':5,'a':6,'d':7,'w':4,'s':5,
      'space':8,'x':8,'z':0,'b':0,'return':3,'kp_enter':3,'tab':2,
      'shift_l':2,'shift_r':2,'q':6,'e':7,'p':3}
root=tk.Tk()
root.title('SEKTOR 07  /  BLACKOUT     ·     Nestopia')
root.configure(bg='#101114')
root.resizable(False,False)
height=720 if root.winfo_screenheight()>=860 else 480
size=(round(height*1.219048),height)
canvas=tk.Label(root,bg='#08090c',borderwidth=0)
canvas.pack()
helptext=tk.Label(root,bg='#101114',fg='#ffd45c',font=('Monospace',10),pady=8)
helptext.pack()
audio=Audio()
held=set()
tapped=set()
active=True
deadline=perf_counter()
def press(e):
    k=e.keysym.lower()
    if k=='escape':
        root.destroy()
        return
    if k=='m' and k not in held: audio.muted=not audio.muted
    if k not in held:tapped.add(k)
    held.add(k)
    return 'break'
def release(e):
    held.discard(e.keysym.lower())
def focus(e):
    global active,deadline
    active=e.type==tk.EventType.FocusIn
    deadline=perf_counter()
    if not active:
        held.clear()
        tapped.clear()
def update():
    global deadline
    now=perf_counter()
    if active:
        if now-deadline>.1: deadline=now
        while now>=deadline:
            down=held|tapped
            pad={keys[k] for k in down if k in keys}
            if 'q' in down or 'e' in down:pad.add(2)
            nes.step(*pad)
            audio.queue()
            tapped.clear()
            deadline+=1/60
        image=Image.fromarray(nes.rgb()).resize(size,Image.Resampling.NEAREST)
        canvas.image=ImageTk.PhotoImage(image)
        canvas.configure(image=canvas.image)
        if nes.read('mode')==2:
            message='WASD Move/turn · Q/E Strafe · Space Fire · B EMP · Enter Map'
        else:
            message='Enter Start/resume · Tab Difficulty · M Mute · Esc Quit'
        helptext.configure(text=message if audio.device else message+'  [muted]')
    else:
        helptext.configure(text='PAUSE  ·  Click the window to resume')
    root.after(max(1,round((deadline-perf_counter())*1000)) if active else 80,update)

root.bind('<KeyPress>',press)
root.bind('<KeyRelease>',release)
root.bind('<FocusOut>',focus)
root.bind('<FocusIn>',focus)
try:
    nes.hold(32)
    print('Nestopia ready. SDL audio is', 'on' if audio.device else 'unavailable',flush=True)
    update()
    root.mainloop()
finally:
    audio.close()
    nes.close()
