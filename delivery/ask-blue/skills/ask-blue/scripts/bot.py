"""Local adapter for tool-enabled bot hosts. Pipe the model's argument JSON to stdin."""
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
from render import ACTIONS, plan
from library import entries

def definition():
    return {
        'name':'render_ask_blue',
        'description':('Render Style C animation with named moves or original tracking. Author new motion using the directing guide. '
                       'Send shots with frames and rig tracks, or use an optional preset.'),
        'parameters':{
            'type':'object','additionalProperties':False,'required':['shots'],
            'properties':{'shots':{'type':'array','minItems':1,'maxItems':8,'items':{
                'type':'object','additionalProperties':False,
                'properties':{
                    'move':{'type':'string','enum':list(entries())},
                    'actor':{'type':'string','enum':['Red','Blue']},
                    'origin':{'type':'array'},
                    'strength':{'type':'string','enum':['small','medium','big']},
                    'end_face':{'type':'string','enum':['curious','worried','nervous','annoyed','happy','neutral']},
                    'loops':{'type':'integer','minimum':1,'maximum':109},
                    'action':{'type':'string','enum':list(ACTIONS)},
                    'caption':{'type':'string','maxLength':70},
                    'frames':{'type':'integer','minimum':1,'maximum':900},
                    'pose':{'type':'integer','minimum':717,'maximum':886},
                    'set':{'type':'string','enum':['sky','lift','city','fair','theatre']},
                    'shutter':{'type':'number','minimum':0,'maximum':.5},
                    'camera':{'type':'array'},'light':{'type':'array'},
                    'Blue':{'type':'object'},'Red':{'type':'object'},'Pip':{'type':'object'},
                    'props':{'type':'array','items':{'type':'object'}}
                }
            }}}
        }
    }

def run(data):
    if not isinstance(data,dict) or not isinstance(data.get('shots'),list) or len(data['shots'])>8:
        raise ValueError('Supply 1–8 shots')
    for shot in data['shots']:
        if isinstance(shot,dict) and 'props' in shot and (not isinstance(shot['props'],list) or len(shot['props'])>48):
            raise ValueError('Up to 48 props per bot shot')
    frames=plan(data)
    if len(frames)>900:raise ValueError('Up to 900 frames per bot job')
    out=Path('jobs')/(uuid.uuid4().hex+'.mp4')
    subprocess.run([sys.executable,str(Path(__file__).with_name('render.py')),'-',str(out)],
        input=json.dumps(data),text=True,stdout=sys.stderr,check=True,timeout=1800)
    return {'file':str(out),'frames':len(frames),'fps':30,'audio':True}

if __name__=='__main__':
    if sys.argv[1:]==['--schema']:
        print(json.dumps(definition(),indent=2))
    else:
        raw=sys.stdin.read(65537)
        if len(raw)>65536:sys.exit('Oversized request')
        try:print(json.dumps(run(json.loads(raw))))
        except (TypeError,ValueError,subprocess.SubprocessError) as exc:sys.exit(str(exc))
