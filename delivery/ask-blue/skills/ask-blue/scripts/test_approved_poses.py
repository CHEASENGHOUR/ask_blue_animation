"""Approved T-122 acting tracks. Compare every 1/60 second, including props."""
import hashlib
import numpy as np
from acting import BEATS,build

def digest(name):
    result=hashlib.sha256()
    for k in range(BEATS[name][-1]*2):
        _,pose,props=build(name,k/2)
        for x in (pose,props):
            result.update(np.asarray(x,dtype='<f4').tobytes())
    return result.hexdigest()

LOCKED={
    'lie_down':'a707c1970f0696469b0800adc40430d9b829cd2e8611d24640040ef73d59d48c',
    'sleep_back':'9cc3efc500d2e6412545f2a6443cd561072903259e3482a96466405deaf3a66f',
    'sleep_side':'684a1861e74f3161e3c0f00e95cba49fefaadf3b35da567a52727fb935e9657b',
    'wake_up':'cdff13e735e42c3dab5b5b142e15f90c1140242cf5cb5fc27a1bb3ffc4767c8b',
    'bow':'4e19120ff3fde6eff485928b438a889ff0be6576b5181dfb7ad361e4f3052859',
}

if __name__=='__main__':
    for name,expected in LOCKED.items():
        if digest(name)!=expected:raise SystemExit(f'Approved track changed: {name}')
        print(name,'OK')
