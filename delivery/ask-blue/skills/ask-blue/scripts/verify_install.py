"""Offline self-test for either the skill directory or the full distribution."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np

from library import ROOT, entries
from strength import SPF

SCRIPTS = Path(__file__).resolve().parent


def check_video(movie, count, width):
    streams = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-of', 'json', movie
    ]))['streams']
    v, a = streams
    assert (v['codec_name'], v['width'], v['height'], v['avg_frame_rate'],
            int(v['nb_read_frames'])) == ('h264', width, width*16//9, '30/1', count)
    assert a['codec_name'] == 'aac' and a['sample_rate'] == '48000'
    assert abs(float(a['duration']) - count/30) < .001
    audio = subprocess.check_output([
        'ffmpeg', '-v', 'error', '-xerror', '-i', movie, '-map', '0:a', '-ac', '1',
        '-f', 'f32le', '-'
    ])
    samples = np.frombuffer(audio, '<f4')[:count*SPF].reshape(count, SPF)
    assert np.all(np.std(samples, axis=1) > .0001), 'Unexpected silence'
    print(f'{movie.name} OK ({count} frames, 30 fps, AAC)', flush=True)


def verify(render):
    if not __debug__:
        raise RuntimeError('Run tests without Python optimization flags')
    for tool in ('g++', 'ffmpeg', 'ffprobe'):
        if not shutil.which(tool):
            raise RuntimeError(f'Missing {tool}')
    for test in ('library', 'director', 'locomotion', 'approved_poses', 'fast_reaction', 'strength'):
        subprocess.run([sys.executable, SCRIPTS/f'test_{test}.py'], check=True)
    refs = ROOT.parent/'references'
    timing = json.loads((refs/'box-v2-timing.json').read_text())
    assert (timing['frames'], timing['fps'], timing['contact']) == (384, 30, [292, 293])
    check_video(refs/'The-Little-Box-v2.mp4', 384, 1080)
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        renderer = [sys.executable, SCRIPTS/'render.py', '-']
        shots = [{'move': name} for name in entries()]
        subprocess.run([*renderer, '--check'], cwd=folder, check=True, text=True,
                       input=json.dumps({'shots': shots}))
        if render:
            movie = folder/'check.mp4'
            shot = dict(move='surprise_small', strength='small', end_face='curious')
            subprocess.run([*renderer, movie, '--draft'], cwd=folder, check=True,
                           input=json.dumps({'shots':[shot]}), text=True)
            check_video(movie, 44, 540)
    print('Ask Blue installation verified.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--render', action='store_true', help='Compile and encode a temporary test shot')
    verify(parser.parse_args().render)
