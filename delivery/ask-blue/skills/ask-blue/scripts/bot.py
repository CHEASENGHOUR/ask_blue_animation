"""Local adapter for tool-enabled bot hosts. Pipe the model's argument JSON to stdin."""
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
from render import ACTIONS, plan

def definition():
    return {'name':'render_ask_blue','description':'Animate up to eight Style C shots with captions. No sound.',
        'parameters':{'type':'object','additionalProperties':False,'required':['shots'],'properties':{
            'shots':{'type':'array','minItems':1,'maxItems':8,'items':{'type':'object',
            'additionalProperties':False,'required':['action','caption'],'properties':{
                'action':{'type':'string','enum':list(ACTIONS)},'caption':{'type':'string','maxLength':70}}}}}}}

def run(data):
    frames=plan(data)
    if len(data['shots'])>8:
        raise ValueError('Maximum eight shots per bot call')
    out=Path('jobs')/(uuid.uuid4().hex+'.mp4')
    subprocess.run([sys.executable,str(Path(__file__).with_name('render.py')),'-',str(out)],
        input=json.dumps(data),text=True,stdout=sys.stderr,check=True,timeout=1800)
    return {'file':str(out),'frames':len(frames),'fps':30,'audio':False}

if __name__=='__main__':
    if sys.argv[1:]==['--schema']:
        print(json.dumps(definition(),indent=2))
    else:
        raw=sys.stdin.read(65537)
        if len(raw)>65536:sys.exit('Oversized request')
        try:print(json.dumps(run(json.loads(raw))))
        except (ValueError,subprocess.SubprocessError) as exc:sys.exit(str(exc))
