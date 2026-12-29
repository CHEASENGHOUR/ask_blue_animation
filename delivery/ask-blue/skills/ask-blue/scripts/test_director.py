import json
from pathlib import Path
import unittest
import numpy as np
from director import Scene,track
from render import plan

class TestScenes(unittest.TestCase):
    def test_new(self):
        # No preset name, no captured time sequence.
        s=Scene(dict(frames=31,Blue=dict(root=[[0,0,0,0],[30,.5,0,0]],
                                         leftFoot=[-1,-.1,.13],jaw=.55),
                     props=[dict(shape='orb',size=[.2]*3,at=[[0,0,0,0],[30,1,0,0]],
                                 arc=dict(start=0,end=30,gravity=8))]))
        a,m,c=s.sample(15)
        np.testing.assert_allclose(c[22:25],[.5,0,1])
        np.testing.assert_allclose(m[54,:,3],[-1,-.1,.13],atol=1e-5)
        self.assertEqual(a['actors'],{'B':[0,0,0]})
    def test_transfer(self):
        skill=Path(__file__).resolve().parent.parent
        if skill.parent.name!='skills':
            self.skipTest('Full portable package example')
        source=skill.parent.parent/'examples/catch.json'
        if not source.exists():self.skipTest('Full portable package example')
        s=Scene(json.loads(source.read_text())['shots'][0])
        for t in range(s.frames):
            a,m,c=s.sample(t)
            self.assertTrue(np.isfinite(m).all())
            if t<=35 or t>=56:
                dx,j=(.055,101) if t<=35 else (-.055,118)
                np.testing.assert_allclose(c[22:25]-m[j,:,3],[dx,0,.225],atol=1e-6)
            if t<=22 or t>=94:
                np.testing.assert_allclose(c[1:4]-m[37 if t<=22 else 0,:,3],[0,0,.699],atol=1e-6)
    def test_compatibility(self):
        self.assertEqual(len(plan(dict(shots=[dict(action='offer'),dict(action='handoff')]))),170)
    def test_bad_input(self):
        for scene in [dict(frames=0),dict(frames=2,Red=dict(rightHand=[20,20,20])),
                      dict(frames=2,Blue=dict(unknown=1)),dict(frames=1,Pip={}),
                      dict(frames=1,props=[dict(shape='orb',at=[0,0,0],size=[1,0,1])])]:
            with self.assertRaises(ValueError):Scene(scene)
        with self.assertRaises(ValueError):track([[2,1],[2,1]],1)

if __name__=='__main__':unittest.main()
