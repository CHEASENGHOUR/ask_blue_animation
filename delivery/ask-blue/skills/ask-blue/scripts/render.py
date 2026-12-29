"""Ask Blue portable renderer. Only the local operator chooses files and commands."""
import argparse
from functools import lru_cache
import json
import math
import multiprocessing as mp
import os
from pathlib import Path
import runpy
import shutil
import subprocess as sp
import sys
import tempfile
import textwrap

ROOT = Path(__file__).resolve().parent
FPS = 30
# Inclusive beginning, exclusive end. Preserve contact speed from the baked stage.
ACTIONS = {
    "repair": (0, 32), "listen": (72, 117), "inspect": (178, 230),
    "pip": (230, 306), "smile": (306, 370), "meet": (420, 537),
    "question": (537, 572), "answer": (572, 630), "lift": (630, 677),
    "latch": (677, 717), "offer": (717, 795), "handoff": (795, 887),
    "open": (887, 930), "pedal": (930, 974), "leaving": (974, 1048),
    "present": (1105, 1190), "invite": (1190, 1252), "red": (1252, 1292),
    "replay": (1292, 1340), "realize": (1340, 1379), "regret": (1379, 1448),
    "blue": (1448, 1530), "launch": (1530, 1613), "glide": (1613, 1698),
    "landing": (1698, 1780), "empty": (1780, 1860)
}

def plan(data):
    if not isinstance(data, dict) or set(data) != {'shots'} or not isinstance(data['shots'], list):
        raise ValueError('Expected an object with a shots array')
    if not 1 <= len(data['shots']) <= 100:
        raise ValueError('Supply 1–100 shots')
    from library import resolve
    timeline = []
    big_hits = 0
    for i, shot in enumerate(data['shots'], 1):
        if isinstance(shot, dict):
            if 'move' in shot:
                shot = resolve(shot)
            big_hits += shot.get('strength') == 'big'
            if big_hits > 2:
                raise ValueError('Use at most two BIG reactions in a video')
        if isinstance(shot,dict) and 'frames' in shot:
            from director import scene
            spec=json.dumps(shot,sort_keys=True)
            obj=scene(spec)
            text=shot.get('caption','')
            if not isinstance(text,str) or len(text)>min(70,math.ceil(obj.frames*22/FPS)) or any(not c.isprintable() for c in text):
                raise ValueError(f'Invalid or too long caption in shot {i}')
            timeline.extend(((spec,j),text) for j in range(obj.frames))
            continue
        if not isinstance(shot, dict) or set(shot)-{'action','caption'}:
            raise ValueError(f'Unexpected fields in shot {i}')
        name, text = shot.get('action'), shot.get('caption','')
        if not isinstance(name,str) or name not in ACTIONS:
            raise ValueError(f'Unknown action in shot {i}. See --list')
        a,b = ACTIONS[name]
        if not isinstance(text,str) or len(text)>70 or any(not c.isprintable() for c in text):
            raise ValueError(f'Invalid caption in shot {i}. Use one line up to 70 characters')
        if len(text)>math.ceil((b-a)*22/FPS):
            raise ValueError(f'Shot {i} is too short to read. Split this caption across shots')
        timeline.extend((k,text) for k in range(a,b))
    return timeline

@lru_cache(maxsize=32)
def lettering(text):
    from PIL import Image,ImageDraw,ImageFont
    import numpy as np
    layer = Image.new('RGBA',(1080,210))
    draw = ImageDraw.Draw(layer)
    for size in range(74,35,-2):
        font = ImageFont.truetype(os.environ.get('ASK_BLUE_FONT','/usr/share/fonts/truetype/lato/Lato-Black.ttf'),size)
        lines = textwrap.wrap(text,width=int(1560/size))
        if len(lines)<=2 and max(draw.textlength(line,font) for line in lines)<930:
            break
    else:
        raise ValueError('Split the caption into shorter lines')
    draw.multiline_text((540,105),'\n'.join(lines),font=font,anchor='mm',align='center',
                        fill='white',stroke_width=6,stroke_fill=(10,14,26),spacing=7)
    rgba=np.asarray(layer)
    return rgba[:,:,2::-1],rgba[:,:,3:4].astype('f')/255

def frame(item):
    import cv2 as cv
    k,text=item
    image=stage(k)
    if text.strip():
        color,alpha=lettering(text)
        band=image[1380:1590]
        band[:]=band*(1-alpha)+color*alpha
    if width!=1080:
        image=cv.resize(image,(width,width*16//9),interpolation=cv.INTER_AREA)
    return image.tobytes()

def run():
    global stage,width
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('script',nargs='?',type=Path)
    ap.add_argument('output',nargs='?',type=Path)
    ap.add_argument('--list',action='store_true')
    ap.add_argument('--list-moves',action='store_true')
    ap.add_argument('--silent',action='store_true',help='Explicitly request a silent export')
    ap.add_argument('--check',action='store_true')
    ap.add_argument('--draft',action='store_true',help='Encode 540x960')
    ap.add_argument('--jobs',type=int,choices=range(1,9),default=2)
    ap.add_argument('--audio',type=Path,help='Local, timed PCM WAV soundtrack')
    ap.add_argument('--music',type=Path,help='Timed 16-bit PCM WAV music, cut before big reactions')
    a=ap.parse_args()
    if a.list_moves:
        from library import show
        show()
        return
    if a.silent and (a.audio or a.music):
        ap.error('--silent cannot be combined with a soundtrack')
    if a.list:
        for key,(start,end) in ACTIONS.items():
            print(f'{key:12} {(end-start)/FPS:5.2f}s  {end-start:3} frames')
        return
    if not a.script:ap.error('Supply a JSON script or --list')
    data=sys.stdin.read(65537) if str(a.script)=='-' else a.script.read_text(encoding='utf8')
    if len(data)>65536 and str(a.script)=='-':ap.error('Bot script exceeds 64 KiB')
    script=json.loads(data)
    frames=plan(script)
    print(f'{len(frames)} frames at 30 fps, {len(frames)/FPS:.3f} seconds',flush=True)
    if any(isinstance(k,tuple) for k,_ in frames):
        from director import scene
        for k,_ in frames:
            if isinstance(k,tuple):
                obj=scene(k[0])
                obj.sample(k[1])
                if a.check and obj.shutter and 0<k[1]<obj.frames-1:
                    obj.sample(k[1]-obj.shutter)
                    obj.sample(k[1]+obj.shutter)
    if a.check:return
    if not a.output or a.output.suffix.lower()!='.mp4':ap.error('Supply an output .mp4')
    output=a.output.absolute()
    if output.exists() or output.is_symlink():ap.error('Choose a new output filename')
    if not sys.platform.startswith('linux') or sys.byteorder!='little':ap.error('Use little-endian Linux or WSL2')
    for name in ['g++','ffmpeg','ffprobe']:
        if not shutil.which(name):ap.error(f'Install {name}')
    for text in set(t for k,t in frames if t.strip()):lettering(text)
    audio=['-an']
    if a.audio:
        import wave
        with wave.open(str(a.audio),'rb') as w:
            if abs(w.getnframes()/w.getframerate()-len(frames)/FPS)>1/FPS:
                ap.error('WAV duration must match the timeline within one frame')
        audio=['-i',str(a.audio.resolve()),'-map','0:v','-map','1:a','-c:a','aac','-b:a','192k']
    width=540 if a.draft else 1080
    output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as td:
        from strength import events,soundtrack
        cues=events(frames)
        default_bed = not a.audio and not a.silent
        if default_bed:
            from library import ambience
            a.audio=Path(td)/'ambience.wav'
            ambience(len(frames),a.audio)
        if not a.silent and (cues or a.music or default_bed):
            track=Path(td)/'mix.wav'
            soundtrack(len(frames),cues,track,a.music,a.audio)
            audio=['-i',str(track),'-map','0:v','-map','1:a','-c:a','aac','-b:a','192k']
        lib=Path(td)/'stage.so'
        target=Path(td)/'video.mp4'
        sp.run(['g++','-O3','-std=c++17','-shared','-fPIC','-ffast-math',
                ROOT/'scene/variant.cpp','-o',lib],check=True)
        stage=runpy.run_path(str(ROOT/'stage.py'),init_globals={'library':str(lib)})['render']
        cmd=['ffmpeg','-v','error','-nostdin','-f','rawvideo','-pix_fmt','bgr24',
             '-s',f'{width}x{width*16//9}','-framerate','30','-i','pipe:0',*audio,
             '-c:v','libx264','-threads','3','-pix_fmt','yuv420p','-crf','16','-movflags','+faststart',target]
        with mp.get_context('fork').Pool(a.jobs) as pool, sp.Popen(cmd,stdin=sp.PIPE) as proc:
            for start in range(0,len(frames),a.jobs*2):
                for buf in pool.imap(frame,frames[start:start+a.jobs*2]):
                    proc.stdin.write(buf)
            proc.stdin.close()
            if proc.wait():raise RuntimeError('FFmpeg encoding failed')
        info=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',target]))['streams']
        v=info[0]
        if (int(v['nb_read_frames']),v['width'],v['height'],v['avg_frame_rate'])!=(len(frames),width,width*16//9,'30/1'):
            raise RuntimeError('Unexpected video dimensions, frame count or rate')
        if not a.silent and (a.audio or a.music or cues) and not any(t['codec_type']=='audio' for t in info):raise RuntimeError('Missing audio')
        os.link(target,output)
    print(output)

if __name__=='__main__':
    try:run()
    except (ValueError,OSError) as exc:sys.exit(str(exc))
