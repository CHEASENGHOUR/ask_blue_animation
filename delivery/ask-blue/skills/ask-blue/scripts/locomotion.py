"""Traveling CMU cycles and finite transitions. Local forward is -Y."""
from functools import lru_cache
from math import pi, sin, cos, exp
import numpy as np
from director import HANDS,POSES,rotation,unit,move,limb
from walk import capture,DIR,rz,shoe,fade,smooth,turning

# BVH, contact window (excluding alignment pose), frames per stride, step length,
# foot clearance, body lift, torso inclination, head inclination, arm arc.
GAITS={
 'walk':('16_15',127,263,32,.655,.141,.047,.046,.025,.40),
 'walk_backward':('76_09',1156,1364,40,-.37,.095,.031,.064,.092,.21),
 'walk_happy':('82_12',96,222,28,.738,.195,.084,.018,-.14,.57),
 'walk_sad':('82_10',338,479,44,.485,.084,.029,.135,.34,.17),
 'walk_tired':('07_04',52,232,50,.416,.069,.038,.211,.23,.095),
 'run':('16_35',4,101,22,1.14,.39,.104,.21,.064,.88)}
ANGLE={'walk_left':-pi/2,'walk_right':pi/2,'walk_forward':0,'walk_away':pi,'walk_backward':0}
MOVES={**{n:96 for n in list(ANGLE)[:4]},'walk_backward':120,'side_step':74,
       'turn_left':60,'turn_right':60,'turn_around':88,'start_walk':60,'stop_walk':74,
       'walk_happy':84,'walk_sad':88,'walk_tired':100,'run':44}
FINITE={'side_step','turn_left','turn_right','turn_around','start_walk','stop_walk'}

def gait(name):return GAITS.get(name,GAITS['walk'])

@lru_cache(None)
def data(clip):
    return capture(DIR/(clip+'.bvh'))

@lru_cache(None)
def profile(kind):
    # Normalize a captured stride in the pelvis frame. A low-order periodic
    # fit suppresses marker noise and makes first derivatives agree at wraps.
    clip,a,b,*_=GAITS[kind]
    j=data(clip)
    side=j['LeftUpLeg']-j['RightUpLeg']
    forward=np.cross(side,[0,1,0])
    forward/=np.linalg.norm(forward,axis=1)[:,None]
    def depth(bone):return np.sum((j[bone]-j['Hips'])*forward,axis=1)
    hand=depth('LeftHand')+.36*depth('LeftForeArm')
    if kind=='walk_backward':hand=-depth('LeftFoot')
    values=np.stack([hand,j['Hips'][:,1],j['LeftFoot'][:,1],depth('LeftFoot'),
                     depth('LeftArm')-depth('RightArm'),depth('Neck')],axis=1)[a:b]
    values-=values.mean(axis=0)
    values/=np.maximum(.05,np.abs(values).max(axis=0))
    return np.fft.rfft(values,axis=0)[:6]*2/len(values)

def channels(kind,q):
    c=profile(kind)
    return (np.exp(2j*pi*q*np.arange(len(c)))@c).real

def root(t,kind):
    _,_,_,period,step,lift,bounce,lean,dip,arc=gait(kind)
    q=t/period
    h=channels(kind,q)
    bob=.58*h[1]-.55*cos(4*pi*(q-.063))
    if kind=='run':bob=.65*h[1]-.45*cos(4*pi*(q-.124))
    width={'run':.047,'walk_tired':.115,'walk_backward':.082}.get(kind,.096)
    dz={'run':-.079,'walk_tired':-.077,'walk_sad':-.041}.get(kind,0)
    return np.array([width*sin(2*pi*q),-2*step*q,1.408+dz+bounce*bob])

def step_pose(kind,t,s):
    _,_,_,period,length,lift,*_=gait(kind)
    phase=t/period-(0 if s>0 else .5)
    number=np.floor(phase)
    q=phase-number
    backwards=length<0
    running=kind=='run'
    planted=.356 if running else .59
    # Plant a foot once in world space. Only the sole rolls during support.
    lead=.32 if running else length*.56
    z=0
    start=np.array([s*(.115 if running else .169),-length*(2*number+(s<0))-lead,z])
    theta=.04*s
    land=.215 if backwards else (-.055 if running else -.166)
    push=-.15 if backwards else (.7 if running else .365)
    if q<=planted:
        pitch=land*(1-fade(q,0,.101))+push*fade(q,planted-.118,planted)
        return shoe(start,theta,pitch)
    u=(q-planted)/(1-planted)
    end=start+[0,-2*length,0]
    a=shoe(start,theta,push)[0];b=shoe(end,theta,land)[0]
    h=channels(kind,q)
    pitch=push+(land-push)*fade(u,.06,.87)
    weight=smooth(u)
    # Preserve the captured ankle lift and heel recovery. Close to contact
    # constrain both the height and its slope to the rolling sole.
    velocity=sin(pi*u)**2
    weight+=.058*velocity*h[3]*(-1 if length>0 else 1)
    p=a+(b-a)*weight
    p[0]+=.026*s*velocity
    if running:p[1]+=.41*sin(pi*u)**2*(1-fade(u,.2,.79))
    p[2]=shoe(start,theta,pitch)[0][2]+lift*velocity*(.86+.32*h[2])
    return p,rz(theta)@rotation([pitch,0,0])

def cycle(t,name):
    kind=name if name in GAITS else 'walk'
    period=gait(kind)[3]
    angle=ANGLE.get(name,pi/2)
    yaw=rz(angle)
    def position(k):return yaw@root(k,kind)
    q=t/period
    v=channels(kind,q)
    _,_,_,_,length,_,_,lean,dip,arm=gait(kind)
    side=sin(2*pi*q)
    roll=.083 if kind=='walk_tired' else (.046 if kind=='walk_happy' else .023)
    hip=angle-.061*cos(2*pi*q)
    chest=angle+.111*v[4]
    lean+=.018*v[5]
    if kind=='walk_tired':lean+=.038*sin(2*pi*q+.7)
    head=angle+(.013*sin(2*pi*q) if angle==0 else 0)
    if abs(angle)==pi/2:head-=np.sign(angle)*.245
    if kind in ('walk_happy','walk_sad','walk_tired'):head-=.34
    if kind=='walk_happy':head+=.13*sin(2*pi*q)
    if kind=='walk_sad':dip+=.039*sin(2*pi*q)
    if kind=='walk_tired':dip+=.068*sin(2*pi*q-.38)
    legs=[];arms=[]
    for s in (1,-1):
        shoe_pos,r=step_pose(kind,t,s)
        legs.append((yaw@shoe_pos,yaw@r))
        ph=q-(.5 if s<0 else 0)
        swing=channels(kind,ph)[0]
        swing=.69*swing-.31*cos(2*pi*(ph-.055))*np.sign(length)
        if kind=='run':swing=.62*swing-.38*cos(2*pi*(ph+.04))
        flex={'run':1.48,'walk_sad':.22,'walk_tired':.245,'walk_happy':.59}.get(kind,.385)
        arms.append((arm*swing+.72*lean,flex+.096*swing))
    return [position(t),hip,chest,lean,roll*side,head,dip,legs,arms,0.]

def interp_step(t,a,b,old,new,turn=False,side=False):
    p,r=old;dest,end=new
    if t<=a:return shoe(p,r,0.)
    if t>=b:return shoe(dest,end,0.)
    x=(t-a)/(b-a)
    progress=smooth(x)
    elevation=sin(pi*x)**2
    if side:
        j=data('141_33')['RightFoot'][73:116,1]
        lift=np.interp(x,np.linspace(0,1,len(j)),(j-j.min())/np.ptp(j))
        elevation=.54*elevation+.46*lift*4*x*(1-x)
    pitch=(.08 if turn or side else .23)*sin(2*pi*x)*elevation
    pos=p+(dest-p)*progress
    angle=r+(end-r)*progress
    q,rot=shoe(pos,angle,pitch)
    q[2]+=(.107 if turn or side else .144)*elevation
    return q,rot

def pivot(t,name):
    lateral=name=='side_step'
    direction=-1 if name=='turn_left' else 1
    count=2 if name=='turn_around' or lateral else 1
    spacing=28 if lateral else 32
    yaw=0;anticipate=0;gaze=0;chest=0
    feet={s:(np.array([s*.202,0.,0.]),0.) for s in (1,-1)}
    soles={s:shoe(*feet[s],0.) for s in feet}
    p=np.zeros(3);sway=0;rise=0;swing=0
    for i in range(count):
        k=t-i*spacing
        def timing(x):
            return .67*turning(x)+.33*fade(x,9,30)*pi/2
        if not lateral:
            yaw+=direction*timing(k)
            chest+=direction*timing(k+3)
            gaze+=direction*timing(k+6)
            anticipate+=direction*.27*(fade(k,0,5)-fade(k,9,19))
        else:
            gaze=.31*(fade(t,2,12)-fade(t,53,67))
            anticipate=.15*(fade(t,0,4)-fade(t,9,17))
        theta=0 if lateral else (i+1)*pi/2*direction
        delta=np.array([.58,0.,0.]) if lateral else rz(theta)@[0,-.39,0]
        if not lateral:delta+=rz(theta-direction*pi/2)@[0,-.18,0]
        mid=(feet[1][0]+feet[-1][0])/2
        shift=fade(k,9,37 if not lateral else 34)
        p+=delta*shift
        sway+=-.116*fade(k,3,12)+.219*fade(k,13,26)-.103*fade(k,26,36)
        rise+=.035*(sin(pi*fade(k,10,23))**2+sin(pi*fade(k,23,35))**2)-.033*exp(-((k-23)/3)**2)
        swing+=.155*sin(2*pi*fade(k,5,37))
        for n,s in enumerate([direction,-direction]):
            a=10+12*n
            goal=mid+delta+rz(theta)@[s*.202,0,0]
            if k>a:
                soles[s]=interp_step(k,a,a+12,feet[s],(goal,theta),not lateral,lateral)
            feet[s]=(goal,theta)
    p+=rz(yaw)@[sway*direction,0.,1.407+rise-.027*exp(-((t-8)/4)**2)]
    return [p,yaw,chest,.031*fade(t,0,10)*(1-fade(t,spacing*count,spacing*count+10)),sway*.23,
            gaze,.035,[soles[1],soles[-1]],[(swing,.32),(-swing,.32)],anticipate]

def transition(t,name):
    # Bring both feet out of rest or close them under the hips at the stop.
    from walk import motion
    start=name=='start_walk'
    if start:
        velocity=fade(t,6,34)
        time=t-28
        pose=cycle(time,'walk_right')
        u=np.clip((t-6)/28,0,1)
        if t<34:pose[0][0]=(.655/16)*28*(u**3-.5*u**4)
        else:pose[0][0]+=.3275
        pose[0][1:]=np.array([0,1.409])*(1-velocity)+pose[0][1:]*velocity
        pose[0][1]-=.10*exp(-((t-15)/6)**2)
        pose[3]=pose[3]*velocity+.134*exp(-((t-14)/8)**2)
        for j,s in enumerate((1,-1)):
            end=28+16*j
            if t<end:
                target=np.array([.655*(.56+j)+.3275,s*.169,0])
                pose[7][j]=interp_step(t,13+16*j,end,(np.array([0,s*.169,0]),pi/2+.04*s),(target,pi/2+.04*s))
            else:pose[7][j][0][0]+=.3275
    else:
        pose=cycle(t,'walk_right')
        velocity=1-fade(t,21,55)
        v=motion(t+87)
        if t>24:
            u=min(1,(t-24)/32)
            pose[0][0]=.9825+1.31*(u-u**3+.5*u**4)
        pose[0][1]*=velocity
        pose[0][2]+=fade(t,0,16)*(1.409+(v[1]-17.4)*.114*velocity-.029*exp(-((t-50)/4)**2)-pose[0][2])
        pose[3]=pose[3]*velocity-.052*exp(-((t-40)/8)**2)
        for j,s in enumerate((1,-1)):
            a=15+16*j
            if t>a:
                pos=np.array([.655*(.56+j),s*.169,0.])
                end=np.array([1.571+.107*j,s*.169,0.])
                pose[7][j]=interp_step(t,a,a+17,(pos,pi/2+.04*s),(end,pi/2+.04*s))
    for i in (1,2):pose[i]=pi/2+(pose[i]-pi/2)*velocity
    pose[4]*=velocity
    pose[8]=[(angle*velocity,.29+(bend-.29)*velocity) for angle,bend in pose[8]]
    return pose

def sample_pose(t,name):
    if name in FINITE and name not in ("start_walk","stop_walk"):t=np.clip(t,0,MOVES[name]-1)
    if name=="start_walk":t=max(0,t)
    if name=="stop_walk":t=min(73,t)
    if name in ('start_walk','stop_walk'):return transition(t,name)
    if name in FINITE:return pivot(t,name)
    return cycle(t,name)

def apply(m,actor,t,name,origin):
    base,g=HANDS[actor]
    p,hip,chest,lean,roll,yaw,nod,legs,arms,eyes=sample_pose(t,name)
    lag=sample_pose(t-2.5,name)[0]-p
    p=p+origin
    body=rz(chest)@rotation([lean,roll,0])
    ref=POSES[750]
    m[base+1]=np.column_stack((body,p))
    center=p+body@[0,0,1.79]+lag*[.18,.18,.75]
    head=rz(yaw)@rotation([nod,.45*roll,0])
    ids=[base+j for j in (0,2,18,34,35,36)]
    move(m,ids,ref[base,:,3],head@ref[base,:,:3].T,center-ref[base,:,3])
    for i in [2,18]:
        eye=m[base+i]
        eye[:,3]=center+rz(eyes)@(eye[:,3]-center)
        eye[:,2]*={'walk_tired':.54,'walk_sad':.76}.get(name,1)
    if name=='walk_sad':
        m[base+36,:,2]=-.36*head[:,2]
    if name=='walk_happy':
        m[base+36,:,2]=.44*head[:,2]
    if name=='walk_away':m[ids[1:],0,3]=50
    for index,s in enumerate((1,-1)):
        offset=16 if s>0 else 0
        upper=base+3+offset;thigh=upper+2
        pos,r=legs[index]
        target=pos+origin
        m[base+17+offset]=np.column_stack((r,target))
        m[thigh,:,3]=p+rz(hip)@[s*.188,0,0]
        pole=rz(hip)@[s*.08,-1,0]
        limb(m,thigh,target,pole)
        shoulder=p+body@[s*.427,0,.947]
        a,bend=arms[index]
        out=.172 if name in ('walk_happy','run') else .103
        arm=body@rotation([-(a-bend*.5),-s*out,0])
        wrist=body@rotation([-(a+bend*.5),-s*.048,0])
        elbow=shoulder+arm@[0,0,-.53]
        hand=elbow+wrist@[0,0,-.53]
        for j,u,v in [(upper,shoulder,elbow),(upper+1,elbow,hand)]:
            axis=unit(v-u);normal=unit(np.cross(axis,body[:,1]))
            m[j]=np.column_stack((normal,np.cross(normal,axis),v-u,u))
        glove=g+(17 if s>0 else 0)
        down=unit(ref[glove+6,:,3]-ref[glove,:,3])
        thumb=unit(ref[glove+16,:,3]-ref[glove+12,:,3])
        normal=unit(np.cross(down,thumb))
        basis=np.column_stack((down,np.cross(normal,down),normal))
        grip=wrist@np.array([[0,0,-1],[0,-1,0],[-1,0,0]])@basis.T
        move(m,list(range(glove,glove+17)),ref[glove,:,3],grip,hand-ref[glove,:,3])
    return m[[base+17,base+33],:,3].tolist()
