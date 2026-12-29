"""Render the labeled fixed-camera locomotion review using the walking stage."""
from pathlib import Path
import multiprocessing as mp
import subprocess as sp
import tempfile,sys
import cv2 as cv
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import walk_test as stage
from director import Scene
from locomotion import MOVES,sample_pose
D=Path(__file__).parent
W,H=1440,900

def init(lib):
    global scenes,labels
    stage.W,stage.H=W,H
    stage.setup(lib)
    scenes={};labels={}
    font=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-Bold.ttf',34)
    for name,length in MOVES.items():
        first=sample_pose(0,name)[0]
        last=sample_pose(length-1,name)[0]
        x,y,_=-(first+last)/2
        if name in ('start_walk','stop_walk'):
            # Same world position and stride phase across the label change.
            x=-1.6375+(1.6375 if name=='stop_walk' else 0)
            y=0
        origin=[float(x),float(y)-.19,0]
        scenes[name]=Scene(dict(frames=length,set='sky',Red=dict(walk=name,origin=origin)))
        sticker=Image.new('RGB',(423,68),(187,187,187))
        pen=ImageDraw.Draw(sticker)
        pen.text((29,11),name,font=font,fill=(43,49,58))
        labels[name]=np.array(sticker)[:,:,::-1]
def draw(item):
    name,t=item
    img=stage.draw(scenes[name].sample(t),0)
    img[:68,:423]=labels[name]
    return img
def render(out):
    if out.is_dir():
        for name,n in MOVES.items():
            cols=[cv.resize(draw((name,t)),(320,200),interpolation=cv.INTER_AREA) for t in [0,n//4,n//2,3*n//4,n-1]]
            cv.imwrite(str(out/(name+'.jpg')),cv.hconcat(cols))
        return
    cmd=['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-framerate','30','-i','-','-an','-c:v','libx264','-threads','3','-pix_fmt','yuv420p','-crf','15','-movflags','+faststart',str(out)]
    items=[(n,t) for n,length in MOVES.items() for t in range(length)]
    with mp.get_context('fork').Pool(6) as pool,sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for i in range(0,len(items),24):
            for frame in pool.imap(draw,items[i:i+24]):proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():raise RuntimeError('FFmpeg failed')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        lib=Path(tmp)/'stage.so'
        sp.run(['g++','-std=c++17','-O3','-fPIC','-ffast-math','-shared',D/'scene/variant.cpp','-o',lib],check=True)
        init(lib)
        render(Path(sys.argv[1]))
