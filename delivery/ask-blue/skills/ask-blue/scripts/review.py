"""Decode every frame, flag motion discontinuities, and make a contact sheet."""
import argparse
import json
from pathlib import Path
import cv2 as cv
import numpy as np

def review(movie,folder,step):
    reader=cv.VideoCapture(str(movie))
    fps=reader.get(cv.CAP_PROP_FPS)
    if not reader.isOpened() or abs(fps-30)>.001:
        raise ValueError('Expected a 30 fps movie')
    folder.mkdir(parents=True,exist_ok=False)
    prev=None
    changes=[]
    tiles=[]
    count=0
    def save():
        while len(tiles)<20: tiles.append(np.zeros_like(tiles[0]))
        page=np.vstack([np.hstack(tiles[j:j+5]) for j in range(0,20,5)])
        if not cv.imwrite(str(folder/f'{count:06d}.jpg'),page):
            raise OSError('Cannot write contact sheet')
        tiles.clear()
    while True:
        ok,image=reader.read()
        if not ok:break
        small=cv.resize(image,(198,352),interpolation=cv.INTER_AREA)
        if prev is not None:
            changes.append(round(float(cv.absdiff(prev,small).mean()),4))
        prev=small
        if count%step==0:
            tile=small.copy()
            cv.putText(tile,str(count),(6,22),cv.FONT_HERSHEY_SIMPLEX,.55,(255,255,255),1,cv.LINE_AA)
            tiles.append(tile)
            if len(tiles)==20:save()
        count+=1
    if tiles:save()
    if not count or count!=round(reader.get(cv.CAP_PROP_FRAME_COUNT)):
        raise ValueError('Incomplete decode')
    reader.release()
    limit=4*max(.5,float(np.median(changes)) if changes else 0)
    report=dict(frames=count,fps=fps,holds=[j+1 for j,d in enumerate(changes) if d<.025],
                jumps=[j+1 for j,d in enumerate(changes) if d>limit],differences=changes)
    (folder/'motion.json').write_text(json.dumps(report,indent=1))
    print({k:v for k,v in report.items() if k!='differences'})

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('video',type=Path)
    ap.add_argument('out',type=Path)
    ap.add_argument('--step',type=int,default=6)
    args=ap.parse_args()
    if args.step<1:ap.error('Use a positive frame interval')
    review(args.video,args.out,args.step)
