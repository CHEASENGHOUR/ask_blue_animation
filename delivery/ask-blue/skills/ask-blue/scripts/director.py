"""Data-only authoring. All coordinates use the Style C rig's world space."""
from functools import lru_cache
from pathlib import Path
import math
import numpy as np

POSES=np.memmap(Path(__file__).parent/'scene/movement.bin',dtype='<f4',mode='r',shape=(1980,152,3,4))
SETS=['sky','fair','lift','theatre','city']
SHAPES=['orb','box','rod','ring','capsule','triangle']
HANDS={'Blue':(37,84),'Red':(0,118)}
BIRD='yaw pitch roll spread phase power tuck head blink look tail bob beak gap signal'.split()

def require(ok,message):
    if not ok: raise ValueError(message)

def fields(obj,names):
    require(isinstance(obj,dict) and not set(obj)-set(names),'Expected fields from '+', '.join(names))

def vector(v,n):
    require(isinstance(v,list) and len(v)==n and all(type(x) in (float,int) and -10000<x<10000 for x in v),
            f'Expected {n} finite numeric coordinates')
    return np.array(v,float)

def track(value,n):
    if n==1 and type(value) in (float,int): value=[value]
    if isinstance(value,list) and value and isinstance(value[0],list):
        keys=np.array([vector(row,n+1) for row in value])
        times=keys[:,0]; points=keys[:,1:]
        require(np.all(np.diff(times)>0),'Keyframes must increase')
        slopes=np.zeros_like(points)
        if len(times)>2:
            delta=np.diff(points,axis=0)/np.diff(times)[:,None]
            a,b=delta[:-1],delta[1:]
            np.divide(2*a*b,a+b,out=slopes[1:-1],where=a*b>0)
        def evaluate(t):
            if t<=times[0]:return points[0]
            if t>=times[-1]:return points[-1]
            j=int(times.searchsorted(t));i=j-1
            dt=times[j]-times[i];u=(t-times[i])/dt
            return points[i]+(points[j]-points[i])*u*u*(3-2*u)+dt*u*(1-u)*((1-u)*slopes[i]-u*slopes[j])
        return evaluate
    v=vector(value,n)
    return lambda t:v

def rotation(angles):
    a,b,c=np.cos(angles);d,e,f=np.sin(angles)
    return np.array([[b*c,c*d*e-a*f,a*c*e+d*f],[b*f,a*c+d*e*f,a*e*f-c*d],[-e,b*d,a*b]])

def move(m,ids,pivot,r,offset=0):
    q=m[ids]
    q[:,:,:3]=r@q[:,:,:3]
    q[:,:,3]=(q[:,:,3]-pivot)@r.T+pivot+offset
    m[ids]=q

def unit(v):
    return v/max(np.linalg.norm(v),1e-9)

def limb(m,i,target,pole):
    # Analytic two-bone IK. Keep the bend on the selected side of the limb.
    start=m[i,:,3].copy()
    axis=unit(target-start)
    length=np.linalg.norm(target-start)
    require(.02<length<1.39,f'Unreachable limb {i} at distance {length:.3f}')
    normal=unit(np.cross(axis,pole))
    require(np.linalg.norm(normal)>.9,'Choose a different elbow or knee pole')
    reach=max(.57 if i%37 in (3,19) else .66,length*.501)
    mid=(start+target)/2+np.cross(normal,axis)*math.sqrt(reach**2-length**2/4)
    for j,a,b in [(i,start,mid),(i+1,mid,target)]:
        m[j]=np.column_stack((normal,np.cross(normal,unit(b-a)),b-a,a))

def trajectory(value,arc):
    path=track(value,3)
    if arc is None:return path
    fields(arc,['start','end','gravity'])
    a,b,g=vector([arc.get('start'),arc.get('end'),arc.get('gravity',9.81)],3)
    require(a<b and 0<g<=100,'Invalid projectile interval or gravity')
    def flight(t):
        if t<=a or t>=b:return path(t)
        u=(t-a)/(b-a)
        return path(a)*(1-u)+path(b)*u+np.array([0,0,.5*g*(t-a)*(b-t)/900])
    return flight

def anchors(items,actors):
    require(isinstance(items,list),'Provide an array of anchors')
    result=[]
    for item in items:
        fields(item,['on','offset','weight'])
        key=item.get('on','')
        require(isinstance(key,str) and '.' in key,'Expected Actor.joint')
        actor,joint=key.split('.',1)
        require(actor in actors,'Missing anchor actor')
        base,g=HANDS[actor]
        joints={'head':base,'leftHand':g,'rightHand':g+17,'leftFoot':base+17,'rightFoot':base+33}
        require(joint in joints,'Unknown anchor joint')
        result.append((joints[joint],track(item.get('offset',[0,0,0]),3),track(item.get('weight',1),1)))
    def apply(pos,m,t):
        for j,offset,weight in result:
            amount=np.clip(weight(t)[0],0,1)
            pos=pos+(m[j,:,3]+offset(t)-pos)*amount
        return pos
    return apply

def actor(obj,name):
    if isinstance(obj,dict) and 'walk' in obj:
        fields(obj,['walk','origin'])
        from walk import frame
        direction=obj['walk']
        from locomotion import MOVES,apply
        if isinstance(direction,str) and direction in MOVES:
            origin=vector(obj.get('origin',[0,0,0]),3)
            return lambda m,t:apply(m,name,t,direction,origin)
        require(direction in ('left','right'),'Walk left or right')
        origin=vector(obj.get('origin',[0,0,0]),3)
        return lambda m,t:frame(m,name,min(149,max(0,t)),direction,origin)
    base,glove=HANDS[name]
    channels=dict(jaw=1,root=3,turn=1,lean=3,head=3,lids=1,**{side+k:n for side in ('left','right')
        for k,n in [('Hand',3),('Wrist',3),('Curl',5),('Foot',3),('Pole',3)]})
    fields(obj,channels)
    tracks={k:track(v,channels[k]) for k,v in obj.items()}
    def apply(m,t):
        c={k:fn(t) for k,fn in tracks.items()}
        def xyz(k):return c.get(k,[0,0,0])
        if 'jaw' in c:
            # Transfer the mouth in head-local coordinates from the speaking rig.
            source=POSES[792 if name=='Blue' else 1423]
            reference=source[base]
            target=m[base]
            rot=target[:,:3]@np.linalg.inv(reference[:,:3])
            weight=np.clip(c['jaw'][0],0,1)
            for j in (base+34,base+35,base+36):
                opened=rot@source[j]
                opened[:,3]+=target[:,3]-rot@reference[:,3]
                m[j]+=weight*(opened-m[j])
        body=list(range(base,base+37))+list(range(glove,glove+34))
        center=m[base+1,:,3].copy()
        move(m,body,center,rotation([0,0,c.get('turn',[0])[0]]),xyz('root'))
        torso=[base+j for j in (0,1,2,3,4,18,19,20,34,35,36)]+list(range(glove,glove+34))
        move(m,torso,m[base+1,:,3].copy(),rotation(xyz('lean')))
        face=[base+j for j in (0,2,18,34,35,36)]
        move(m,face,m[base,:,3].copy(),rotation(xyz('head')))
        if 'lids' in c:
            for j in (2,18):m[base+j,:,2]*=np.clip(c['lids'][0],.04,1)
        for side,off,sg in [('left',0,-1),('right',1,1)]:
            i=base+3+16*off;g=glove+17*off
            palm=m[g,:,3].copy()
            goal=c.get(side+'Hand',palm)
            move(m,list(range(g,g+17)),palm,rotation(xyz(side+'Wrist')),goal-palm)
            if side+'Hand' in c or side+'Pole' in c:
                limb(m,i,goal,c.get(side+'Pole',[sg*.45,.68,-1]))
            if side+'Curl' in c:
                for finger,angle in enumerate(c[side+'Curl']):
                    j=g+2+3*finger
                    for joint in range(j,j+3):
                        move(m,list(range(joint,j+3)),m[joint,:,3].copy(),
                             rotation([0,angle*(-1 if name=='Blue' else 1)*.45,0]))
            if side+'Foot' in c:
                foot=c[side+'Foot']
                limb(m,i+2,foot,[sg*.1,-1,.15])
                m[i+14,:,3]=foot
        return m[[base+17,base+33],:,3].tolist()
    return apply

class Scene:
    def __init__(self,s):
        fields(s,['frames','pose','set','camera','Blue','Red','Pip','props','caption','light','shutter'])
        self.frames=s.get('frames')
        require(type(self.frames)==int and 1<=self.frames<=9000,'Use 1–9000 frames per shot')
        self.k=s.get('pose',750)
        require(type(self.k)==int and 717<=self.k<887,'Use a two-character starting pose from 717–886')
        self.setting=SETS.index(s.get('set','lift'))
        self.camera=track(s.get('camera',[0,-6.25,2.65,0,-.35,2.22,.85]),7)
        self.light=track(s.get('light',[0,-1,4,1,.5]),5)
        self.actors={k:actor(s[k],k) for k in HANDS if k in s}
        self.walking=sum(bit for role,bit in [('Red',1),('Blue',2)] if role in self.actors and 'walk' in s[role])
        self.shutter=s.get('shutter',0)
        require(type(self.shutter) in (int,float) and 0<=self.shutter<=.5,'Invalid shutter')
        self.pip={}
        if 'Pip' in s:
            fields(s['Pip'],['at','anchors',*BIRD])
            require('at' in s['Pip'],'Pip needs a foot position')
            self.pip={k:track(v,3 if k=='at' else 1) for k,v in s['Pip'].items() if k!='anchors'}
            self.perch=anchors(s['Pip'].get('anchors',[]),self.actors)
        props=s.get('props',[])
        require(isinstance(props,list) and len(props)<=500,'Use up to 500 shapes')
        self.props=[]
        for p in props:
            fields(p,['shape','at','size','to','color','radius','background','anchors','arc','third'])
            kind=SHAPES.index(p.get('shape'))
            color=p.get('color','ffb438')
            require(isinstance(color,str) and len(color)==6,'Use six hex digits')
            rgb=list(bytes.fromhex(color))
            require(len(rgb)==3,'Invalid color')
            self.props.append((kind,trajectory(p.get('at'),p.get('arc')),track(p.get('to' if kind in (2,4,5) else 'size'),3),
                               rgb,track(p.get('radius',.03),1),int(not p.get('background')),anchors(p.get('anchors',[]),self.actors),
                               track(p.get('third') if kind==5 else [0,0,0],3)))
        self.sample(0)

    def sample(self,t):
        mat=POSES[self.k].copy()
        for name,(base,g) in HANDS.items():
            if name not in self.actors:
                mat[base:base+37,0,3]=50
                mat[g:g+34,0,3]=50
        cam=self.camera(t)
        require(.01<cam[6]<10 and np.linalg.norm(cam[:2]-cam[3:5])>.01,'Invalid camera')
        shot=dict(camera=cam.tolist(),i=self.setting,actors={},params=[0]*4+[self.setting]+[0]*4,
                  light=self.light(t).tolist(),bird=[0,0,0,1])
        for name,fn in self.actors.items():
            key=name[0];shot['actors'][key]=[0,0,0]
            shot[key]={'shoes':fn(mat,t)}
        cue=[0.]*20
        if self.pip:
            values={k:fn(t) for k,fn in self.pip.items()}
            pos=self.perch(values['at'],mat,t);shot['bird']=[*pos,1]
            cue=[1,*pos,*[values.get(k,[{'phase':t*.44,'power':1}.get(k,0)])[0] for k in BIRD]]
            cue.insert(16,t/30)
        cue.append(len(self.props))
        for kind,start,size,color,radius,sharp,anchor,third in self.props:
            a=anchor(start(t),mat,t);d=size(t);r=radius(t)[0]
            require(np.max(np.abs([*a,*d,r]))<100 and r>0,'Invalid shape extent')
            if kind in (2,4,5):require(np.linalg.norm(a-d)>.0001,'Zero length shape')
            if kind not in (2,4,5):require(np.min(d)>0,'Use positive dimensions')
            cue.extend([kind,*a,*d,*color,r,sharp,*third(t)])
        return shot,mat,np.array(cue,'f')

@lru_cache(maxsize=16)
def scene(spec):
    import json
    shot=json.loads(spec)
    if isinstance(shot,dict) and "performance" in shot:
        from acting import Performance
        return Performance(shot)
    return Scene(shot)
