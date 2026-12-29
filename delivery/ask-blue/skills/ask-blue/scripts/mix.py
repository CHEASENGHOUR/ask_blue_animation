"""Mix local dialogue and sound effect WAVs on the animation frame clock."""
import argparse
import json
from pathlib import Path
import wave
import numpy as np
from render import plan

def mix(script,cues,output):
    frames=len(plan(json.loads(script.read_text())))
    # Two channels, 48 kHz, exactly 1600 samples per video frame.
    samples=np.zeros((frames*1600,2),'f')
    for row in json.loads(cues.read_text()):
        pos=row['frame']*1600
        if type(pos)!=int or pos<0:raise ValueError('Invalid cue position')
        with wave.open(str(cues.parent/row['file']),'rb') as src:
            channels=src.getnchannels()
            if src.getsampwidth()!=2 or channels not in (1,2):
                raise ValueError('Use 16-bit mono or stereo PCM WAV')
            data=np.frombuffer(src.readframes(src.getnframes()),'<i2').reshape(-1,channels)
            duration=round(len(data)*48000/src.getframerate())
        if pos+duration>len(samples):raise ValueError('Sound runs past the last frame')
        for side in range(2):
            samples[pos:pos+duration,side]+=row.get('gain',1)*np.interp(
                np.arange(duration)*len(data)/duration,np.arange(len(data)),data[:,side%channels])
    peak=np.abs(samples).max()
    if peak>31000:samples*=31000/peak
    with output.open('xb') as stream,wave.open(stream,'wb') as dst:
        dst.setparams((2,2,48000,0,'NONE','NONE'))
        dst.writeframes(samples.astype('<i2').tobytes())

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for arg in ['script','cues','output']:ap.add_argument(arg,type=Path)
    mix(**vars(ap.parse_args()))
