"""Opt-in draft PRs. Only a verified winner can be sent to github.com."""
import base64
import json
import re
import subprocess
import shutil
from urllib.parse import quote
import engine

def github(path, method='GET', body=None):
    if not shutil.which('gh'):
        raise ValueError('Install GitHub CLI, then run gh auth login --hostname github.com')
    cmd=['gh','api','--hostname','github.com','--method',method,path]
    if body is not None: cmd+=['--input','-']
    p=subprocess.run(cmd,input=json.dumps(body) if body is not None else None,
                     capture_output=True,text=True,timeout=40)
    if p.returncode:
        raise ValueError('GitHub request failed. Check gh auth status, repository access, path and existing branches. '+p.stderr[:160])
    return json.loads(p.stdout)

def publish(uid,form):
    s=engine.state(uid)
    run=s['run']
    if not run or run['id']!=uid or not run['hold'] or not run['best']:
        raise ValueError('A verified change is required')
    repo=form['repo'].strip()
    path=form['file'].strip()
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_][A-Za-z0-9._-]*',repo):
        raise ValueError('Enter owner/repository')
    if not re.fullmatch(r'(?:[a-zA-Z0-9_-]+/)*[a-zA-Z0-9_-]+\.py',path):
        raise ValueError('Enter a relative .py path with no hidden directories')
    if form.get('confirm')!=repo+'/'+path: raise ValueError('Type the exact repository and file path to confirm')
    if form.get('trial')!=run['best']: raise ValueError('Reload the current champion')
    root='repos/'+repo
    info=github(root)
    if info['full_name'].lower()!=repo.lower(): raise ValueError('Repository identity changed')
    base=info['default_branch']
    sha=github(root+'/commits/'+quote(base,safe=''))['sha']
    endpoint=root+'/contents/'+path
    original=github(endpoint+'?ref='+sha)
    if original.get('type')!='file' or original.get('encoding')!='base64':
        raise ValueError('Target must be a small existing Python file')
    if base64.b64decode(original['content'])!=s['trials'][0]['src'].encode():
        raise ValueError('Remote source differs from the uploaded baseline. No branch created.')
    branch='evolution/'+uid
    winner=s['trials'][run['best']]['src']
    github(root+'/git/refs','POST',{'ref':'refs/heads/'+branch,'sha':sha})
    try:
        github(endpoint,'PUT',dict(message='Propose Evolution Lab candidate '+uid,branch=branch,
                                   content=base64.b64encode(winner.encode()).decode(),sha=original['sha']))
        pr=github(root+'/pulls','POST',dict(title='Review optimization of '+path,base=base,head=branch,
            draft=True,body='Evolution Lab run '+uid+'. Passed supplied correctness cases. Review source and independently reproduce performance before merging.'))
    except Exception as exc:
        raise ValueError('Branch '+branch+' created. Check GitHub before retrying. '+str(exc)) from exc
    return {'url':pr['html_url']}
