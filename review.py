"""Create a new local review branch without switching the user's working tree."""
import argparse, os, re, subprocess, tempfile
from pathlib import Path
import engine

def branch(uid,repo=engine.ROOT):
    if not re.fullmatch('[a-f0-9]{12}',uid): raise ValueError('Use the 12-character run ID')
    patch=engine.review(uid)
    name='review/evolution-'+uid
    with tempfile.TemporaryDirectory() as tmp:
        def git(*args,data=None):
            return subprocess.run(['git',*args],cwd=repo,input=data,text=True,stdout=subprocess.PIPE,
                env={**os.environ,'GIT_INDEX_FILE':str(Path(tmp)/'index')},check=True).stdout.strip()
        parent=git('rev-parse','HEAD')
        git('read-tree',parent)
        git('apply','--cached','--check','-',data=patch)
        git('apply','--cached','-',data=patch)
        tree=git('write-tree')
        commit=git('commit-tree',tree,'-p',parent,'-m','Review Evolution Lab run '+uid)
        git('branch',name,commit)
    return name

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('run')
    p.add_argument('--branch',action='store_true',help='Create a new local review branch')
    a=p.parse_args()
    print(branch(a.run) if a.branch else engine.review(a.run))
