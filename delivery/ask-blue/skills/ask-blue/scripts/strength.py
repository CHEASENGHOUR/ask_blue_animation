"""Optional camera and audio accents on the same 30 fps reaction clock."""
from pathlib import Path
import json
import wave
import numpy as np

# Zero-based arrival frames, independent of the rest of the edit.
ARRIVAL=dict(surprise_big=13,surprise_small=12,double_take=34,shock_freeze=10,
             scared_jump=13,realize=14,hype_jump=14,victory=13,excited_bounce=18,
             laugh_burst=12,angry_snap=13,high_five=18)
LEVELS={'small':(0,0,.30),'medium':(.08,4,.61),'big':(.15,3,.96)}
# Pairs in thousandths of the image height. No light, exposure or color cues.
KICK=np.array([[-3.2,5.2],[2.7,-4.1],[-1.8,2.6],[1.2,-1.9],[-.6,.95],[.28,-.41]])*.001
SOUNDS=Path(__file__).parent/'sounds'
SPF=1600

def ease(u):
    u=min(1.,max(0.,u))
    return u*u*(3-2*u)

def motion(name,level,t):
    amount,frames,_=LEVELS[level]
    if not frames:return 1.,0.,0.
    u=t-ARRIVAL[name]
    # Finish the move on the accent. Ease out after the hold.
    scale=1+amount*ease(1+u/frames)*(1-ease((u-15)/12))
    dx,dy=KICK[int(u)] if level=='big' and 0<=u<6 else (0.,0.)
    return scale,dx,dy

def camera(original,name,level,t):
    scale,x,y=motion(name,level,t)
    if scale==1 and not x and not y:return original
    c=np.array(original,float)
    forward=c[3:6]-c[:3]
    distance=np.linalg.norm(forward)
    forward/=distance
    right=np.cross(forward,[0,0,1])
    right/=np.linalg.norm(right)
    up=np.cross(right,forward)
    offset=(x*right+y*up)*distance/(scale*c[6])
    c[:3]=c[3:6]-forward*(distance/scale)+offset
    c[3:6]+=offset
    return c.tolist()

def events(timeline):
    cues=[]
    for i,(frame,_) in enumerate(timeline):
        if isinstance(frame,tuple) and frame[1]==0:
            shot=json.loads(frame[0])
            if 'strength' in shot:
                cues.append((i+ARRIVAL[shot['performance']],shot['strength']))
    return cues

def read_pcm(path):
    with wave.open(str(path),'rb') as f:
        channels=f.getnchannels()
        if channels not in (1,2) or f.getsampwidth()!=2:
            raise ValueError('Use 16-bit mono or stereo PCM WAV for strength mixing')
        x=np.frombuffer(f.readframes(f.getnframes()),'<i2').reshape(-1,channels)
        rate=f.getframerate()
    if rate!=48000:
        u=np.arange(round(len(x)*48000/rate))*(rate/48000)
        x=np.column_stack([np.interp(u,np.arange(len(x)),ch) for ch in x.T])
    return x.astype('f')

def soundtrack(frames,cues,out,music=None,audio=None):
    """Music gets its own envelope. Leave dialogue and other sounds in place."""
    n=frames*SPF
    mix=np.zeros((n,2),'f')
    for path,is_music in [(music,True),(audio,False)]:
        if not path:continue
        data=read_pcm(path)
        if abs(len(data)-n)>SPF:raise ValueError('Timed WAV must match the video duration')
        size=min(n,len(data))
        if is_music:
            for hit,level in cues:
                if level!='big':continue
                stop=max(0,(hit-12)*SPF)
                down=max(0,stop-SPF)
                resume=min(size,(hit+8)*SPF)
                end=min(size,resume+4*SPF)
                data[down:stop]*=np.linspace(1,0,stop-down)[:,None]
                data[stop:resume]=0
                data[resume:end]*=np.linspace(0,1,end-resume)[:,None]
        mix[:size]+=data[:size]
    for hit,level in cues:
        if level not in LEVELS or not 0<=hit<frames:raise ValueError('Invalid reaction sound')
        start=hit*SPF
        fx=read_pcm(SOUNDS/(level+'.wav'))[:n-start]
        # Lift the body of the transient without adding a second hit.
        fx=30000*np.tanh(fx*(1.8/30000))/np.tanh(1.8)
        mix[start:start+len(fx)]+=LEVELS[level][2]*fx
    peak=np.abs(mix).max()
    if peak>30000:mix*=30000/peak
    with out.open('xb') as f,wave.open(f,'wb') as w:
        w.setparams((2,2,48000,0,'NONE','NONE'))
        w.writeframes(np.rint(mix).astype('<i2').tobytes())
