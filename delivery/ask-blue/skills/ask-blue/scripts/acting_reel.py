from pathlib import Path
from acting import BEATS as tracks,build
from library import entries
BEATS={k:v for k,v in tracks.items() if k in entries()}
import walk_test as stage
import numpy as np,cv2 as cv
import subprocess as sp
import multiprocessing as mp
from PIL import Image,ImageDraw,ImageFont
import sys,tempfile
D=Path(__file__).parent
W,H=1280,800
def setup(lib):
    global labels,floor
    stage.W,stage.H=W,H
    stage.setup(lib)
    stage.dll.walking_cast(stage.st,3)
    bg,x,y,q=stage.cameras[0]
    floor=bg.copy()
    labels={}
    font=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-Bold.ttf',32)
    sub=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-Regular.ttf',19)
    for name in BEATS:
        for i,word in enumerate(['prepare','move','settle','hold']):
            tile=Image.new('RGB',(320,94),(187,187,187))
            pen=ImageDraw.Draw(tile);pen.text((27,11),name,font=font,fill=(42,47,56))
            pen.text((29,56),word,font=sub,fill=(71,79,89))
            labels[name,i]=np.asarray(tile)[:,:,::-1]
def draw(item):
    name,t=item
    stage.dll.walking_cast(stage.st,7 if name in ("lie_down","sleep_back","sleep_side","wake_up") else 3)
    data=build(name,t)
    bg,x,y,q=stage.cameras[0]
    bg[:]=floor
    if name in ('lie_down','sleep_back','sleep_side','wake_up'):
        bg-=29*np.exp(-((x/2.9)**8+(y/1.14)**6))
    if name in ('sit_down','sit_idle','stand_up'):
        bg-=22*np.exp(-(x*x+y*y)*1.56)
    img=stage.draw(data,0)
    i=sum(t>=a for a in BEATS[name])
    img[:94,:320]=labels[name,i]
    return img

def sheet(name):
    a,b,c,n=BEATS[name]
    times=[0,a//2,a,(a+b)//2,b,(b+c)//2,c,n-1]
    tiles=[cv.resize(draw((name,t)),(320,200),interpolation=3) for t in times]
    return np.vstack((np.hstack(tiles[:4]),np.hstack(tiles[4:])))
def render(out,names):
    if out.is_dir():
        with mp.get_context('fork').Pool(5) as pool:
            for name,img in zip(names,pool.imap(sheet,names)):
                cv.imwrite(str(out/(name+'.jpg')),img)
        return
    cmd=['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-framerate','30','-i','-','-an','-c:v','libx264','-threads','3','-pix_fmt','yuv420p','-crf','15','-movflags','+faststart',str(out)]
    with mp.get_context('fork').Pool(6) as pool,sp.Popen(cmd,stdin=sp.PIPE) as proc:
        for name in names:
            for frame in pool.imap(draw,[(name,t) for t in range(BEATS[name][-1])]):proc.stdin.write(frame.tobytes())
            print(name,flush=True)
        proc.stdin.close()
        if proc.wait():raise RuntimeError('Encode failed')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        lib=Path(tmp)/'stage.so'
        sp.run(['g++','-std=c++17','-O3','-fPIC','-ffast-math','-shared',D/'scene/variant.cpp','-o',lib],check=True)
        setup(lib)
        render(Path(sys.argv[1]),sys.argv[2:] or list(BEATS))
