"""CMU ZYX BVH -> world joints -> contact-constrained Style C rig."""
from pathlib import Path
from functools import lru_cache
import numpy as np
from director import POSES,rotation,move,unit,limb

def capture(path):
    header,motion=Path(path).read_text().split('MOTION')
    rows=motion.strip().splitlines()
    assert abs(float(rows[1].split()[-1])-1/120)<1e-6
    data=np.loadtxt(rows[2:])[1:] # first frame is the BVH alignment pose
    joint={};orient={};stack=[];idx=3
    for line in header.splitlines():
        words=line.split()
        if not words:continue
        if words[0] in ('ROOT','JOINT','End'):name=words[1]
        elif words[0]=='{':stack.append(name)
        elif words[0]=='}':stack.pop()
        elif words[0]=='OFFSET':offset=np.array(words[1:],float)
        elif words[0]=='CHANNELS':
            assert words[-3:]==['Zrotation','Yrotation','Xrotation']
            local=np.array([rotation(v) for v in np.radians(data[:,idx:idx+3][:,::-1])])
            idx+=3
            if len(stack)==1:
                joint[name]=data[:,:3];orient[name]=local
            else:
                parent=stack[-2]
                joint[name]=joint[parent]+orient[parent]@offset
                orient[name]=orient[parent]@local
    assert idx==data.shape[1]
    return joint

DIR=Path(__file__).parent/'motion'
Z=np.array([0.,0.,1.])
def rz(a):return rotation([0,0,a])
def smooth(x):
    x=max(0.,min(1.,x))
    return x*x*(3-2*x)
def fade(t,a,b):return smooth((t-a)/(b-a))

@lru_cache(None)
def source(n):
    j=capture_cache(n)
    # Project captured joints into a horizontal pelvis frame.
    side=j['LeftUpLeg']-j['RightUpLeg']
    yaw=np.unwrap(np.arctan2(-side[:,2],side[:,0]))
    if n=='17':
        yaw=np.maximum.accumulate(np.clip((yaw-yaw[261])/(yaw[333]-yaw[261]),0,1))
    forward=np.stack((np.sin(yaw),np.zeros(len(yaw)),np.cos(yaw)),1)
    if n=='17':forward=np.stack((np.sin(yaw*np.pi/2),np.zeros(len(yaw)),np.cos(yaw*np.pi/2)),1)
    def proj(v):return np.sum(v*forward,axis=1)
    out=[yaw,j['Hips'][:,1],proj(j['Neck']-j['Hips']),
         proj(j['LeftArm']-j['RightArm'])]
    for side in ['Left','Right']:
        foot=j[side+'Foot']
        out.extend([proj(j[side+'Hand']-j['Hips']),proj(j[side+'ForeArm']-j['Hips']),
                    foot[:,1],proj(foot-j['Hips']),j[side+'ToeBase'][:,1]-foot[:,1]])
    return np.stack(out,axis=1)

# Heel contacts in the three clips, excluding their alignment frame.
LAND=[23,39,55,71,87,103,119,135]
def sample(n,t):
    data=source(n)
    x=np.clip(t,0,len(data)-1.001);i=int(x)
    return data[i]+(data[i+1]-data[i])*(x-i)

def raw_motion(t):
    turn=sample('17',np.interp(t,[0,8,23,39,55],[236,262,320,395,462]))
    walk=sample('15',np.interp(t,[23,39,55,71,87,103],[0,58,127,194,262,331]))
    stop=sample('34',np.interp(t,[71,87,103,119,135,149],[0,50,114,183,251,322]))
    blend=fade(t,32,48)
    v=turn*(1-blend)+walk*blend
    v[0]=walk[0]*blend
    return v+(stop-v)*fade(t,76,96)

@lru_cache(2048)
def motion(t):
    # Smooth the joins between captures without filtering the locked feet.
    return sum(w*raw_motion(t+j) for j,w in enumerate([1,3,6,7,6,3,1],-3))/27

def turning(t):
    return sample('17',np.interp(t,[9,30],[260,335]))[0]*np.pi/2

# Measure the support envelope of the actual shoe for no-slip roll.
@lru_cache(None)
def sole():
    file=DIR.parent/'scene/cast.bin'
    n=int(np.fromfile(file,'<i4',1)[0])
    v=np.fromfile(file,'<f4',n*8,offset=16).reshape(n,8)
    pts=v[v[:,6]==17,1:3].astype(float)
    angle=np.linspace(-.5,.8,1301)
    height=np.array([-np.min(pts@[np.sin(a),np.cos(a)]) for a in angle])
    roll=np.cumsum(height)*.001
    return angle,height,roll-roll[500]

def shoe(place,yaw,pitch):
    a,h,r=sole()
    pos=place+rz(yaw)@np.array([0,-np.interp(pitch,a,r),np.interp(pitch,a,h)])
    return pos,rz(yaw)@rotation([pitch,0,0])

# The source ankle moves along a 3D swing arc. Map it between fixed contacts.
@lru_cache(None)
def swing(i):
    n,start,end=[('17',276,320),('17',339,395),('15',79,127),
                 ('15',148,194),('15',214,262),('34',70,114),
                 ('34',135,183),('34',205,251)][i]
    j=capture_cache(n)
    p=j[('Left' if i%2==0 else 'Right')+'Foot'][start:end+1]
    d=p[-1]-p[0];d[1]=0
    u=np.maximum.accumulate(np.clip((p-p[0])@d/(d@d),0,1))
    v=p[:,1]-np.linspace(p[0,1],p[-1,1],len(p))
    return u,np.maximum(v,0)/v.max()

@lru_cache(None)
def capture_cache(n):return capture(DIR/f'16_{n}.bvh')

# Scale measured horizontal step lengths to stylized legs and broaden the stance.
@lru_cache(None)
def contacts():
    lengths=[]
    for n,t,k in [('15',127,1),('15',194,-1),('15',262,1),('34',114,-1),('34',183,1)]:
        j=capture_cache(n)
        lengths.append(k*(j['LeftFoot'][t,2]-j['RightFoot'][t,2])*.077)
    return np.cumsum([.30,.43,*lengths,.085])

def foot(t,side):
    # side 0 leads the turn. Each plant has its own immutable world transform.
    place=np.array([.205*(1-2*side),0.,0.]);yaw=0.
    for i in range(side,8,2):
        end=LAND[i];start=end-(12 if i else 11)
        bend=.19 if i==0 else .33 if i<7 else .15
        heel=-.17 if i<7 else -.08
        target=np.array([contacts()[i],-.19+(.17 if not side else -.17),0.])
        angle=(1.035 if i==0 else np.pi/2)+(.049 if not side else -.049)
        if t<start-4:break
        if t<start:
            return shoe(place,yaw,bend*fade(t,start-4,start))
        if t<end:
            f=(t-start)/(end-start)
            u,v=swing(i)
            idx=np.linspace(0,1,len(u))
            progress=.75*np.interp(f,idx,u)+.25*smooth(f)
            a,_=shoe(place,yaw,bend);b,_=shoe(target,angle,heel)
            pitch=bend+(heel-bend)*fade(f,.04,.81)
            rot=yaw+(angle-yaw)*smooth(f)
            pos=a+(b-a)*progress
            pos[2]=shoe(place,rot,pitch)[0][2]+(.137 if i<7 else .078)*(.7*np.interp(f,idx,v)+.3*np.sin(np.pi*f)**2)
            return pos,rz(rot)@rotation([pitch,0,0])
        place,yaw=target,angle
        if t<end+4:return shoe(place,yaw,heel*(1-fade(t,end,end+4)))
    return shoe(place,yaw,0.)

def pelvis(t):
    x=travel()(t)[0]
    v=motion(t)
    strength=fade(t,5,27)*(1-fade(t,118,142))
    phase=(t-23)*np.pi/16
    lateral=-.19*fade(t,8,35)+.106*np.sin(phase)*strength-.025*np.exp(-((t-14)/6)**2)
    height=1.412+strength*(.075*(v[1]-17.41)-.027*np.cos(2*(phase-.32)))
    height-=.026*np.exp(-((t-137)/4)**2)+.021*np.exp(-((t-9)/4)**2)
    return np.array([x,lateral,height])

@lru_cache(None)
def travel():
    from director import track
    d=contacts()
    rows=[[0,0.],[9,-.068],[23,.095]]
    rows.extend([[t,float((d[i-1]+d[i])*.5)] for i,t in enumerate(LAND) if i])
    rows.extend([[141,float(d[-1]-.025)],[149,float(d[-1]-.04)]])
    return track(rows,1)

def frame(m,name,t,direction,origin):
    """Mirror the capture by swapping supporting sides, never reflecting the mesh."""
    from director import HANDS
    base,g=HANDS[name]
    sign=1 if direction=='right' else -1
    def world(pos):return origin+pos*[sign,1,1]
    v=motion(t);p=world(pelvis(t))
    weight=fade(t,6,27)*(1-fade(t,117,143))
    hip=sign*(turning(t)+.83*v[0]*weight)
    chest=sign*(turning(t+3)+np.clip(v[3]*.053,-.15,.15)*weight)
    lean=.105*np.exp(-((t-12)/8)**2)+weight*(.048+.025*v[2])-.036*np.exp(-((t-126)/9)**2)
    waist=rz(hip)
    torso=rz(chest)@rotation([lean,.023*weight*np.sin((t-23)*np.pi/16),0])
    # Preserve the approved suit, face, expression and proportions.
    ref=POSES[750]
    m[base+1]=np.column_stack((torso,p))
    head=base
    face=[base+i for i in (0,2,18,34,35,36)]
    lag=world(pelvis(t-2.5))-p
    center=p+torso@[0,0,1.79]+lag*[.25,.55,.82]
    yaw=sign*(turning(t+6)+.015*motion(t-2.5)[0]-.275*fade(t,22,40))
    r=rz(yaw)@rotation([.022+.015*np.sin((t-2.5)*np.pi/16)*weight,0,0])@ref[head,:,:3].T
    move(m,face,ref[head,:,3],r,center-ref[head,:,3])
    for i in (2,18):
        eye=m[base+i]
        eye[:,3]=center+rz(sign*.26*(fade(t,0,4)-fade(t,9,21)))@(eye[:,3]-center)
        eye[:,2]*=1-.94*np.exp(-((t-95)/1.45)**2)
    for side in range(2):
        s=(1-2*side)*sign
        off=16 if s>0 else 0
        upper=base+3+off;thigh=upper+2
        ankle,shoe_rot=foot(t,side)
        mirror=np.diag([sign,1,1])
        m[base+17+off]=np.column_stack((mirror@shoe_rot@mirror,world(ankle)))
        m[thigh,:,3]=p+waist@[s*.188,0,0]
        knee=rz(.6*hip+.4*sign*np.arctan2(shoe_rot[1,0],shoe_rot[0,0]))@[s*.09,-1,.03]
        limb(m,thigh,world(ankle),knee)
        shoulder=p+torso@[s*.427,0,.947]
        m[upper,:,3]=shoulder
        # Capture wrist and elbow excursions, normalized for the short jacket.
        k=4+5*side
        swing_angle=weight*np.clip(.203*(v[k]-.76)+.046*(v[k+1]+.62),-.51,.51)
        swing_angle*=.48+.52*fade(t,31,43)
        flex=.27+weight*(.14+.15*max(0,swing_angle))
        arm=torso@rotation([-(swing_angle-flex*.5),-s*.103,0])
        fore=torso@rotation([-(swing_angle+flex*.5),-s*.047,0])
        elbow=shoulder+arm@[0,0,-.53]
        palm=elbow+fore@[0,0,-.53]
        for j,a,b in [(upper,shoulder,elbow),(upper+1,elbow,palm)]:
            axis=unit(b-a);normal=unit(np.cross(axis,torso[:,1]))
            m[j]=np.column_stack((normal,np.cross(normal,axis),b-a,a))
        glove=g+(17 if off else 0)
        down=unit(ref[glove+6,:,3]-ref[glove,:,3])
        thumb=unit(ref[glove+16,:,3]-ref[glove+12,:,3])
        def basis(d,u):
            n=unit(np.cross(d,u))
            return np.column_stack((d,np.cross(n,d),n))
        grip=fore@basis(-Z,[0,-1,0])@basis(down,thumb).T
        move(m,list(range(glove,glove+17)),ref[glove,:,3],grip,palm-ref[glove,:,3])
    return m[[base+17,base+33],:,3].tolist()
