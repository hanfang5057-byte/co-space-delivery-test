import subprocess as sp, tempfile, os, json, pathlib
cli=os.path.abspath('scripts/agent/delivery-cli.mts')
with tempfile.TemporaryDirectory() as r:
 def run(*args,env=None,fail=False):
  p=sp.run(args,cwd=r,env=env,capture_output=True,text=True)
  assert (p.returncode!=0)==fail, p.stderr
  return p.stdout
 def git(*args):return run('git',*args)
 git('init','-q','--bare','remote.git')
 git('init','-q')
 git('remote','add','origin',r+'/remote.git')
 f=pathlib.Path(r)/'gh'
 f.write_text("""#!/usr/bin/env python3
import json,sys,os
p=sys.argv[-1].split('repos/example/project/')[1]
if p.startswith('contents/'):v={'sha':('b' if os.getenv('DRIFT') and p.endswith('main') else 'a')*40}
elif p.startswith('issues?'):v=[[{'number':9,'body':'Priority: p1','labels':[{'name':'agent:ready'},{'name':'risk:normal'}],'assignees':[],'updated_at':'2026-12-16T00:00:00Z'}]]
elif p.startswith('pulls?'):v=[[]]
else:raise ValueError(p)
print(json.dumps(v))
""")
 f.chmod(0o755)
 def invoke(action,try_n=0,ident='',fail=False,**extra):
  env=dict(PATH=r+':'+os.environ['PATH'],HOME=r,GITHUB_REPOSITORY='example/project',GITHUB_ACTIONS='true',GITHUB_REF='refs/heads/dev',GITHUB_EVENT_NAME='workflow_dispatch',GITHUB_ACTOR='alice',DELIVERY_TASK=ident,DELIVERY_ATTEMPT=str(try_n),DELIVERY_REQUEST=action+str(try_n),DELIVERY_ACTION=action)
  env.update(extra)
  return run('node',cli,'apply',env=env,fail=fail)
 assert 'Waiting' in invoke('reconcile')
 invoke('adopt',fail=True,DRIFT='1')
 assert not git('ls-remote','origin')
 task=json.loads(invoke('adopt'))['tasks'][0]
 assert task['kind']=='develop'
 key=task['id']
 claim=json.loads(invoke('claim',0,key))
 assert claim['tasks'][0]['attempt']==1 and not claim['available']
 assert json.loads(invoke('claim',0,key))==claim
 assert json.loads(invoke('adopt'))==claim
 invoke('heartbeat',1,key)
 invoke('release',1,key)
 invoke('claim',1,key)
 invoke('release',1,key,fail=True,DELIVERY_REQUEST='late')
 assert json.loads(invoke('reconcile'))['tasks'][0]['attempt']==2
 print('isolated git and simulated GitHub: pre-adoption freeze, drift rejection, adoption, duplicate claim, re-adoption, heartbeat, release, reclaim and stale write passed')
