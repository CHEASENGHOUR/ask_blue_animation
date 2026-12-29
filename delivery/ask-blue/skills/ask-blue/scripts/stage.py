"""Native Style C stage. Supply the locally compiled library via runpy."""
import sys,ctypes as c,json,math
from pathlib import Path
import numpy as np,cv2 as cv
cv.setNumThreads(2)
D=Path(__file__).resolve().parent
W=D/'scene'
scale=4
h,w=480*scale,270*scale
m=json.loads((W/'movement.json').read_text())
dll=c.CDLL(library)
dll.open_stage.argtypes=[c.c_char_p];dll.open_stage.restype=c.c_void_p
stage=dll.open_stage(str(W).encode());assert stage
dll.render.argtypes=[c.c_void_p,c.c_int,c.c_int,c.c_int,c.c_void_p,c.c_void_p,c.c_void_p]
dll.render.restype=None
dll.occlude.argtypes=[c.c_void_p,c.c_int,c.c_int,c.c_void_p]
dll.occlude.restype=None
def unit(v):return v/np.linalg.norm(v)
def resize(a):return cv.resize(a,(w,h))
def at(a,v):return np.einsum('i,ijk->jk',a,v)
def sub(k,current):
    i=current["i"]
    shot=current;x0=shot["camera"]
    eye=np.array(x0[:3],float);target=np.array(x0[3:6])
    focal=x0[6];front=unit(target-eye)
    right=unit(np.cross(front,[0,0,1]));up=np.cross(right,front)
    def project(pos):
        v=np.array(pos)-eye
        return np.array([.28125+focal*right.dot(v)/front.dot(v),.5-focal*up.dot(v)/front.dot(v)])
    bird=shot['bird']
    lights=[(*bird[:2],bird[2]+.49,1,.55),(1.6,1.42,4,1,1.62),(-2,1.4,4.34,1,1.72)]
    if "light" in shot:lights[0]=shot["light"]
    if i>=3:lights+=[(-.6,-.9,5,1,2.27)]
    lights+=[(0,0,0,1,0)]*(10-len(lights))
    args=np.array([*x0,0,0,*np.ravel(lights),*bird,*shot.get('coin',[0]*3),shot['actors'].get('R',[0,0,0])[2],*shot['params']],'f')
    y,x=np.mgrid[:384,:216].astype('f')+.5
    u=x/384-.28125;v=.5-y/384
    rng=np.random.default_rng(120)
    directions=(front[:,None,None]+(right[:,None,None]*u+up[:,None,None]*v)/focal).astype('f')
    t=eye[2]/np.maximum(.00001,-directions[2])
    a,b,z=(eye[:,None,None]+t*directions).astype('f')
    floor=(b<2.61)&(b>-.865) if k<392 else (b<2.61)
    sky=directions[2]
    def ramp(values):
        return np.stack([np.interp(sky,[-.36,0,.095,.22,.42,.68],c) for c in zip(*values)],axis=2).astype('f')
    if i<2:
        bg=ramp([(120,70,53),(128,157,255),(95,159,255),(121,87,171),(98,41,47),(45,21,21)])
        radius=np.hypot(directions[0]+.034,sky-.093)
        bg+=np.exp(-radius[:,:,None]*11)*[58,144,180]+(radius[:,:,None]<.032)*[163,143,231]
        for n in (8,18,36,72):
            cloud=cv.resize(rng.normal(size=(n*3,n)).astype('f'),(216,384),interpolation=cv.INTER_CUBIC)
            bg+=cloud[:,:,None]*np.exp(-((sky-.18)/.18)**2)[:,:,None]*[2,4,7]
    else:
        bg=ramp([(60,27,18),(129,77,45),(137,77,33),(84,38,21),(48,23,12),(21,11,8)])
        for _ in range(112):
            xx,yy=rng.integers([0,0],[216,256])
            bg[yy,xx]+=rng.uniform(30,168)
    shade=np.ones_like(a)
    for actor in (shot[r] for r in shot["actors"]):
        for X,Y,Z in actor['shoes']:
            if Z<.25:
                shade-=floor*(.68*np.exp(-((a-X)/.31)**2-((b-Y+.03)/.39)**2)+.19*np.exp(-((a-X)/.63)**2-((b-Y+.3)/1.44)**2))
    dist=np.hypot(a,b)
    radius=dist if i==3 else abs(a)
    inlay=np.exp(-((radius-1.97)/.019)**2)+np.exp(-((radius-2.05)/.012)**2)
    pat=(np.sin(a*4+b*7+.7*np.sin(b*13))**16)*.05
    ground=np.array([49,30,20])*(1-pat[:,:,None])+inlay[:,:,None]*[28,126,190]
    if i>=3:ground+=np.exp(-.44*dist[:,:,None]**2)*[16,71,125]
    bg[floor]=(ground*np.clip(shade,.08,1)[:,:,None])[floor]
    bg=resize(np.uint8(np.clip(bg,0,255)))
    def draw(buffer,mirror=0):
        hh,ww=buffer.shape[:2]
        depth=np.zeros((hh,ww),'f') if mirror else resize((floor/t).astype('f'))
        args[8]=mirror
        dll.render(stage,k,ww,hh,args.ctypes.data,buffer.ctypes.data,depth.ctypes.data)
        return depth
    return bg,draw(bg)

lib=dll
lib.walking_cast.argtypes=[c.c_void_p,c.c_int]
lib.walking_cast.restype=None
lib.direct_frame.argtypes=[c.c_void_p]*3
lib.direct_frame.restype=None
lib.style.argtypes=[c.c_int,c.c_void_p]
lib.shutter.argtypes=[c.c_float]
lib.style.restype=lib.shutter.restype=None
mask=np.zeros((1920,1080),np.uint8)
lib.style(2,mask.ctypes.data)
detail=True
kernel=cv.getStructuringElement(cv.MORPH_ELLIPSE,(5,5))
shots=m
cuts={0,32,72,117,178,230,306,370,420,537,572,630,677,717,887,930,951,966,974,1009,1048,1074,1105,1190,1252,1292,1340,1379,1448,1530,1560,1613,1655,1698,1720,1780,1860}
def sample(k,t,custom=None):
    if custom:
        scene,frame=custom
        a,mat,cue=scene.sample(frame+t)
        lib.walking_cast(stage,scene.walking)
        lib.direct_frame(stage,mat.ctypes.data,cue.ctypes.data)
    else:
        lib.walking_cast(stage,0)
        lib.direct_frame(stage,None,None)
        a=shots[k]
    if t and not custom:
        b=shots[k+(1 if t>0 else -1)]
        a=a.copy()
        for key in ('camera','bird','coin','params'):
            x=np.array(a[key]);y=np.array(b[key])
            if x.shape==y.shape and abs(x-y).max()<2:
                a[key]=(x+(y-x)*abs(t)).tolist()
    lib.shutter(0 if custom else t)
    mask.fill(0)
    bg,z=sub(k,a)
    small=cv.resize(bg,(320,568) if detail else (180,320),interpolation=cv.INTER_AREA)
    blur=cv.GaussianBlur(small,(5,5),1.12)
    soft=cv.resize(cv.transform(blur,np.array([[.42,.17,.08,30],[.05,.45,.10,14],[.05,.16,.41,12]],np.float32)),(1080,1920))
    if 677<=k<717 or 887<=k<930:
        soft=cv.addWeighted(bg,.55,soft,.45,0)
    if detail:
        soft=cv.addWeighted(soft,.86,bg,.14,0)
    cv.copyTo(bg,mask,soft)
    cv.max(z,.01,z)
    cv.divide(1.,z,z)
    edge=cv.bitwise_and(cv.compare(cv.morphologyEx(z,cv.MORPH_GRADIENT,kernel),.115,cv.CMP_GT),mask)
    edge|=cv.morphologyEx(mask,cv.MORPH_GRADIENT,kernel)
    if detail:
        # Slim contact lines define fingers and the overlapping wing plates.
        fine=cv.morphologyEx(z,cv.MORPH_GRADIENT,np.ones((3,3),np.uint8))
        inside=(mask!=0)&(fine>.041)&(edge==0)
        soft[inside]=cv.addWeighted(soft,.62,np.full_like(soft,(44,20,17)),.38,0)[inside]
    soft[edge!=0]=(44,20,17)
    return soft
def render(k):
    if isinstance(k,tuple):
        from director import scene
        spec,j=k
        shot=scene(spec)
        def draw(t):
            return sample(shot.k,t,(shot,j))
        out=draw(0)
        exposure=shot.shutter_at(j) if hasattr(shot,"shutter_at") else shot.shutter
        if exposure and 0<j<shot.frames-1:
            sides=cv.addWeighted(draw(-exposure),.5,draw(exposure),.5,0)
            out=cv.addWeighted(out,.5,sides,.5,0)
        return cv.GaussianBlur(out,(3,3),.49)
    out=sample(k,0)
    if k not in cuts and k+1 not in cuts and any(a<=k<b for a,b in [(0,42),(423,473),(681,742),(804,881),(896,927),(944,969),(1030,1048),(1381,1406),(1548,1715)]):
        sides=cv.addWeighted(sample(k,-.21),.5,sample(k,.21),.5,0)
        out=cv.addWeighted(out,.5,sides,.5,0)
    out=cv.GaussianBlur(out,(3,3),.49 if detail else .57)
    return out
