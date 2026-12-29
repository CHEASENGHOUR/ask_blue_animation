"""Timing, pose and contact checks for the 30 Hz reaction library."""
import numpy as np
from acting import build, cloud, Performance
from fast_reaction import MOVES, ends, snap, FACES

def check(name):
    count=ends(name)[-1]
    shot=Performance(dict(performance=name,frames=count))
    faces=[]
    impact=[]
    for k in range(count*2):
        t=k/2
        actors,m,o=build(name,t,True)
        assert np.isfinite(m).all()
        face=next(cue for cue in o.items if cue[0]==6)
        if k%2==0:
            faces.append(face)
            assert bool(shot.shutter_at(t))==snap(name,t)
        if k==0:first=m
        if t<=3 or (name=='double_take' and t<=9):
            assert np.array_equal(m,first)
            assert face==faces[0]
        if name=='double_take':
            if t==17:away=m
            if 17<=t<=30:assert np.array_equal(m[0],away[0])
            if 17<=t<=32:assert np.array_equal(m[1],away[1])
            if t==31:assert not np.array_equal(m[0],away[0])
            if t==33:assert not np.array_equal(m[1],away[1])
        if t==19:landed=m
        for a in actors:
            b=a.base
            assert abs(np.linalg.norm(a.head-a.p)-1.884)<1e-6
            for i,length in [(3,.566),(4,.566),(5,.668),(6,.668)]:
                for off in (0,16):
                    assert abs(np.linalg.norm(m[b+i+off,:,2])-length)<1e-5
            for i in (b+17,b+33):
                assert cloud(m,[i])[:,2].min()>-1e-5
                if name=='excited_bounce':
                    assert abs(cloud(m,[i])[:,2].min())<1e-5
                elif name=='high_five':
                    if i in (17,70) or t<=6:assert np.array_equal(m[i],first[i])
                    if t>=19:assert np.allclose(m[i],landed[i])
                else:
                    if name not in ('surprise_big','scared_jump','hype_jump') or t<=9:
                        assert np.array_equal(m[i],first[i])
                    if t>=19:assert np.array_equal(m[i],landed[i])
            for ids in ([b+3,b+4,b+19,b+20],range(a.glove,a.glove+34)):
                vertices=cloud(m,ids)
                for other in actors:
                    assert np.linalg.norm(vertices-other.head,axis=1).min()>.707
        if name=='high_five':
            v,w=[cloud(m,range(g,g+17)) for g in (135,84)]
            left,right=v[v[:,0].argmax()],w[w[:,0].argmin()]
            assert cloud(m,[19,20])[:,0].max()<0<cloud(m,[40,41])[:,0].min()
            assert any(c[0]==7 for c in o.items)
            if 18<=t<=20:
                # Mirror the renderer's flat pad constraint on the two meshes.
                for g,sign in [(135,1),(84,-1)]:
                    for j in [0,2,4,7,10,13]:
                        pad=cloud(m,[g+j])
                        assert np.count_nonzero(np.minimum(sign*pad[:,0],0)==0)>=10
                if t==18:contact=m
                assert np.array_equal(m,contact)
            else:assert left[0]<right[0]
            if t in (21,22):
                assert np.array_equal(m[[0,1,37,38]],contact[[0,1,37,38]])
            if t in (18,26):impact.append(np.linalg.norm(actors[0].head-actors[1].head))
    if impact:assert impact[1]>impact[0]
    assert min(min(f[2:4]) for f in faces)>.8
    assert np.allclose([f[14] for f in faces[-10:-5]],[.5,1,1,.5,0])
    for face in FACES:
        query=Performance(dict(performance=name,frames=count,end_face=face))
        assert np.array_equal(m,query.sample(count-1)[1])
        assert np.allclose(query.sample(count-1)[2],build(name,count-1,end_face=face)[2])
    if name=='excited_bounce':
        shot=Performance(dict(performance=name,loops=4))
        assert shot.frames==60
        for k in range(16):
            _,pose,cue=shot.sample(14+k/2)
            for start in [22,30,38]:
                _,other,view=shot.sample(start+k/2)
                assert np.array_equal(pose,other) and np.array_equal(cue,view)
            for i in (17,33):
                if k==0:assert abs(pose[i,2,1])<1e-6
                if k==8:assert pose[i,2,1]>.38
        for i in [0,1,17,33,118,135]:
            assert np.allclose(shot.sample(14)[1][i],shot.sample(46)[1][i])
    if name.startswith('surprise'):
        assert np.allclose([faces[j][2:4] for j in (5,16)],[[1.7]*2,[1.4]*2])
    if name=='double_take':
        assert [i for i,f in enumerate(faces) if f[2]!=f[3]]==[28,29]
        assert all(min(f[2:4])>1.6 for f in faces[30:50])
    if name=='hype_jump':assert faces[14][4]==1 and faces[19][4]==0

def body_digest(name):
    """Lock every body transform at both playback rates, excluding facial decals."""
    import hashlib
    result=hashlib.sha256()
    ids=[0,1,*range(3,18),*range(19,34),*range(118,152)]
    for k in range(ends(name)[-1]*2):
        m=build(name,k/2)[1]
        result.update(np.asarray(m[ids],dtype='<f4').tobytes())
    return result.hexdigest()

BODY_LOCKS={
    'surprise_big': 'd530d0241aa3107f7c025d324d0b5203cf81de14f4e0795355414eb6c47c2a87',
    'double_take': '53d738cedfc23557c14ab340957ae6e639e55808404cc0c99549a3c6f9df538e',
    'hype_jump': '3bf24ae438c8ff8f85c85337292cd915c003d610534c346113eef3bb8d68f015',
    'surprise_small': '7d11e23048f590f95a4e57ba4a3891c000bdc1eb53aa2e07298c4dde3cdf1575',
    'scared_jump': '31fc72544ab7b97ec3619c8e3123240f5fba97af37fa2ca53bb4a7482aecb087',
    'realize': '5bc62628ba8dce9b2740fe1d3bef0ad82d35445cb168495e969ea1716ff41695',
    'victory': 'a51824d2741273f3e9e2b3f9b9955f7f1e61979fefe999cb847d65cf29952a2d',
    'laugh_burst': '7a6c885f1474f959f2c7dc9806691eb7c2e09392ad36a4ea7f0ab012d26dcb34',
    'angry_snap': '98dee8b7f61320783fc9f4a55eda261cfb6e9de6eb03bb8a2e717b829aab2c46',
}

if __name__=='__main__':
    for name in MOVES:
        check(name)
        if name in BODY_LOCKS:assert body_digest(name)==BODY_LOCKS[name],name
        print(name,'OK',flush=True)
