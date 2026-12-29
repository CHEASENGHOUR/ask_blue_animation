"""Two fixed diagnostic cameras using the portable Style C native rasterizer."""
import ctypes as c
from pathlib import Path
import subprocess as sp
import multiprocessing as mp
import tempfile
import sys
import numpy as np
import cv2 as cv
from director import Scene
from walk import contacts
cv.setNumThreads(1)
D=Path(__file__).parent
W,H=1024,800
def norm(a):return a/np.linalg.norm(a)
def camera(eye,look):
    f=norm(np.subtract(look,eye));r=norm(np.cross(f,[0,0,1]));u=np.cross(r,f)
    lens=5.55
    y,x=np.mgrid[:H,:W].astype('f')+.5
    rays=f+(x[:,:,None]-W/2)*r/(H*lens)-(y[:,:,None]-H/2)*u/(H*lens)
    dist=-eye[2]/np.minimum(-.01,rays[:,:,2])
    X,Y,_=(eye+rays*dist[:,:,None]).astype('f').transpose(2,0,1)
    grid=np.minimum(abs((X+.25)%.5-.25),abs((Y+.25)%.5-.25))
    bg=np.where(rays[:,:,2]<-.015,187+np.clip((dist-27)*1.4,-12,16)-36*np.clip((.012-grid)*120,0,1),203)
    args=np.array([*eye,*look,lens,0,0,0,-3,4,1,.72,1.6,1.42,4,1,1.62,-2,1.4,4.34,1,1.72]+[0]*52,'f')
    bg=187+(bg-187)*np.clip((46-dist)/15,0,1)
    return bg.astype('f'),X,Y,args
def setup(lib):
    global dll,st,mask,cameras,scenes
    dll=c.CDLL(str(lib));ptr=c.c_void_p
    dll.open_stage.argtypes=[c.c_char_p];dll.open_stage.restype=ptr
    st=dll.open_stage(str(D/'scene').encode());assert st
    dll.walking_cast.argtypes=[ptr,c.c_int]
    dll.walking_cast.restype=None
    dll.walking_cast(st,1)
    dll.style.argtypes=[c.c_int,ptr]
    dll.direct_frame.argtypes=[ptr]*3
    dll.render.argtypes=[ptr,c.c_int,c.c_int,c.c_int,ptr,ptr,ptr]
    for fn in (dll.style,dll.direct_frame,dll.render):fn.restype=None
    mask=np.zeros((H,W),'u1')
    dll.style(2,mask.ctypes.data)
    cameras=[camera([0,-29,5.6],[0,-.19,1.89])]+[camera([i*29,-.19,5.6],[0,-.19,1.89]) for i in [-1,1]]
    scenes=[Scene(dict(frames=150,set='sky',Red=dict(walk=name,origin=[float(-i*contacts()[-1]/2),0,0])))
            for i,name in [(-1,'left'),(1,'right')]]
def draw(data,idx):
    a,m,cue=data
    bg,x,y,q=cameras[idx]
    shade=bg.copy()
    for X,Y,Z in a['R']['shoes']:
        d=(x-X)**2+(y-Y)**2
        shade-=np.maximum(0,1.55-4*Z)*(56*np.exp(-d*17)+24*np.exp(-d*3))
    image=cv.cvtColor(shade.astype('u1'),cv.COLOR_GRAY2BGR)
    depth=np.zeros_like(shade)
    mask.fill(0)
    dll.direct_frame(st,m.ctypes.data,cue.ctypes.data)
    dll.render(st,750,W,H,q.ctypes.data,image.ctypes.data,depth.ctypes.data)
    z=1/np.maximum(depth,.01)
    outline=(cv.morphologyEx(z,cv.MORPH_GRADIENT,np.ones((3,3),'u1'))>.11)&(mask>0)
    image[outline]=(44,20,17)
    return cv.GaussianBlur(image,(3,3),.49)
def pair(k):
    data=scenes[k//150].sample(k%150)
    left,right=draw(data,0),draw(data,1+k//150)
    for image,title in [(left,"SIDE"),(right,"FRONT")]:
        cv.putText(image,title,(32,47),cv.FONT_HERSHEY_SIMPLEX,.79,(78,78,78),2,cv.LINE_AA)
    cv.putText(left,"LEFT" if k<150 else "RIGHT",(882,47),cv.FONT_HERSHEY_SIMPLEX,.79,(78,78,78),2,cv.LINE_AA)
    left[:,-2:]=143
    return cv.hconcat([left,right])
if __name__=='__main__':
    out=Path(sys.argv[1])
    with tempfile.TemporaryDirectory() as tmp:
        lib=Path(tmp)/'stage.so'
        sp.run(['g++','-std=c++17','-O3','-shared','-ffast-math','-fPIC',D/'scene/variant.cpp','-o',lib],check=True)
        setup(lib)
        if len(sys.argv)>2:
            for s in sys.argv[2:]:
                cv.imwrite(str(out/(s+'.jpg')),cv.resize(pair(int(s)),(1024,400),interpolation=cv.INTER_AREA))
        else:
            cmd=['ffmpeg','-v','error','-n','-f','rawvideo','-pix_fmt','bgr24','-s','2048x800','-framerate','30','-i','-','-an','-c:v','libx264','-threads','3','-pix_fmt','yuv420p','-crf','15','-movflags','+faststart',str(out)]
            with mp.get_context('fork').Pool(5) as pool,sp.Popen(cmd,stdin=sp.PIPE) as proc:
                for a in pool.imap(pair,range(300)):proc.stdin.write(a.tobytes())
                proc.stdin.close()
                if proc.wait():raise RuntimeError('Encode failed')
