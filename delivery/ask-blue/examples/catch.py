"""The Little Sun. Blue tosses a light. Red catches it. Pip races the light."""
import json
from pathlib import Path

# Independent beats for the wind-up, release, follow-through and wrist recoil.
blueHand=[[0,-.60,-.67,2.03],[14,-.53,-.68,2.14],[26,-.66,-.68,1.82],
          [35,-.45,-.70,2.26],[40,-.33,-.68,2.43],[57,-.49,-.61,1.86],[81,-.63,-.52,1.48],[119,-.64,-.5,1.5]]
redHand=[[0,.61,-.39,1.35],[13,.61,-.39,1.35],[37,.49,-.60,1.95],
         [56,.38,-.70,2.26],[63,.5,-.72,1.98],[81,.56,-.69,2.22],[106,.47,-.7,2.32],[119,.48,-.7,2.31]]
ball=[[j,x+.055,y,z+.225] for j,x,y,z in blueHand if j<=35]
for j in range(36,56):
    u=(j-35)/21
    ball.append([j,-.395+.72*u,-.7,2.485+2.68*u*(1-u)])
ball.extend([[j,x-.055,y,z+.225] for j,x,y,z in redHand if j>=56])
curl=lambda a:[[0,0,0,0,0,0],[a,.45,.56,.58,.65,.25],[a+14,.1,.15,.18,.2,.1]]
scene=dict(frames=120,set='lift',pose=750,shutter=.18,
 camera=[[0,0,-6.6,2.65,0,-.35,2.20,.85],[45,0,-6.49,2.95,0,-.35,2.57,.85],
         [77,.27,-7.15,2.78,.17,-.35,2.50,.85],[119,.33,-6.28,2.73,.19,-.35,2.33,.85]],
 Blue=dict(rightHand=blueHand,rightCurl=curl(21),head=[[0,.16,0,0],[22,.25,0,-.08],[45,-.16,0,.18],[65,.12,0,.13],[115,.04,0,.22]],
           lean=[[0,0,0,0],[25,.04,.04,0],[40,-.04,.05,0],[72,.01,0,0]],lids=[[0,1],[21,1],[23,.05],[26,1]]),
 Red=dict(leftHand=redHand,leftCurl=curl(65),head=[[0,.09,0,0],[44,-.17,0,-.07],[64,.26,0,.08],[99,.12,0,.19],[119,.08,0,.1]],
          lean=[[0,0,0,0],[51,.03,-.04,0],[65,.06,0,0],[99,-.02,0,0]],lids=[[0,1],[59,1],[61,.05],[65,1]]),
 Pip=dict(anchors=[
              dict(on='Blue.head',offset=[0,0,.699],weight=[[0,1],[22,1],[34,0]]),
              dict(on='Red.head',offset=[0,0,.699],weight=[[0,0],[78,0],[94,1]])],
          bob=[[0,0],[16,0],[22,-.055],[30,0],[92,0],[97,-.048],[106,0]],
          at=[[0,-.96,-.09,3.89],[20,-.94,-.16,3.92],[33,-.70,-.62,4.07],[51,-.1,-.64,3.78],
              [68,.62,-.64,4.03],[83,.98,-.26,4.19],[94,.98,-.20,3.89],[99,.98,-.20,3.87],[114,.98,-.20,3.9]],
          yaw=[[0,-.25],[55,-.18],[72,-.78],[94,-2.75]],spread=[[0,0],[20,0],[29,1],[86,1],[102,0]],
          tuck=[[0,0],[25,0],[38,1],[75,1],[88,0]],pitch=[[0,0],[22,-.18],[35,.14],[53,-.14],[82,.29],[95,-.08],[102,0]],
          roll=[[0,0],[46,.16],[60,-.20],[89,0]],blink=[[0,0],[103,0],[106,1],[109,0]],head=[[0,0],[17,-.33],[34,0],[114,.25]]),
 props=[dict(shape='orb',arc=dict(start=35,end=56,gravity=10.94),at=ball,size=[.154]*3,color='39e8cf',
             anchors=[dict(on='Blue.rightHand',offset=[.055,0,.225],weight=[[0,1],[35,1],[35.01,0]]),
                      dict(on='Red.leftHand',offset=[-.055,0,.225],weight=[[55.99,0],[56,1]])])],
 light=[[j,x,y,z+.31,1,1.25] for j,x,y,z in ball])


# Keep example outputs outside the portable installation.
if __name__=='__main__':
    import numpy as np
    import wave
    out=Path('jobs/effects')
    out.mkdir(parents=True,exist_ok=True)
    rng=np.random.default_rng(73)
    (out.parent/'catch.json').write_text(json.dumps({'shots':[scene]},indent=1))
    scripts=Path(__file__).resolve().parents[1]/'skills'/'ask-blue'/'scripts'
    with wave.open(str(scripts/'sounds/box-v2/night_city.wav'),'rb') as src:
        with wave.open(str(out/'air.wav'),'wb') as dst:
            dst.setparams((1,2,48000,0,'NONE','NONE'))
            dst.writeframes(src.readframes(scene['frames']*1600))
    cues=[dict(frame=0,file='air.wav')]
    def sound(key,start,length,gain,smoothing,attack):
        t=np.arange(int(48000*length))/48000
        noise=np.convolve(rng.normal(size=len(t)),np.hanning(smoothing),mode='same')
        a=noise*(1-np.exp(-t/attack))*np.exp(-t/(length*.23))
        a*=np.clip((length-t)*100,0,1)
        with wave.open(str(out/key),'wb') as w:
            w.setparams((1,2,48000,0,'NONE','NONE'))
            w.writeframes((a*gain*30000/max(abs(a))).astype('<i2').tobytes())
        cues.append(dict(frame=start,file=key))
    sound('cast.wav',28,.55,.24,104,.12)
    sound('palm.wav',56,.28,.46,264,.002)
    sound('glove.wav',56,.17,.14,18,.001)
    for j,start in enumerate((23,36,50,64,78,90)):
        sound(f'wing{j}.wav',start,.29,.10,36,.06)
    sound('feet.wav',94,.15,.14,125,.001)
    (out/'cues.json').write_text(json.dumps(cues))
