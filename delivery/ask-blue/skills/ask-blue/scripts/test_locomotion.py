"""Root-relative loop and support checks for the fixed camera reel."""
import unittest
import numpy as np
from director import Scene
from locomotion import MOVES,FINITE,gait,sample_pose

class TestMoves(unittest.TestCase):
    def test_loops(self):
        for name in MOVES.keys()-FINITE:
            length=gait(name)[3]
            scene=Scene(dict(frames=length*2,Red=dict(walk=name)))
            poses=np.stack([scene.sample(t)[1] for t in range(2*length)])
            ids=list(range(7))+list(range(17,23))+list(range(33,37))+list(range(118,152))  # Red mesh influences
            if name=='walk_away':
                ids=[i for i in ids if i not in [2,18,34,35,36]]
                self.assertTrue(np.all(poses[:,[2,18,34,35,36],0,3]>14))
            matrices=poses[:,ids].copy()
            matrices[:,:,:,3]-=poses[:,1:2,:,3]
            np.testing.assert_allclose(matrices[length:],matrices[:length],atol=1e-5,err_msg=name)
            for shoe in [17,33]:
                self.assertTrue(np.any(np.all(np.diff(poses[:,shoe],axis=0)==0,axis=(1,2))),name)
            vel=np.diff(poses[:,1,:,3],axis=0)
            np.testing.assert_allclose(vel[:length-1],vel[length:],atol=1e-5)
    def test_transitions(self):
        a=sample_pose(60,'start_walk');b=sample_pose(0,'stop_walk')
        np.testing.assert_allclose(a[0]-b[0],[1.6375,0,0],atol=1e-6)
        for i in (0,1):
            np.testing.assert_allclose(a[7][i][0]-a[0],b[7][i][0]-b[0],atol=1e-6)
        for n,angle in [('turn_left',-90),('turn_right',90),('turn_around',180)]:
            self.assertAlmostEqual(np.degrees(sample_pose(MOVES[n]-1,n)[1]),angle)
        self.assertGreater(sample_pose(0,'walk_backward')[7][0][1][2,1],0)
        self.assertTrue(any(min(x[0][2] for x in sample_pose(t,'run')[7])>.15 for t in range(22)))

if __name__=='__main__':unittest.main()
