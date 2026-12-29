"""Check every card against the installed engine and the portable assets."""
import hashlib
import json
import tempfile
from pathlib import Path
import numpy as np
from acting import BEATS, build
from bot import definition
from director import scene, HANDS
from fast_reaction import DEFAULT_FACE, FACES
from library import ROOT, card, entries, ambience
from locomotion import MOVES, FINITE, gait
from render import plan
from strength import LEVELS, ARRIVAL, SOUNDS, SPF, events, read_pcm

def check():
    inventory = entries()
    assert set(inventory) == set(MOVES) | set(BEATS) | {'left','right'}
    assert 'hug' not in inventory and len(inventory)==48
    assert len(list((ROOT/'moves').glob('*.json')))==46
    assert len(list((ROOT/'sequences').glob('*.json')))==2
    motion = Path(__file__).parent/'motion'
    sources = (motion/'SOURCES.md').read_text()
    captures = list(motion.glob('*.bvh'))
    assert len(captures)==18
    for clip in captures:
        row = next(line for line in sources.splitlines() if f'[{clip.name}]' in line)
        assert hashlib.sha256(clip.read_bytes()).hexdigest() in row, clip.name
    controls = definition()['parameters']['properties']['shots']['items']['properties']
    assert set(controls['move']['enum']) == set(inventory)
    assert set(controls['strength']['enum']) == set(LEVELS)
    assert set(controls['end_face']['enum']) == set(FACES)
    for name in inventory:
        c = card(name)
        n = c['frames']
        if name in MOVES:
            assert n == MOVES[name]
            if name not in FINITE:
                assert c['cycle_frames'] == gait(name)[3]
        elif name in BEATS:
            assert n == BEATS[name][-1]
        else:
            assert n == 150
        assert c['loop'] == (name in set(MOVES)-FINITE or name in ('excited_bounce','sleep_back'))
        assert round(c['seconds']*30) == n
        data = plan({'shots':[{'move': name}]})
        assert len(data) == n
        spec = data[0][0][0]
        obj = scene(spec)
        for t, label in ((0,'first_frame'), (n-1,'last_frame')):
            m = obj.sample(t)[1]
            for actor, saved in c[label].items():
                b,g = HANDS[actor]
                for field, bone in zip(('head','hips','left_hand','right_hand','left_foot','right_foot'),
                                       [b,b+1,g,g+17,b+17,b+33]):
                    np.testing.assert_allclose(saved[field],m[bone,:,3],atol=.000051,err_msg=name)
                np.testing.assert_allclose(saved['heading'],-m[b+1,:,1],atol=.000051)
        if name in DEFAULT_FACE:
            assert c['default_end_face']==DEFAULT_FACE[name]
            assert c['accent_frame']==ARRIVAL[name]
            for strength in LEVELS:
                data=plan({'shots':[dict(move=name,strength=strength,end_face='neutral')]})
                assert events(data)==[(ARRIVAL[name],strength)]
                assert scene(data[0][0][0]).end_face=='neutral'
    assert len(plan({'shots':[dict(move='excited_bounce',loops=4)]})) == 60
    assert np.array_equal(build('sleep_back',14)[1],build('sleep_back',134)[1])
    assert 'Blue' in json.loads(plan({'shots':[dict(move='walk_left',actor='Blue')]})[0][0][0])
    for shots in [[dict(move='hug')],[dict(performance='hug',frames=192)],
                  [dict(move='../scripts/scene/movement')],[dict(move='wave',strength='big')],
                  [dict(move='victory',strength='big')]*3,[dict(move='realize',end_face='missing')]]:
        try:
            plan({'shots':shots})
        except ValueError:
            continue
        raise AssertionError(shots)
    with tempfile.TemporaryDirectory() as td:
        path=Path(td)/'bed.wav'
        ambience(857,path)
        samples=read_pcm(path)
        assert len(samples)==857*SPF
        assert np.all(np.std(samples.reshape(857,-1),axis=1)>10)
    clips=SOUNDS/'box-v2'
    for name,meta in json.loads((clips/'credits.json').read_text())['clips'].items():
        assert hashlib.sha256((clips/name).read_bytes()).hexdigest()==meta['sha256']
        assert len(read_pcm(clips/name))==meta['samples']
    example=ROOT.parent/'references/The-Little-Box-v2.mp4'
    assert hashlib.sha256(example.read_bytes()).hexdigest()=='fa8b3c0149744f8f4d9356e1f1559b7e7bd09aa07fb35d693998276eee4de968'
    print(f'{len(inventory)} entries, endpoint samples, controls, audio and quality example OK')

if __name__=='__main__':
    check()
