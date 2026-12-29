"""Style C acting studies. World-space contact targets and captured timing at 30 Hz."""
from math import pi,sin,cos,exp,sqrt
from functools import lru_cache
from pathlib import Path
import numpy as np
from director import rotation,move,unit,POSES,HANDS
from walk import fade,rz,shoe,capture,DIR

# End of preparation, principal movement, recovery, hold (exclusive).
BEATS={
 'sit_down':(33,76,97,111),'sit_idle':(16,75,91,106),'stand_up':(26,68,85,99),
 'bow':(20,62,101,114),'lie_down':(63,138,164,180),
 'sleep_back':(14,134,145,156),'sleep_side':(34,154,165,177),
 'wake_up':(36,120,144,159),'kneel':(20,67,82,98),'get_up':(18,67,84,98),
 'pick_up':(20,75,96,112),'wave':(15,61,76,87),'point':(14,39,59,75),
 'nod':(11,43,54,66),'shake_head':(11,47,58,69),'shrug':(11,39,55,66),
 'clap':(14,54,69,81),'laugh':(14,63,79,92),'cry':(19,76,94,110)}
from fast_reaction import MOVES as FAST, ENDS as FAST_ENDS, snap, DOUBLE, HIGH, FACES, ends, cycle_time
BEATS.update({name:(FAST_ENDS[2],FAST_ENDS[3],FAST_ENDS[4],FAST_ENDS[5]) for name in FAST})
BEATS['double_take']=DOUBLE[3:]
BEATS['high_five']=HIGH[4:]
X,Y,Z=np.eye(3)
V=lambda *a:np.array(a,float)
rx=lambda a:rotation([a,0,0])
ry=lambda a:rotation([0,a,0])
def mix(a,b,t):return np.asarray(a)*(1-t)+np.asarray(b)*t
def pulse(t,c,w):return exp(-((t-c)/w)**2)
def line(t,*keys):
    for (a,v),(b,w) in zip(keys,keys[1:]):
        if t<=b:return mix(v,w,fade(t,a,b))
    return np.asarray(keys[-1][1])

@lru_cache(None)
def capture_curve(code,joint):
    data=capture(DIR/(code+'.bvh'))
    x=data[joint][:,1]
    return np.convolve(np.pad(x,8,mode='edge'),np.hanning(17)/8,'valid')
def timing(code,joint,start,end,u):
    x=capture_curve(code,joint)
    y=x[start:end+1]
    a=(y-y[0])/(y[-1]-y[0])
    return np.interp(u,np.linspace(0,1,len(y)),np.maximum.accumulate(np.clip(a,0,1)))

@lru_cache(None)
def vertices():
    f=DIR.parent/'scene/cast.bin'
    v=np.fromfile(f,'<f4',int(np.fromfile(f,'<i4',1)[0])*8,offset=16).reshape(-1,8)
    return {i:v[v[:,6]==i,:3] for i in range(152)}
def cloud(m,ids):
    return np.vstack([vertices()[i]@m[i,:,:3].T+m[i,:,3] for i in ids])
def basis(d,u):
    d=unit(d);n=unit(np.cross(d,u))
    return np.column_stack((d,np.cross(n,d),n))
def link(m,j,a,b,axis):
    d=unit(b-a)
    if abs(d@axis)>.98:axis=Y
    right=unit(axis-d*(axis@d))
    m[j]=np.column_stack((right,np.cross(right,d),b-a,a))
def bend(a,b,pole,length):
    v=b-a;d=unit(v)
    return (a+b)/2+unit(pole-d*(d@pole))*sqrt(max(.0004,length**2-v@v/4))

class Props:
    def __init__(self):self.items=[]
    def shape(self,k,a,b,c,r=0,third=(0,0,0)):
        self.items.append([k,*a,*b,*bytes.fromhex(c),r,1,*third])
    def orb(self,a,r,c):self.shape(0,a,r,c)
    def box(self,a,d,c):self.shape(1,a,d,c)
    def rod(self,a,b,r,c):self.shape(2,a,b,c,r)
    def panel(self,a,b,c,d,color):
        self.shape(5,a,b,color,third=c);self.shape(5,a,c,color,third=d)
    def cushion(self,a,w,d,h,r,c):
        x=r@X*w/2;y=r@Y*d/2;z=Z*h/2
        for u,v,k in ((x,y,z),(x,z,y),(y,z,x)):
            for sign in (-1,1):
                p=a+sign*k
                self.panel(p-u-v,p-u+v,p+u+v,p+u-v,c)
    def cue(self):return np.array([0.]*20+[len(self.items)]+sum(self.items,[]),'f')

class Body:
    def __init__(self,m,name,t):
        self.m=m;self.t=t;self.name=name;self.base,self.glove=HANDS[name]
        self.p=V(0,0,1.41);self.yaw=0;self.lean=0;self.tilt=0
        self.neck=V(.025,0,0);self.eye=1;self.jaw=0;self.smile=.22;self.brow=0
        self.hands={};self.feet={};self.knees={};self.raise_by=0;self.body=None
        self.elbows={};self.hips={};self.look=0;self.breath=0;self.offset=V(0,0,0)
    def hand(self,s,pos,d=-Z,u=-Y,pole=None,style='',rest=None):
        self.hands[s]=(np.array(pos),d,u,pole,style,rest)
    def foot(self,s,pos,orient=None):self.feet[s]=(np.array(pos),np.eye(3) if orient is None else orient)
    def rig(self):
        m=self.m;b=self.base;ref=POSES[750]
        r=rz(self.yaw)
        B=r@rx(self.lean)@ry(self.tilt) if self.body is None else self.body
        m[b+1]=np.column_stack((B@np.diag([1,1+self.breath,1]),self.p))
        self.head=self.p+B@V(0,0,1.884)+self.offset
        h=B@rotation(self.neck)
        face=[b+i for i in (0,2,18,34,35,36)]
        if self.jaw>0:
            src=POSES[792 if b else 1423]
            rot=ref[b,:,:3]@np.linalg.inv(src[b,:,:3])
            for j in face[-3:]:
                opened=rot@src[j]
                opened[:,3]+=ref[b,:,3]-rot@src[b,:,3]
                m[j]+=self.jaw*(opened-m[j])
        move(m,face,ref[b,:,3],h@ref[b,:,:3].T,self.head-ref[b,:,3])
        m[b+36,:,2]=self.smile*h[:,2]
        for j in [2,18]:
            eye=m[b+j]
            eye[:,3]=self.head+h@rz(self.look)@h.T@(eye[:,3]-self.head)
            eye[:,2]*=max(.065,self.eye)
            eye[:,0]*=1+.35*(1-self.eye)
        for s in [-1,1]:
            off=16 if s==1 else 0
            arm=b+3+off;g=self.glove+(17 if s==1 else 0)
            ankle,rot=self.feet.get(s,(r@V(s*.212,0,.129),r))
            hip=self.hips.get(s,self.p+r@V(s*.18,0,0))
            knee=self.knees.get(s,bend(hip,ankle,r@V(s*.06,-1,0),.668))
            link(m,arm+2,hip,knee,r@X)
            link(m,arm+3,knee,ankle,r@X)
            m[b+17+off]=np.column_stack((rot,ankle))
            shoulder=self.p+B@V(s*.427,0,.946+self.raise_by)
            if s<0:shoulder+=Z*getattr(self,"over",0.)
            hand,d,thumb,pole,kind,rest=self.hands.get(s,(shoulder+r@V(s*.10,-.08,-1.03),-Z,-r@Y,None,'',None))
            down=ref[g+6,:,3]-ref[g,:,3];u=ref[g+16,:,3]-ref[g+12,:,3]
            grip=basis(d,thumb)@basis(down,u).T
            ids=list(range(g,g+17))
            move(m,ids,ref[g,:,3],grip,hand-ref[g,:,3])
            if kind in ('point','close'):
                axis=unit(np.cross(unit(d),unit(thumb)))
                for finger in range(0 if kind=='close' else 1,4):
                    j=g+2+3*finger
                    for l in range(j,j+3):
                        a=.91
                        K=np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]])
                        rot=np.eye(3)+sin(a)*K+(1-cos(a))*K@K
                        move(m,list(range(l,j+3)),m[l,:,3].copy(),rot)
            if rest is not None:
                normal,dist,weight=rest
                delta=(dist-(cloud(m,ids)@normal).min())*weight*normal
                m[ids,:,3]+=delta
                hand=hand+delta
            if getattr(self,'guard',False):
                pts=cloud(m,ids)
                nearest=np.min(np.linalg.norm(pts-self.head,axis=1))
                delta=unit(hand-self.head)*max(0,.713-nearest)
                m[ids,:,3]+=delta;hand=hand+delta
            if pole is None:pole=r@V(s*.54,.75,-.76)
            elbow=self.elbows.get(s,bend(shoulder,hand,pole,.544))
            # Protect the spherical head along the complete sleeve, not only the wrist.
            for _ in range(3):
                for end,radius in [(shoulder,.868),(hand,.851)]:
                    delta=elbow-end
                    f=np.clip((self.head-end)@delta/(delta@delta+1e-8),0,1)
                    closest=end+f*delta-self.head
                    if f>.05 and np.linalg.norm(closest)<radius:
                        elbow+=unit(closest)*(radius-np.linalg.norm(closest))/f
            link(m,arm,shoulder,elbow,r@X);link(m,arm+1,elbow,hand,r@X)
        return m[[b+17,b+33],:,3].tolist()

def furniture(o,r,bed):
    if bed:
        o.box(V(0,0,.575),[5.72,2.14,.23],'955333')
        o.box(V(0,0,.755),[5.78,2.2,.13],'569fa8')
        o.box(V(0,0,.827),[5.8,2.21,.026],'acd7d2')
        for x in [-2.58,2.58]:
            for y in [-.89,.89]:o.rod(V(x,y,0),V(x,y,.48),.098,'65382a')
        for x in [2.32,2.48]:o.box(V(x,0,.849),[.07,2.2,.018],'24828b')
        return
    def p(x,y,z):return r@V(x,y,z)
    for s in [-1,1]:
        for v in [-1,1]:
            o.rod(p(s*.55,.12+v*.36,0),p(s*.51,.12+v*.31,.69),.059,'824732')
        o.rod(p(s*.52,.51,.68),p(s*.52,.59,1.89),.055,'824732')
    o.cushion(p(0,.155,.666),1.24,.80,.112,r,'a66139')
    o.cushion(p(0,.155,.755),1.20,.80,.09,r,'218387')
    o.cushion(p(0,.55,1.53),1.08,.115,.63,r,'246b72')
    o.cushion(p(0,.55,1.865),1.23,.143,.068,r,'cb8c50')

def seated(a,o,t,action,bed=False):
    r=rz(.92 if not bed else 0)
    a.yaw=.92 if not bed else 0
    furniture(o,r,bed)
    stand=action=='stand_up'
    idle=action=='sit_idle'
    level=.84 if bed else .8
    push=fade(t,13,44) if stand else 0
    lower=timing('143_18','Hips',40,188,fade(t,29,79)) if not (stand or idle) else 1.
    if stand:lower=1-timing('143_18','Hips',296,385,fade(t,22,71))
    if not (stand or idle):lower=.58*lower+.42*fade(t,35,76)
    if bed:lower=fade(t,12,51)
    footshift=fade(t,8,26) if stand else 0
    back=1 if idle or stand else fade(t,11,35)
    fwd=1-lower
    seat_y=-.81 if bed else .16
    y=seat_y-.72*fwd-.34*(1-back)+.092*push*fwd
    bottom=level+.187
    a.p=r@V(.027*sin(t*.074)*lower,y,bottom+(1.41-bottom)*fwd)
    if stand:
        a.lean=.045+.66*fade(t,2,29)-.71*fade(t,35,73)+.035*pulse(t,78,4)
    elif idle:
        a.lean=.033+.026*sin(t*.062)
        a.tilt=.042*sin(t*.067)
        a.breath=.044*sin(t*.054)
    else:
        a.lean=.055+.57*fade(t,19,47)-.59*fade(t,48,90)
        if bed:a.lean=.055+.43*fade(t,4,27)-.46*fade(t,27,59)
    a.neck=V(-.41*a.lean,0,0)
    if action=='sit_down':
        glance=fade(t,0,12)-fade(t,15,35)
        a.neck+=V(.28*glance,0,-1.82*glance)
        a.look=-.31*(fade(t,0,4)-fade(t,15,27))
    if idle:a.neck=V(.04+.025*sin(.07*t),0,.16*sin(.042*t))
    for s in [-1,1]:
        start=10 if s<0 else 22
        u=fade(t,start,start+12) if action=='sit_down' else 1
        away=1-u
        fy=seat_y-.73-.35*away+.092*footshift
        foot=r@V(.216*s,fy,.129+.093*sin(pi*u)**2+.055*sin(pi*footshift)**2)
        a.foot(s,foot,r)
        hip=a.p+r@V(s*.18,0,0)
        knee=bend(hip,foot,r@V(0,-1,0),.668)
        a.knees[s]=mix(knee,hip+r@V(s*.03,-.681,0),fade(lower,.68,1))
        shoulder=a.p+r@rx(a.lean)@V(.42*s,0,.95)
        hanging=shoulder+r@V(s*.132,-.09,-1.01)
        lap=hip+r@V(s*.045,-.437,.271)
        reach=fade(lower,.08,.96)
        hand=mix(hanging,lap,reach)
        hand+=r@V(0,-.28*sin(pi*lower),.2*sin(pi*lower))
        a.hand(s,hand,mix(-Z,-r@Y,reach),r@X*(-s),r@V(s,.36,-.28))

def pillow(o,load,arm=0):
    # Depressed centre, low rolled seam and a lifted lip for the lower hand.
    @lru_cache(None)
    def pt(i,k,bottom=False):
        a=i*pi/16
        r=[0,.18,.35,.5,.65,.758][k]/(abs(cos(a))**5+abs(sin(a))**5)**.2
        x,y=r*cos(a),r*sin(a)
        lift=fade(-y,.29,.47)*fade(x,-.55,-.21)
        z=.841+.175*lift if bottom else .84+mix(.2,.078,load)+[0,.012,.066,.135,.149,.107][k]+.057*lift
        # Yield the near corner as the sleeve and hand slide underneath it.
        pocket=arm*fade(-y,.16,.33)*fade(x,-.04,.18)
        if bottom:z=mix(z,1.108,pocket)
        else:z+=.087*pocket*fade(r,.56,.65)
        return V(-1.881+x*(1-.116*arm*fade(k,3,5)),.07+y,z)
    for i in range(32):
        for j in range(5):
            o.panel(pt(i,j),pt(i+1,j),pt(i+1,j+1),pt(i,j+1),'fff0da' if j<4 else 'ead6bb')
        p=pt(i,5);q=pt(i+1,5)
        o.panel(p,q,pt(i+1,5,True),pt(i,5,True),'ccab8f')


BED=('lie_down','sleep_back','sleep_side','wake_up')
def bed_pose(a,o,t,action):
    up=action=='wake_up'
    sleep=action.startswith('sleep')
    if action=='lie_down':
        seated(a,o,min(t,62),action,True)
        if t<62:
            a.neck[2]=-.64*(fade(t,1,13)-fade(t,21,39))
            pillow(o,0)
            return
        q=min(1,(t-62)/101)
    else:
        furniture(o,np.eye(3),True)
        q=1-fade(t,53,139) if up else 1
    source=timing('113_08','Neck',33,427,q)
    lower=.69*fade(q,.15,.79)+.31*source
    lower=mix(lower,1,fade(q,.74,.91))
    # Chest, gaze and pelvis follow separate clocks around the spinal axis.
    def back(delay):
        if action=='sleep_side':return 1-fade(t,1+delay,22+delay)
        if up:return fade(t,3+delay,24+delay)*fade(q,.65,.97)
        return fade(q,.63+delay*.006,.91+delay*.006)
    head,torso,pelvis,legs=[back(i) for i in (0,4,8,12)]
    breath=.5-.5*cos(2*pi*max(0,min(t-14,120))/120) if sleep else 0
    a.breath=.064*breath
    bed=.84
    flat=fade(lower,.65,1)
    twist=pi/2*torso
    B=ry(-pi/2*lower)@rz(twist)
    a.body=B
    rear=vertices()[1].copy()
    rear[:,1]=np.minimum(.265,rear[:,1]*1.12)*(1+a.breath)
    height=max(.427*cos(twist)+.155,-(rear@(ry(-pi/2)@rz(twist))[2]).min())
    a.p=V(.026*sin(62*.074)*(1-lower),-.81+.88*fade(q,.12,.80),bed+mix(.187,height,lower)+.065*sin(pi*lower))
    a.neck=V(-.01*(1-lower),0,pi/2*(head-torso))
    a.offset=V(.003,0,.785-height)*flat
    a.eye=1-fade(q,.78,.99)
    if sleep:a.eye=0
    a.eye=max(.147,a.eye)
    if up:a.eye=max(.147,fade(t,7,35)*(1-.9*pulse(t,40,2.5)))
    a.smile=.065
    pillow(o,fade(lower,.76,.995),fade(q,.36,.48)*(1-fade(torso,.38,.80)))
    # A short fitted neck bridges the collar to the base of the skull.
    o.rod(a.p+B@Z*1.042,a.p+B@Z*1.337+a.offset*.72,.15,'263951')
    leg=fade(q,.19,.82)
    stretch=fade(t,21,43)-fade(t,47,65) if up else 0
    if up:a.jaw=.55*pulse(t,41,8)
    for s in [-1,1]:
        lift=fade(q,.18+.052*s,.83+.04*s)
        k0=a.p+V(.206*s,-.68,0)
        floorfoot=V(.216*s,-1.54,.129)
        def stack(v,r):
            theta=v*pi*.5
            return V(0,s*r*sin(theta),r+(s+1)*r*cos(theta))
        hip=a.p+V(.18*s,0,0)
        a.hips[s]=mix(hip,V(.028,.07,bed)+stack(pelvis,.188),leg)
        finalk=V(.509+.171*legs,.07-.449*(1-legs),bed)+stack(legs,.188)
        turn=ry(-pi/2*lift)@rz(pi/2*legs*lift)
        finalf=V(1.113+.215*legs,.07-.084*(1-legs),bed)+stack(legs,.174)
        finalf[2]+=-(vertices()[33]@turn[2]).min()-.174
        knee=mix(k0,finalk,leg)+V(.19,-.22,.34)*sin(pi*leg)
        foot=mix(floorfoot,finalf,fade(lift,.14,1))
        foot[2]=mix(.129,finalf[2],fade(lift,0,.48))+.25*sin(pi*lift)**2
        foot[1]-=.31*sin(pi*lift)
        foot[0]+=.18*sin(pi*lift)
        a.knees[s]=knee
        a.foot(s,foot,turn)
        shoulder=a.p+B@V(.427*s,0,.946)
        lap=V(s*.225,-1.247,1.298)
        if s<0:
            brace=V(-.86,-.72,bed+.09)
            side=(1-torso)*fade(q,.46,.73)
            hand=line(q,(0,lap-Y*.032),(.08,V(-.47,-1.07,1.42)),(.2,brace),(.52,brace),
                      (.74,V(-.25,-.59,.94)),(1,V(-.075,-.56,.94)))
            hand=mix(hand,V(-1.365,-.561,.931),side)
            support=fade(q,.12,.2)
            elbow=mix(V(-.67,-.64,1.43),V(-.51,-.611,1.017),flat)
            elbow=mix(elbow,V(-.99,-.411,1.02),side)
            d=mix(-Y,X,fade(q,.53,.88))-Y*.7*sin(pi*fade(q,.53,.88))
            d=mix(d,-X,side)-Y*sin(pi*side)-Z*(.24+.22*torso)*fade(q,.16,.25)
            thumb=mix(X,Y,fade(q,.31,.65)) + Z*.37*sin(pi*side)
        else:
            on=fade(q,.18,.76)
            hand=mix(lap,V(-.47,-.78,.95),on)+Z*.51*sin(pi*on)
            elbow=V(-.80,-.555,1.462)
            hand=mix(hand,V(-.231,.14,bed+height+.39*(1+a.breath)),torso)
            hand[2]+=.38*sin(pi*torso)
            elbow=mix(elbow,V(-.50,.684,1.49),torso)+Z*.41*sin(pi*torso)
            support=on**5*(1-fade(torso,0,.19))
            d=mix(-Y,X-.325*Z,on)
            thumb=mix(-X,Y,on)
            d=mix(d,-X-.494*Z,torso)-Y*sin(pi*torso)
            thumb=mix(thumb,-Y,torso)+X*sin(pi*torso)
        hand=mix(hand,shoulder+V(.19,s*.42,1.0),stretch)
        elbow=mix(elbow,shoulder+V(.32,s*.31,.48),stretch)
        d=mix(d,Z,stretch)
        thumb=mix(thumb,-s*Y,stretch)
        e0=bend(shoulder,hand,V(s,.36,-.28),.544)
        if s>0:
            arc=shoulder+V(.175,-.47,-.27)
            elbow=mix(arc,elbow,fade(q,.47,.71))
            elbow[2]+=.32*sin(pi*torso)
            elbow[1]+=.107*sin(pi*torso)
            hand[2]+=.18*sin(pi*torso)+.148*sin(pi*torso)**.5
        else:
            elbow+=V(-.145,-.18,.03)*sin(pi*fade(q,.22,.65))
        a.elbows[s]=mix(e0,elbow,fade(q,.065,.235))
        dist=bed
        if s>0:
            belly=fade(torso,.983,1)
            dist+=(height+.305*(1+a.breath)) if belly>0 else 0
            support+=belly
        a.hand(s,hand,d,thumb,rest=(Z,dist,support*(1-stretch)))

def lower_body(a,o,t,n):
    if n=='bow':
        r=rz(.89);a.yaw=.89
        for s in [-1,1]:
            u=fade(t,1 if s<0 else 9,10 if s<0 else 19)
            a.foot(s,r@V(s*(.215-.042*u),0,.129+.048*sin(pi*u)),r)
        down=timing('111_02','Neck',99,228,fade(t,20,47))
        up=timing('111_02','Neck',245,352,fade(t,62,100))
        f=.63*(fade(t,20,47)-fade(t,62,100))+.37*(down-up)
        a.p=r@V(0,.16*f,1.422-.021*f)
        a.lean=.83*f
        a.neck=V(.02*f,0,0)
        a.eye=1-.87*(fade(t,12,24)-fade(t,70,89))
        for s in [-1,1]:
            a.elbows[s]=a.p+r@V(s*.538,-.046-.37*f,.432-.154*f)
            a.hand(s,a.p+r@V(s*.495,-.09-.026*f,-.055-.162*f),-Z,-r@Y)
    elif n in ('kneel','get_up'):
        r=rz(.92);a.yaw=.92
        rev=n=='get_up'
        u=86-t if rev else t
        down=.62*fade(u,18,68)+.38*timing('23_03','Hips',50,242,fade(u,18,68))
        slide=fade(u,5,31)
        a.p=r@V(-.093*sin(pi*down),.085*down,1.41-.59*down-.023*pulse(u,70,3))
        a.lean=.27*sin(pi*down)+.06*down
        a.neck=V(-.55*a.lean,0,0)
        for s in [-1,1]:
            rear=s==1
            pos=r@V(.216*s,(.716 if rear else -.533)*slide,.129+.108*sin(pi*slide)**2)
            if not rear:
                front=fade(u,0,17)
                pos=r@V(-.216,-.533*front,.129+.11*sin(pi*front)**2)
            pitch=1.32*down if rear else 0
            if rear:
                shoe_points=vertices()[33]
                pos[2]=-float(np.min(shoe_points@rx(pitch)[2]))+.108*sin(pi*slide)**2
            a.foot(s,pos,r@rx(pitch))
            hip=a.p+r@V(s*.18,0,0)
            knee=bend(hip,pos,r@V(s*.06,-1,0),.68)
            goal=r@V(s*.202,.034,.16336) if rear else r@V(-.214,-.56,.813)
            a.knees[s]=mix(knee,goal,fade(down,.52,1))
            if not rear:
                a.hand(s,mix(a.p+r@V(-.52,-.13,-.11),r@V(-.2,-.503,1.095),fade(u,13,56)),-r@Y,r@X)
            else:a.hand(s,a.p+r@V(.54,.01,-.081+.16*down),-Z,-r@Y)
    else:
        a.yaw=.69;r=rz(a.yaw)
        f=.65*(fade(t,15,49)-fade(t,58,94))+.35*timing('26_09','Hips',77,270,fade(t,15,49))*(1-fade(t,58,94))
        a.p=r@V(0,.356*f,1.407-.664*f)
        a.lean=.87*f
        a.neck=V(.58*(fade(t,0,14)-fade(t,80,99))-.21*f,0,0)
        a.eye=1-.9*pulse(t,15,2)
        for s in [-1,1]:a.foot(s,r@V(s*.295,0,.129),r)
        lift=fade(t,55,94)
        obj=r@V(0,-.739-.08*sin(pi*lift),.236+1.57*lift)
        o.orb(obj,[.236]*3,'ffae36')
        for s in [-1,1]:
            pos=mix(r@V(s*.545,-.12,1.31),obj+r@V(s*(.31145 if s<0 else .31303),0,0),fade(t,14,49))
            pos+=r@V(.12*s,0,.13)*sin(pi*fade(t,14,49))
            a.hand(s,pos,-r@Y,Z,r@V(s,.16,-.4))

def gesture(a,o,t,n):
    a.eye=1-.97*pulse(t,9,1.6)
    a.breath=.02*sin(.075*t)
    if n in ('wave','point'):
        reach=fade(t,3,26)
        if n=='wave':
            reach=.86*reach+.14*timing('13_27','RightHand',0,160,fade(t,2,27))
            reach*=1-fade(t,60,78)
            w=sin((t-25)*.36)*(fade(t,18,26)-fade(t,54,63))
            a.neck=V(-.04,-.082*reach,.2*reach)
            a.smile=.46
            dest=V(1.081+.112*w,-.22,3.005+.045*cos(.36*t))
            fingers=V(.48*w,0,1)
        else:
            a.yaw=.35
            reach=fade(t,8,33)
            w=pulse(t,35,4)
            a.neck=V(.02,.02,.66*fade(t,0,17))
            a.look=.14*(fade(t,0,6)-fade(t,10,19))
            dest=V(1.343+.026*w,-.72,2.51-.04*fade(t,33,56))
            fingers=V(.94,-.36,.075)
        a.tilt=.033*reach
        pos=mix(V(.54,-.11,1.33),dest,reach)
        pos+=V(.31,-.38,.05)*sin(pi*reach)
        a.hand(1,pos,mix(-Z,fingers,reach)+X*.34*sin(pi*reach),mix(-Y,-X,reach) if n=='wave' else -Y,V(.47,.65,-.9),'point' if n=='point' and t>17 else '')
    elif n=='nod':
        a.yaw=.38
        k=line(t,(0,0),(10,-.083),(19,.384),(27,-.035),(36,.286),(47,-.024),(55,0))
        a.neck=V(k,0,0);a.lean=.102*k
        a.eye=1-.88*pulse(t,19,2.4)-.54*pulse(t,36,2.1)
    elif n=='shake_head':
        yaw=line(t,(0,0),(9,.11),(19,-.59),(30,.605),(42,-.425),(53,.08),(59,0))
        a.neck=V(.045,-yaw*.11,yaw)
        a.tilt=.024*yaw;a.smile=-.086
    elif n=='shrug':
        shrug=fade(t,7,23)-fade(t,37,56)
        curve=capture_curve('111_25','RightHand')
        wrist=(np.interp(290*t/56,np.arange(len(curve)),curve)-curve.mean())/np.ptp(curve)
        a.raise_by=.119*shrug
        a.neck=V(.03,.105*shrug,-.045*shrug)
        a.smile=-.137*shrug
        for s in (-1,1):
            v=shrug
            a.hand(s,mix(V(.52*s,-.075,1.33),V(1.01*s,-.49,2.34+.15*wrist+.044*s),v),
                   mix(-Z,V(.81*s,-.32,.22),v),mix(-Y,Z,v)+X*.13,V(s,.39,-1))
    elif n=='clap':
        prepare=fade(t,0,18);lower=fade(t,54,72)
        beat=max(pulse(t,j,3.29) for j in [23,36,49])
        a.smile=.44;a.lean=.051*beat
        for s in [-1,1]:
            amount=prepare-lower
            pos=mix(V(.54*s,-.09,1.334),V(s*(.422-.34*beat),-.732,2.13+.05*beat),amount)
            a.hand(s,pos,mix(-Z,V(0,-1,.27),amount),mix(-Y,Z,amount)+X*.25*sin(pi*amount),V(s,.37,-1),rest=(s*X,0,beat))
    elif n=='laugh':
        x=capture_curve('13_14','Neck')
        v=np.interp(1150+11*t,np.arange(len(x)),x)
        strength=fade(t,4,17)-fade(t,61,82)
        breath=(.5-.5*cos((t-17)*.63))*strength
        a.lean=(-.175+.051*(21-v))*strength+.11*breath
        a.tilt=.043*strength*sin(t*.112)
        a.neck=V(-.21*strength+.075*breath,0,.095*strength)
        a.raise_by=.056*breath
        a.jaw=.83*breath+.11*strength;a.smile=.51
        a.eye=1-.96*strength
        for s in [-1,1]:
            a.hand(s,mix(V(s*.53,-.08,1.32),V(s*.25,-.406,1.795+.14*s+.046*breath),strength),
                   mix(-Z,V(-s,.12,.1),strength),-Y,V(s,.18,-.15))
    elif n=='cry':
        a.guard=True
        v=fade(t,7,35)-.28*fade(t,75,96)
        motion=capture_curve('79_72','Neck')
        drop=(motion[0]-np.interp(t*9,np.arange(len(motion)),motion))*.033
        sob=v*(pulse(t,44,4)+.75*pulse(t,53,3)+pulse(t,68,4)+.54*pulse(t,76,3))
        a.lean=.136*v+drop+.04*sob
        a.neck=V(.16*v,.06*v,-.045*v)
        a.smile=-.404*v;a.eye=1-.95*v;a.raise_by=.065*sob
        center=a.p+rx(a.lean)@Z*1.884
        for s in [-1,1]:
            f=fade(t,10+s*3,36+s*3)
            wipe=.106*pulse(t,69+s*7,6)
            hand=center+V(s*(.345+wipe),-.595,-.435-.025*sob)
            dest=mix(hand,V(s*.35,-.58,2.18),fade(t,80,97))
            a.hand(s,mix(V(s*.56,-.11,1.32),dest,f)-Y*.35*sin(pi*f),
                   mix(-Z,V(-s*.3,-.33,1),f)+V(.18*s,-.23,0)*sin(pi*f),-s*X,V(s,.14,-1))
            if t>38:
                z=fade(t,39+4*s,62+4*s)
                scale=.041*sin(pi*z)**.5+.0001
                o.orb(center+V(.245*s,-.671,-.19-.71*z),[scale,scale,scale*1.6],'7adcfb')

def build(name,t,inspect=False,*,end_face=None,loops=2):
    if name=='excited_bounce':
        t=cycle_time(min(t,ends(name,loops)[-1]-1),loops)
    else:t=min(t,BEATS[name][-1]-1)
    o=Props()
    m=POSES[750].copy()
    red=Body(m,'Red',t);cast=[red]
    if name in ('sit_down','sit_idle','stand_up'):seated(red,o,t,name)
    elif name in ('bow','kneel','get_up','pick_up'):lower_body(red,o,t,name)
    elif name in ('lie_down','sleep_back','sleep_side','wake_up'):bed_pose(red,o,t,name)
    elif name in FAST:
        from fast_reaction import pose
        pose(red,t,name,o)
        if name=='high_five':
            blue=Body(m,'Blue',t);cast.append(blue)
            pose(blue,t,name,o)
    else:gesture(red,o,t,name)
    if len(cast)==1:m[37:74,0,3]=50;m[84:118,0,3]=50
    shoes=[]
    for actor in cast:shoes.extend(actor.rig())
    if name in FAST:
        from fast_reaction import finish,expression
        for actor in cast:
            finish(actor,name,t)
            expression(actor,name,t,o,end_face)
    if inspect:return cast,m,o
    return {'R':{'shoes':shoes}},m,o.cue()

class Performance:
    """A reusable full-cast shot. Durations beyond the action extend its hold."""
    def __init__(self,s):
        from director import Scene,fields,require
        options=['end_face','strength'] if s.get('performance') in FAST else []
        if s.get('performance')=='excited_bounce':options.append('loops')
        fields(s,['performance','frames','camera','light','set','caption','shutter']+options)
        self.strength=s.get('strength')
        if 'strength' in s:
            from strength import LEVELS,ARRIVAL
            require(isinstance(self.strength,str) and self.strength in LEVELS,'Use small, medium or big')
            require(type(s.get('frames')) is int and s['frames']>ARRIVAL[s['performance']],'Shot ends before reaction accent')
        self.end_face=s.get('end_face')
        require('end_face' not in s or self.end_face in FACES,'Unknown end_face')
        self.loops=s.get('loops',2)
        require(type(self.loops) is int and self.loops>0,'loops requires a positive integer')
        self.name=s['performance']
        require(isinstance(self.name,str) and self.name in BEATS,'Unknown performance')
        base={k:v for k,v in s.items() if k not in ['performance']+options}
        base.setdefault('set','sky')
        base.setdefault('camera',[0,-10.6,3.6,0,0,1.92,.9])
        if 'loops' in s:
            duration=28+8*self.loops
            base.setdefault('frames',duration)
            require(base['frames']>=duration,'Need 28 + 8*loops frames for excited_bounce')
        self.stage=Scene(base)
        self.frames=self.stage.frames
        self.k=self.stage.k
        self.walking=7 if self.name in BED else 3
        self.shutter=self.stage.shutter
        if self.name in FAST:self.shutter=s.get("shutter",.15)
    def shutter_at(self,t):
        if self.name in FAST and not snap(self.name,t):return 0
        return self.shutter
    def sample(self,t):
        shot,_,_=self.stage.sample(t)
        if self.strength:
            from strength import camera
            shot['camera']=camera(shot['camera'],self.name,self.strength,t)
        support,m,props=build(self.name,t,end_face=self.end_face,loops=self.loops)
        shot.update(support)
        shot['actors']={'R':[0,0,0]}
        return shot,m,props
