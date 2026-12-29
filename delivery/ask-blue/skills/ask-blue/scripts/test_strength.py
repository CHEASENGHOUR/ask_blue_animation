"""Approved T-126 reactions, before applying camera and sound."""
import hashlib
import numpy as np
from fast_reaction import MOVES,ends
from acting import build

def approved_track(name):
    digest=hashlib.sha256()
    for k in range(ends(name,4)[-1]*2):
        _,m,props=build(name,k/2,loops=4)
        for value in (m,props):
            digest.update(np.asarray(value,dtype='<f4').tobytes())
    return digest.hexdigest()

LOCKS={
    'surprise_big': '73bdb64ee066364761757d4992f5edf7e52ea3b343364938e76be1bba1fcf8f7',
    'double_take': '5186fc47ec8db4544d20f5246ad4a8942a3da05939ff43f9e2023ec8a6a88528',
    'hype_jump': '4ed920d11b8175607c8a1cfecf22f27aa9334e5bd1962895c41d4415aa1ad2d6',
    'surprise_small': '9522b903c37b6dccb68cec9a207edb4695cacf95af345a092ab80918bfdf0880',
    'shock_freeze': 'b682c6a5b39dcf2bcc34ef71ca0a767a970b92d4bab363bcb444a338bdaf5fec',
    'scared_jump': '127e311945908cc903e72f3dbbaf9593ef41e9e2f40eedae5ea478f585afd302',
    'realize': 'ee7b38776448886d9e7ecf5cc5d262819af0704b4c85a4eabc501b247967232d',
    'victory': '664625df8a327fd48b26f1e712dc85c5de8e8a0eb56f8921b0cb67db0fb75e54',
    'excited_bounce': '341d2d2feb74bb1b328cac898036cb3247c5f1d08e89e283818b30002be055da',
    'laugh_burst': 'a822edc8d748f35fac2886dbc79b7b06b8ac75e45757ff120c172b0c89a98529',
    'angry_snap': 'f0304150e629e827a5ea067d437984febd0ca2db14531a9a2769599700bfe38e',
    'high_five': '5974588b83ae23cf3aaa6dc5016d720fa0e94f58620e5a569b0b188bb1f163cf',
}

def test_strength():
    import json
    from pathlib import Path
    from tempfile import TemporaryDirectory
    from acting import Performance
    from strength import ARRIVAL,LEVELS,motion,soundtrack,read_pcm,SOUNDS,SPF
    from render import plan
    from strength import events
    manifest=json.loads((SOUNDS/'sources.json').read_text())
    for row in manifest['cuts']:
        assert hashlib.sha256((SOUNDS/row['file']).read_bytes()).hexdigest()==row['sha256']
    assert set(LOCKS)==set(ARRIVAL)==set(MOVES)
    for name in MOVES:
        assert approved_track(name)==LOCKS[name],name
        count=ends(name)[-1]
        original=Performance(dict(performance=name,frames=count))
        at=ARRIVAL[name]
        for level,(amount,frames,_) in LEVELS.items():
            shot=Performance(dict(performance=name,frames=count,strength=level))
            kicks=[]
            for t in range(count):
                z,x,y=motion(name,level,t)
                if x or y:kicks.append(t)
                if not frames:assert z==1
                elif at-frames<t<at:assert 1<z<1+amount
                elif t<=at-frames:assert z==1
                elif t==at:assert z==1+amount
            assert kicks==(list(range(at,at+6)) if level=='big' else [])
            ref,rig,cue=original.sample(at)
            accented,posed,props=shot.sample(at)
            assert np.array_equal(posed,rig) and np.array_equal(cue,props)
            def distance(camera):
                return np.linalg.norm(np.subtract(camera[:3],camera[3:6]))
            assert np.isclose(distance(ref['camera'])/distance(accented['camera']),1+amount)
        print(name,'locked',flush=True)
    shots=[dict(performance=n,frames=44,strength=k) for n in ('surprise_big','hype_jump') for k in LEVELS]
    timeline=plan(dict(shots=shots))
    hits=events(timeline)
    assert hits==[(44*i+(13 if i<3 else 14),s['strength']) for i,s in enumerate(shots)]
    with TemporaryDirectory() as td:
        out=Path(td)/'cue.wav'
        soundtrack(len(timeline),hits,out)
        sig=read_pcm(out)[:,0]
        for i,(at,level) in enumerate(hits):
            x=sig[i*44*SPF:(i+1)*44*SPF]
            assert abs(x).argmax()//SPF==at-i*44
            assert np.argmax(x!=0)//SPF==at-i*44
        print('All six single-sound cues match the source frames')

if __name__=='__main__':test_strength()
