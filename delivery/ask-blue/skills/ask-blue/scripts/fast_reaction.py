"""New 30 Hz short reactions. Source ticks may also be sampled at half frames."""
from math import sin,cos,pi
import numpy as np
from director import POSES,unit,move
from walk import fade,rz

MOVES=('surprise_big','double_take','hype_jump','surprise_small','shock_freeze',
       'scared_jump','realize','victory','excited_bounce','laugh_burst','angry_snap','high_five')
PHASES=('Freeze','Eyes first','Prepare','Snap','Hold','Settle')
ENDS=(4,6,9,14,32,44)

DOUBLE=(10,18,28,31,35,50,62)
HIGH=(4,6,10,13,18,21,34,46)
FACES=('curious','worried','nervous','annoyed','happy','neutral')
DEFAULT_FACE={n:('curious' if n in ('surprise_small','surprise_big','double_take') else
                 {'angry_snap':'annoyed','scared_jump':'nervous','shock_freeze':'worried'}.get(n,'happy')) for n in MOVES}

def ends(name,loops=2):
    if name=='excited_bounce':
        return (14,)+tuple(14+8*i for i in range(1,loops+1))+(28+8*loops,)
    return DOUBLE if name=='double_take' else HIGH if name=='high_five' else ENDS

def cycle_time(t,loops):
    # 14 frame entrance, complete 8 frame periods, 14 frame exit.
    if t<14:return t
    if t>=14+8*loops:return t-8*(loops-2)
    return 14+(t-14)%8

def lid(t,onset):
    return fade(t,onset,onset+2)-fade(t,onset+3,onset+5)

def phase(t,name=''):return sum(t>=k for k in ends(name)[:-1])
def snap(name,t):
    if name=='high_five':return 13<=t<18
    return (31<=t<35) if name=='double_take' else (9<=t<14)

def pose(a,t,name,props):
    from acting import V,X,Y,Z,line,mix,pulse,rx,ry,vertices,bend
    # Floor and hips in the initial heading frame. The two jumps have different
    # launch speeds, foot recovery and time of impact.
    back=name=='surprise_big'
    hype=name=='hype_jump'
    if not (back or hype):
        return extra(a,t,name,props)
    R=rz(.63 if back else -.32)
    a.yaw=.63 if back else -.32
    def key(*values):return float(line(t,*values))
    def accent(delay=0):
        return float(line(t-delay,(5,0),(8,-.13),(11.2,1.105),(14.8,.94),(18,1),(32,1),(41,0)))
    def motion(c,w):return pulse(t,c,w)*fade(t,5,8)*(1-fade(t,40,43))
    still=fade(t,13,17)*(1-fade(t,30,41))
    micro=still*sin((t-12)*.48)
    blink=1-.92*motion(36,1.05)
    wide=key((3,0),(5,1),(8,.87),(11,1.14),(16,.99),(31,.91),(39,0))
    a.eye=(1+.57*wide+.027*micro)*blink
    a.breath=.021*micro
    body=accent(1)
    head=accent()
    center=V(0,0,1.404)
    rise=0
    if back:
        # Start with weight on the toes and push backwards. The rear shoe
        # accepts the landing before the front shoe catches up.
        distance=.93
        center[1]=-.43+distance*fade(t,8,19)-.084*motion(8,1.4)
        center[0]=.066*motion(17,2.3)
        rise=.296
        z=key((5,1.404),(8,1.163),(9.5,1.425),(17.5,1.421),(20,1.126),
              (23,1.329),(26,1.265),(31,1.289),(40,1.42),(43,1.404))
        air=np.clip((t-9.5)/8,0,1)
        center[2]=z+4*rise*air*(1-air)+.009*micro
        lean=-.229*body+.158*motion(8,1.4)+.151*motion(20,1.9)+.012*micro
        tilt=-.066*body+.015*micro
        yaw=-.13*body
        a.neck=V(-.096*head+.09*motion(20.9,2),.053*head,-.128*head+.021*micro)
        a.look=-.186*(fade(t,3,5)-fade(t,8,13))
        a.jaw=key((5,0),(8,.13),(11.5,.98),(19,.77),(25,.69),(32,.64),(39,0))
        a.smile=.22-.24*body
    else:
        rise=.55
        air=np.clip((t-9.5)/9.5,0,1)
        z=key((5,1.404),(8,1.014),(9.5,1.424),(19,1.418),(21.5,1.022),
              (24.6,1.43),(27,1.294),(30,1.368),(32,1.347),(40,1.411),(43,1.404))
        center=V(.065*body,-.13*motion(13,3.1)+.108*motion(8,1.6)+.12*motion(21.4,1.78),
                 z+4*rise*air*(1-air)+.009*micro)
        lean=.367*motion(8,1.34)-.092*body+.453*motion(21.25,1.72)+.095*motion(27,1.42)
        tilt=-.149*body+.02*micro
        yaw=-.119*body+.061*motion(22,2)
        a.neck=V(-.078*head-.13*motion(8,1.45)-.10*motion(21,1.6),.058*body,.28*head+.019*micro)
        a.jaw=key((5,0),(8,.075),(12,.06),(18,.065),(22,.02),(26,.065),(32,.05),(40,0))
        a.smile=.22+.724*head
    if hype:a.raise_by=.064*fade(t,8,12)*(1-fade(t,32,40))
    a.p=R@center
    B=R@rz(yaw)@rx(lean)@ry(tilt)
    a.body=B
    props.rod(a.p+B@Z*1.109,a.p+B@Z*1.18,.092,"202c42")
    a.finger_pose={}
    for s in (-1,1):
        hip=a.p+R@V(s*.18,0,0)
        start,end=((9.25,17.7) if s>0 else (9.45,18.5)) if back else ((9.4,19) if s<0 else (9.5,18.85))
        u=np.clip((t-start)/(end-start),0,1)
        arch=4*u*(1-u)
        pitch=(.37 if back else .52)*arch
        shoe=R@rz(s*(.093+.09*arch))@rx(pitch)
        floor=-np.min(vertices()[17 if s<0 else 33]@shoe[2])
        if back:
            ankle=V(s*(.231+.072*fade(t,start,end)),
                    -.43+(.93+.145*s)*fade(t,start,end),floor+arch*(.44+.025*s))
        else:
            ankle=V(s*(.238+.084*arch),arch*(.182-.286*s),floor+arch*(.765-.094*s))
        a.foot(s,R@ankle,shoe)
        a.knees[s]=bend(hip,R@ankle,R@V(s*.15,-1,0),.668)
        # FK on two unit directions keeps the original arm lengths even on
        # the passing poses. Delay elbow, forearm and finger accents.
        def arm_key(delay,rest,pre,arc,hit,read):
            return line(t-delay,(5,rest),(8,pre),(10.6,arc),(12,hit),(15,read),
                        (31,read),(36,arc),(41,rest))
        def v(x,y,z):return V(s*x,y,z)
        delay=.25*(1-s)
        A=v(.163,.145,-1)
        F=v(.053,-.39,-1)
        if back:
            U=arm_key(delay,A,v(.05,.55,-1),v(.89,-.13,-.88),v(.94,-.48,-.04),v(.78,-.52,-.34))
            L=arm_key(delay+.95,F,v(.11,-.105,-1),v(.46,-1,.05),v(.175,-.25,1),v(.075,-.47,1))
            L+=v(.072*micro,-.09*motion(20,2),-.08*motion(19,2))
        elif hype and s==1:
            U=arm_key(0,A,v(.24,.88,-.81),v(1,-.41,-.13),v(1.17,-.09,.978),v(1.05,-.15,.79))
            L=arm_key(.86,F,v(.14,-.28,-1),v(.38,-1,.35),v(.61,-.087,1),v(.57,-.22,1))
            U+=v(.015*micro,-.065*micro,-.34*motion(21,2)+.13*motion(25,1.7))
            L+=v(-.06*micro,-.2*motion(22,1.8),0)
        elif hype:
            U=arm_key(.45,A,v(.2,.89,-1),v(.4,.66,-1),v(.66,.69,-.83),v(.48,.53,-1))
            L=arm_key(1.34,F,v(.15,-.13,-1),v(.14,-.75,-.5),v(-.145,-.92,.67),v(-.153,-1,.36))
            pump=motion(21.8,2.15)
            L+=v(.24*pump, .24*pump,.11*micro-1.45*pump)
            U+=v(.16*pump,-.42*pump,-.19*pump)
        shoulder=a.p+B@V(.427*s,0,.946+a.raise_by)
        elbow=shoulder+.566*(B@unit(U))
        wrist=elbow+.566*(B@unit(L))
        a.elbows[s]=elbow
        d=unit(L+v(.012,.04,-.21*motion(11.7+delay,1.15)+.135*motion(35,1.4)))
        effort=fade(t,10.5+delay,14+delay)-fade(t,33,40)
        # Transport the thumb around the wrist as the forearm swings past
        # horizontal. A fixed thumb reference can flip at the passing pose.
        tangent=unit(np.cross(d,X))
        roll=1.24*effort if back else (.51 if hype else .24)*effort
        thumb=tangent*cos(roll)-s*unit(np.cross(tangent,d))*sin(roll)
        a.hand(s,wrist,B@d,B@thumb)
        a.finger_pose[s]=(B@d,B@thumb,effort)

def finish(a,name,t):
    from acting import basis
    m=a.m
    if name=='double_take':
        m[0,:,:3]=a.facing
    # The ordinary blink control narrows raised lids. Give the startled
    # eyes a wider footprint as well, without moving them off the sphere.
    for i in (2,18):
        m[i,:,3]+=m[0,:,2]*.079*max(0,a.eye-1)
        m[i,:,0]*=(1+.54*max(0,a.eye-1))/max(.5,1+.35*(1-a.eye))
    if name=='high_five':align_pads(a,t)
    for s,(d,u,effort) in a.finger_pose.items():
        g=a.glove+(17 if s>0 else 0)
        spread=.14*effort if name=='surprise_big' else 0
        curl=.16-.124*effort
        if name=='hype_jump':
            curl+=1.005*(fade(t,8.85,12.75)-fade(t,33.2,39.55))
        if name=='double_take':curl+=.09*effort
        if name in ('victory','excited_bounce','scared_jump','angry_snap','realize'):
            curl+=.958*effort
        # Curl toward the palm, then wrap the thumb over the fingertips.
        normal=basis(d,u)[:,2]*s
        for finger in range(5):
            if finger==0 and s==1 and name in ('angry_snap','realize'):continue
            start=g+2+3*finger
            axis=unit(np.cross(d,normal if finger<4 else -u))
            K=np.array([[0,-axis[2],axis[1]],[axis[2],0,-axis[0]],[-axis[1],axis[0],0]])
            for l in range(start,start+3):
                angle=curl*(.73 if finger==4 else 1)
                rot=np.eye(3)+sin(angle)*K+(1-cos(angle))*K@K
                move(m,list(range(l,start+3)),m[l,:,3].copy(),rot)
            if finger<4:m[start:start+3,:,3]+=spread*(1.5-finger)*.087*unit(u)

def expression(a,name,t,o,end_face=None):
    """Local coordinates on the sphere. No face card or silhouette overdraw."""
    from acting import pulse,line
    # Reuse the same expression for each repeat and delay the exit.
    if name=='high_five':t-=2*fade(t,21,31)
    speed=fade(t,3,5)
    end=fade(t,31,41)
    e=speed-end
    w=.14;h=.012;smile=.025;teeth=arc=tilt=0
    eyeZ=-.036+.082*e
    mouthZ=-.198
    x=a.look*.65
    left=right=1+.7*speed-.3*fade(t,12,16)-.4*end
    if name=='double_take':
        start=fade(t,27,29)
        e=start-fade(t,49,59)
        eyeZ=-.03+.065*e
        unequal=fade(t,27,28)-fade(t,29,30)
        left=1+.65*e+.29*unequal
        right=1+.65*e-.48*unequal
        w-=.063*e;h+=.068*e;smile*=1-e
    elif name in ('surprise_big','surprise_small','scared_jump','shock_freeze'):
        strength={'surprise_big':1,'surprise_small':.70,'scared_jump':.89,'shock_freeze':.83}[name]
        eyeZ+=.053*e
        openO= e*(1-.12*fade(t,14,20))
        w+=((.212*strength)-w)*openO
        h+=(.206*strength-.012)*openO
        mouthZ-=.052*openO
        smile*=1-e
        if name=='shock_freeze':
            x=.075*(fade(t,9,13)-fade(t,20,24))
            eyeZ-=.064*(fade(t,10,15)-fade(t,24,29))
    elif name in ('hype_jump','victory','excited_bounce','laugh_burst','high_five'):
        if name=='hype_jump':
            arc=fade(t,9.5,12)-fade(t,16,18.7)
        elif name=='victory':arc=fade(t,9,12)-fade(t,19,23)
        elif name=='laugh_burst':arc=fade(t,7,9)-fade(t,32,38)
        elif name=='high_five':arc=fade(t,15,18)-fade(t,21,25)
        else:
            left=right=1+.7*speed-.3*fade(t,10,14)-.4*end
            arc=(.5-.5*cos((min(30,max(14,t))-14)*pi/4))*e
        cheer=e
        if name=='laugh_burst':
            cheer=(fade(t,6,8)-end)*(.71+.29*cos((t-12)*.89))
        w+=.134*cheer;h+=.125*cheer;smile+=.085*cheer
        teeth=cheer;mouthZ-=.052*cheer
    elif name=='angry_snap':
        angry=fade(t,6,8)-end
        tilt=.78*angry
        left=right=1+.55*e-.68*angry
        h+=.068*angry;w+=.043*angry;smile-=.115*angry;teeth=angry*.92
    elif name=='realize':
        w-=.042*e;h+=.082*e;smile+=.048*fade(t,15,22)*(1-end)
    # The upper lid crosses the eye while its width stays intact. Swap
    # expressions under the closed lid, then reveal the chosen ending.
    tick=t-(18 if name=='double_take' else 0)
    closure=lid(tick,33)
    if name=='double_take':closure+=lid(t,10)
    face=end_face or DEFAULT_FACE[name]
    if face not in FACES:raise ValueError('Unknown end_face')
    gaze=.132*(fade(tick,35,37)-2*fade(tick,38,40)+1.45*fade(tick,41,43))
    # eye size, gaze, height, tilt, mouth width, bend and height
    target={
        'neutral':(1,0,-.036,0,.126,0,-.208),
        'curious':(1.18,.062,-.009,.04,.086,.003,-.212),
        'happy':(1.12,0,-.02,0,.181,.061,-.216),
        'annoyed':(1.08,.056,.014,.81,.136,-.061,-.184),
        'worried':(1.21,.042,-.142,-.49,.108,-.042,-.305),
        'nervous':(1.32,gaze,.002,-.26,.092,-.024,-.224)
    }[face]
    def blend(a,b,u):return a+(b-a)*u
    f=fade(tick,35,36)
    left,right,x,eyeZ,tilt,arc=[blend(i,j,f) for i,j in zip(
        [left,right,x,eyeZ,tilt,arc],[target[0],target[0],*target[1:4],0])]
    w,smile,mouthZ,h,teeth=[blend(i,j,fade(tick,32,40)) for i,j in zip(
        [w,smile,mouthZ,h,teeth],[*target[4:],.013,0])]
    if name=='high_five' and a.name=='Red':o.items.append([7]+[0]*14)
    o.items.append([6,a.base,left,right,arc,x,eyeZ,w,h,smile,tilt,0,mouthZ,teeth,closure])

def extra(a,t,name,o):
    from acting import V,X,Y,Z,rx,ry,mix,pulse,line,bend,vertices
    def k(*keys):return float(line(t,*keys))
    def hit(delay=0):
        return float(line(t-delay,(5,0),(8,-.135),(11.55,1.115),(15,.957),(18,1),(31,1),(41,0)))
    def bell(c,w):return pulse(t,c,w)*fade(t,5,8)*(1-fade(t,32,41))
    def cycle(period):return sin((t-9)*2*pi/period)
    head=hit(-.5);chest=hit(.8);arm=hit(1.15);hand=hit(1.95)
    active=fade(t,8,13)-fade(t,32,41)
    live=sin(.46*t)*(fade(t,13,17)-fade(t,30,41))
    yaw=lean=tilt=0
    base=.12
    root=V(0,0,1.394)
    neck=V(.026,0,0)
    a.finger_pose={}
    air=0
    sign=1 if a.name=='Red' else -1
    if name=='double_take':
        # Frames 1–10, 11–18, 19–28, 29–31, 32–35, 36–50, 51–62.
        # A fixed eyeline target, also visible after the long look-away.
        plinth=V(1.354,-1.674,0)
        o.orb(plinth+3.1645*Z,[.218]*3,"f8ac2f")
        o.rod(plinth+.04*Z,plinth+2.933*Z,.048,"53667b")
        o.box(plinth+.04*Z,V(.57,.53,.08),"405064")
        o.box(plinth+2.928*Z,V(.54,.484,.037),"405064")
        base=0
        away=fade(t,9,17); headback=fade(t,30,34); follow=fade(t,32,36)
        leave=fade(t,49,61)
        arm=fade(t,33,37)-leave;hand=fade(t,34,38)-leave
        live=sin((t-35)*.52)*(fade(t,35,39)-leave)
        yaw=.23-.514*fade(t,11,17)+.72*follow-.206*leave
        lean=.028*away-.147*follow+.125*leave+.018*live
        tilt=-.042*away+.165*follow-.123*leave
        root+=V(.083,-.008,-.064)*(follow-leave)
        a.look=-.18*(fade(t,9,11)-fade(t,13,17))+.21*(fade(t,29,31)-fade(t,32,35))
        bearing=.67-1.43*away+1.50*headback+.106*headback*pulse(t,34,1.15)-.07*leave
        a.facing=rz(bearing)@rx(.035-.042*(headback-leave))@ry(-.149*(headback-leave)+.016*live)
    elif name=='surprise_small':
        base=-.18
        yaw=.285*chest;lean=-.103*chest+.006*live;tilt=.064*chest
        neck=V(-.042*head,-.077*head,.714*head+.014*live)
        a.look=.27*(fade(t,3,5)-fade(t,8,12))
    elif name=='shock_freeze':
        base=-.185
        neck=V(.05,0,.16)
    elif name=='scared_jump':
        base=.32
        air=max(0,1-((t-13)/4)**2)
        root[2]=k((5,1.394),(8,1.089),(9,1.421),(17,1.418),(20,.935),(23,1.083),(26,1.019),(31,1.052),(41,1.394))+.367*air+.012*live
        root[1]=.149*bell(8,1.6)+.14*active
        lean=-.121*chest+.367*bell(8,1.4)+.414*fade(t,16,20)*(1-fade(t,31,41))
        neck=V(-.139*head,.102*head,-.15*head)
    elif name=='realize':
        base=-.242
        lean=.082-.193*chest+.012*live
        neck=V(.16-.404*fade(t,6,19)+.404*fade(t,31,40),.055*head,.28*head)
        a.look=.206*(fade(t,3,5)-fade(t,11,20))
    elif name=='victory':
        base=.193;lean=-.226*chest+.25*bell(8,1.55)+.014*live
        root[2]+=.046*chest-.24*bell(8,1.44)-.092*bell(15,1.64)
        neck=V(.034*head,.037*head,-.155*head)
    elif name=='excited_bounce':
        base=-.185
        active=fade(t,8,13)-fade(t,30,41)
        phase=(t-14)*pi/4
        beat=.5-.5*cos(phase) if 14<=t<30 else 0.
        shake=sin(2*phase-.43)
        live=0
        arm=fade(t,7,12)-fade(t,32,41)
        hand=fade(t,8,13)-fade(t,33,42)
        head=fade(t,6,11)-fade(t,31,41)
        root[2]+=k((5,0),(8,-.232),(11,-.086),(14,-.169),(30,-.169),
                   (36,.029),(39,-.017),(43,0))+.271*beat
        root[0]=.039*active*sin(phase)
        lean=.085*active*(1-beat)
        tilt=.047*active*sin(phase-.43)
        neck=V(-.038*head+.045*active*cos(phase-.65),-tilt*.65,.145*head)
    elif name=='laugh_burst':
        base=.344
        lean=.49*chest+.112*cycle(7)*active
        root[2]-=.183*active+.048*active*cycle(7)
        root[1]=.19*active;tilt=.084*chest
        neck=V(-.19*head+.079*active*cycle(7),-.088*head,-.234*head)
    elif name=='angry_snap':
        base=-.41
        yaw=.897*chest
        lean=.315*chest+.015*live
        root+=V(.074,.078,-.178)*chest
        neck=V(-.202*head,-.049*head,.161*head)
        a.look=.252*(fade(t,3,5)-fade(t,8,12))
    elif name=='high_five':
        base=.735*sign
        stride=fade(t,6,16)
        load=fade(t,5,10)-fade(t,12,18)
        reach=fade(t,12,18)-fade(t,22,26)
        recoil=fade(t,22,26)-fade(t,26,32)
        reset=fade(t,29,42)
        live=0
        lean=-.073*load+.036*reach-.122*recoil
        tilt=sign*(-.048*load-.019*reach-.033*recoil)
        neck=V(-.066*reach+.072*recoil,.025*sign*reach,sign*(.144+.067*load-.081*recoil))
        root[2]+=-.111*load+.019*reach-.168*recoil-.023*stride+.024*reset
        arm=fade(t,6,12)-fade(t,28,41)
        hand=fade(t,7,13)-fade(t,29,42)
    if name not in ('shock_freeze','double_take'):root[2]+=.004*live
    R=rz(base)
    offset=-sign*(1.21-.22*stride)*X if name=='high_five' else V(0,0,0)
    a.p=offset+R@root;a.yaw=base
    B=R@rz(yaw)@rx(lean)@ry(tilt)
    a.body=B;a.neck=neck
    o.rod(a.p+B@Z*1.109,a.p+B@Z*1.18,.092,'202c42')
    if name=='shock_freeze':
        # Both hands open around the ball. Its two rebounds decay under gravity.
        z=1.981-1.766*min(1,max(0,(t-9)/9))**2
        for start,duration,height in [(18,6,.362),(24,4,.097)]:
            u=np.clip((t-start)/duration,0,1)
            z+=height*4*u*(1-u)
        o.orb(R@V(.156*fade(t,18,33),-.812-.24*fade(t,18,34),z),[.215]*3,'f8ac2f')
    for s in (-1,1):
        def v(x,y,z):return V(s*x,y,z)
        shoe=R@rz(.091*s)@rx(.403*air)
        ankle=v(.253+.051*air,.223*air,-np.min(vertices()[17]@shoe[2])+.566*air)
        location=offset+R@ankle
        if name=='excited_bounce':
            # Roll on the actual sole, holding the point of support fixed.
            pitch=.419*active*beat
            F=shoe
            sole=vertices()[17 if s<0 else 33]
            toe=sole[np.argmin(sole@rx(.21)[2])]
            shoe=F@rx(pitch)
            location+=F@toe-shoe@toe
            location[2]=-np.min(sole@shoe[2])
        if name=='high_five':
            step=fade(t,6,14) if s==sign else 0
            location+=sign*X*(.368*step-.22*stride)
            location[2]+=.131*4*step*(1-step)
        a.foot(s,location,shoe)
        hip=a.p+R@v(.18,0,0)
        a.knees[s]=bend(hip,location,R@v(.16,-1,0),.668)
        shoulder=a.p+B@v(.427,0,.946)
        U=v(.161,.13,-1);L=v(.062,-.39,-1)
        target=U;lower=L;grip=0;direction=None
        if name=='double_take':
            target=v(.58,-.066,-1);lower=v(.115,-1,.17*s)
        if name=='surprise_small':
            target=v(.301,.072,-1);lower=v(.046,-.941,-.66+.19*s)
        if name=='shock_freeze':
            release=fade(t,7.8,10)
            pad=.29037 if s<0 else .29202
            pos=R@v(pad+(.55-pad)*release,-.812,1.981+.031*release)
            a.hand(s,pos,-R@Y,Z)
            a.elbows[s]=bend(shoulder,pos,R@v(1,0,-1),.566)
            continue
        if name=='scared_jump':
            target=v(.056,-.53,-1);lower=v(-.42,-.54,1)
            grip=active
        if name=='realize' and s==1:
            target=v(.614,-.391,-.861);lower=v(.24,-.393,1)
            direction=Z;grip=active
        if name=='victory':
            load=fade(t,5,8)-fade(t,8,12)
            U=mix(U,v(.764,-.57,-.29),load)
            L=mix(L,v(.53,-.5,.92),load)
            target=v(.473,.214,-1);lower=v(.175,-1,.062+.25*live)
            grip=fade(t,5,8)-fade(t,32,40)
        if name=='excited_bounce':
            target=v(.464,-.026,-1)
            lower=v(.436+.195*shake,-.74+.108*cos(2*phase),1+.236*shake)
            grip=active
        if name=='laugh_burst':
            target=v(.634,-.133,-1)
            lower=v(-.83,-.69,.263+.152*s+.135*cycle(7))
        if name=='angry_snap':
            if s>0:U+=v(.054*bell(9,1.66),0,0)
            target=v(.52,-1,.155) if s>0 else v(.42,.63,-1)
            lower=v(.89,-.72,.34) if s>0 else v(.081,-1,-.315)
            grip=active
        if name=='high_five':
            if s==sign:
                high_hand(a,s,t,shoulder,B,R)
                continue
            target=v(.62,.64,-1);lower=v(.23,-.75,-.69)
        # Rotate through a clear passing pose, including on release.
        def arc(f,g,amount):
            return unit(mix(f,g,amount)+v(.157,-.37,0)*sin(pi*max(0,min(1,amount))))
        up=arc(U,target,arm);low=arc(L,lower,hand)
        elbow=shoulder+.566*(B@up)
        wrist=elbow+.566*(B@low)
        d=unit(mix(low,direction,grip)) if direction is not None else low
        thumb=unit(np.cross(d,X))
        a.elbows[s]=elbow
        a.hand(s,wrist,B@d,B@thumb)
        a.finger_pose[s]=(B@d,B@thumb,grip)

def high_hand(a,s,t,shoulder,B,R):
    from acting import V,line,bend
    # Outside arc from the knuckles behind the shoulder into the midline.
    # Pin the palms from impact through the two hold frames.
    rest=V(.77,-.047,1.41)
    wind=V(.621,1.102,2.256)
    hit=V(.042,-.036,3.158)
    def sweep(*keys):
        # Continuous tangents through the swing. Turnarounds and holds
        # carry no velocity, and each component stays inside its span.
        if t<=keys[0][0]:return keys[0][1]
        def slope(i):
            if i==0 or i==len(keys)-1:return np.zeros(3)
            u,v,w=keys[i-1:i+2]
            a=(v[1]-u[1])/(v[0]-u[0])
            b=(w[1]-v[1])/(w[0]-v[0])
            return np.where(a*b>0,2*a*b/np.where(a*b>0,a+b,1),0.)
        for i,((start,A),(stop,B)) in enumerate(zip(keys,keys[1:])):
            if t<=stop:
                u=(t-start)/(stop-start)
                return A+(B-A)*u*u*(3-2*u)+u*(1-u)*(stop-start)*((1-u)*slope(i)-u*slope(i+1))
        return keys[-1][1]
    q=sweep((5,rest),(8,V(.665,.73,1.767)),(10,wind),(12,wind),
           (14,V(.462,.847,2.234)),(16,V(.213,.202,2.612)),
           (18,hit),(20,hit),(23,V(.253,-.18,2.56)),
           (26,V(.353,-.164,2.253)),(30,V(.363,-.082,2.48)),
           (34,V(.348,-.079,2.228)),(39,V(.38,-.025,1.963)),
           (44,V(.56,-.019,1.412)))
    pos=V(-s*q[0],q[1],q[2])
    pad=fade(t,14,17)-fade(t,21,24)
    if s<0:pos+=pad*V(.006,.003,-.008)
    # Approach the common contact plane with nonzero velocity. Only
    # the glove pads compress. The two arm segments retain their lengths.
    if 16<t<18 or 20<t<23:
        distance=18-t if t<18 else t-20
        pos[0]-=s*.086*distance*(1-fade(distance,0,2))
    angle=pi*(fade(t,5,10)-fade(t,33,44))
    d=V(0,-sin(angle),-cos(angle))
    thumb=V(0,-cos(angle),sin(angle))
    # Anchor the cuff to the heel of the palm. The glove origin is its center.
    a.wrist_to_pad=V(s*.077,0,.104)*(fade(t,13,17)-fade(t,21,25))
    pos-=a.wrist_to_pad
    arc=fade(t,11,17)-fade(t,23,34)
    a.elbows[s]=bend(shoulder,pos,V(s*(.13+1.26*(1-fade(t,8,12))),.53-1.13*arc,-1),.566)
    a.hand(s,pos,d,thumb)

def align_pads(a,t):
    """Straighten the four fingers, laying their pads in the palm plane."""
    blend=fade(t,13,17)-fade(t,21,25)
    if not blend:return
    red=a.name=='Red'
    g=135 if red else 84
    a.m[g:g+17,:,3]+=a.wrist_to_pad
    # Relative offsets in each glove's pointing pose. The last phalanx
    # unrolls more than the proximal one. Keep the backs convex.
    offsets=([.014,.022,.046, .018,.027,.051, .026,.035,.058, .034,.044,.067, 0,.017,.033]
        if red else [-.048,-.05,-.059, -.031,-.033,-.044, -.016,-.017,-.029, -.004,-.003,-.017,0,0,0])
    a.m[g+2:g+17,0,3]+=blend*np.array(offsets)
