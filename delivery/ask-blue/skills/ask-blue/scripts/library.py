"""Read the installed Ask Blue movement cards. No user-specified file paths."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'library'

def entries():
    return {f.stem: f for group in ('moves', 'sequences')
            for f in sorted((ROOT / group).glob('*.json'))}

def card(name):
    file = entries().get(name) if isinstance(name, str) else None
    if not file:
        raise ValueError('Unknown library move')
    data = json.loads(file.read_text(encoding='utf8'))
    if data['name'] != name or data['fps'] != 30:
        raise ValueError(f'Invalid movement card for {name}')
    return data

def resolve(request):
    """Create an ordinary renderer shot from a move and optional shot controls."""
    data = card(request['move'])
    shot = data['shot']
    extra = set(request) - {'move', 'caption', 'set', 'camera', 'light', 'shutter', 'frames'}
    if 'walk' in shot:
        actor = request.get('actor', 'Red')
        if actor not in ('Blue', 'Red'):
            raise ValueError('Choose Blue or Red')
        extra -= {'actor', 'origin'}
        shot = {actor: dict(shot, origin=request.get('origin', shot['origin']))}
        shot['set'] = 'sky'
        shot['camera'] = [0, -11, 3.4, 0, 0, 1.94, .91 if data['loop'] or data['category']=='sequence' else 1.25]
    if data['category'] == 'reaction':
        extra -= {'strength', 'end_face'}
        if data['name'] == 'excited_bounce':
            extra.discard('loops')
    if extra:
        raise ValueError('Unsupported move controls: ' + ', '.join(sorted(extra)))
    shot.update({k: v for k, v in request.items() if k not in ('move', 'origin', 'actor')})
    if 'loops' in shot:
        if type(shot['loops']) is not int or shot['loops'] < 1:
            raise ValueError('Use a positive integer for loops')
        shot.setdefault('frames', 28 + 8 * shot['loops'])
    shot.setdefault('frames', data['frames'])
    return shot

def show():
    for name in entries():
        c = card(name)
        repeat = 'yes' if c['loop'] else 'no'
        print(f"{name:20} {c['frames']:3}f  {c['frames']/30:4.2f}s  "
              f"loop {repeat:3}  {c['start_pose']} -> {c['end_pose']}")

if __name__ == '__main__':
    show()

def ambience(frames, path):
    """Stream the quiet recorded bed, overlapping its ends for long takes."""
    import wave
    import numpy as np
    from strength import SOUNDS, SPF
    with wave.open(str(SOUNDS/'box-v2/night_city.wav'), 'rb') as src:
        samples = np.frombuffer(src.readframes(src.getnframes()), '<i2')
    overlap = 12 * SPF
    u = np.linspace(0, np.pi/2, overlap)
    seam = np.rint(samples[-overlap:]*np.cos(u) + samples[:overlap]*np.sin(u)).astype('<i2')
    loop = np.concatenate([seam, samples[overlap:-overlap]])
    with wave.open(str(path), 'wb') as out:
        out.setparams((1, 2, 48000, 0, 'NONE', 'NONE'))
        remaining = frames * SPF
        chunk = samples[:-overlap]
        while remaining > 0:
            out.writeframesraw(chunk[:remaining].tobytes())
            remaining -= len(chunk)
            chunk = loop
