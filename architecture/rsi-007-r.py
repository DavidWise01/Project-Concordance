import hashlib,json,os,re,tempfile,fcntl
from pathlib import Path

def encode(x): return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()
def digest(x): return hashlib.sha256(encode(x)).hexdigest()
def pincheck(p):
 if not isinstance(p,str) or not re.fullmatch('[0-9a-f]{64}',p): raise ValueError('invalid pin')
def losses(w): return [sum(abs(a-b) for a,b in zip(w,t)) for t in ([25,35,40],[30,30,40],[35,30,35])]
def record(n,prev,w,id):
 p=['RSI-003/v1','Concordance/RSI/v1',n,prev,w,losses(w),id];return {'payload':p,'hash':digest(p)}
def replay(s,pin):
 pincheck(pin)
 if s['version']!='RSI-004/v1' or s['tip']!=pin or digest([s['version'],s['events'],s['history']])!=pin: raise ValueError('checkpoint mismatch')
 h=[record(0,None,[33,33,34],None)]; pending={}; consumed=set()
 if len(s['events'])>4096: raise ValueError('capacity')
 for i,(op,arg,want) in enumerate(s['events']):
  if op=='stage':
   proposal=arg if isinstance(arg,dict) else {}
   id=proposal.get('id'); w=proposal.get('weights');
   if not isinstance(id,str) or not id or len(id.encode('utf-16-le'))//2>128 or id in pending or id in consumed: got='HOLD: proposal identity'
   elif len(pending)>=32 or len(pending)+len(consumed)>=1024: got='HOLD: capacity'
   elif not isinstance(w,list) or len(w)!=3 or any(type(x)!=int or not 10<=x<=50 for x in w) or sum(w)!=100 or not isinstance(proposal.get('previous'),str): got='HOLD: schema'
   else: pending[id]=proposal;got='STAGED'
  elif op=='admit':
   id,allow=arg
   if not isinstance(id,str) or type(allow)!=bool: raise ValueError('approval schema')
   if id not in pending: got='HOLD: unknown proposal'
   else:
    p=pending.pop(id);consumed.add(id); old=h[-1];w=p['weights'];e=losses(w)
    if p.get('identity')!='Concordance/RSI/v1': got='HOLD: identity'
    elif p['previous']!=old['hash']: got='HOLD: continuity'
    elif len(h)>=1024: got='HOLD: capacity'
    elif any(a>b for a,b in zip(e,old['payload'][5])): got='HOLD: regression'
    elif sum(e)>=sum(old['payload'][5]): got='HOLD: improvement'
    elif not allow: got='HOLD: authorization'
    else: h.append(record(len(h),old['hash'],w,id));got='ADMITTED'
  else: raise ValueError('operation')
  if got!=want: raise ValueError(f'event {i}: {want} != {got}')
 if h!=s['history']: raise ValueError('history mismatch')
 return s

def syncdir(p):
 fd=os.open(p,os.O_RDONLY|os.O_DIRECTORY)
 try: os.fsync(fd)
 finally: os.close(fd)
def write(path,data,replace=False):
 fd,tmp=tempfile.mkstemp(dir=path.parent)
 try:
  with os.fdopen(fd,'wb') as f:f.write(data);f.flush();os.fsync(f.fileno())
  if replace: os.replace(tmp,path)
  else: os.link(tmp,path)
  syncdir(path.parent)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
def restore(root,pin):
 pincheck(pin);return replay(json.loads((root/(pin+'.json')).read_bytes()),pin)
def advance(root,witness,expected,state,authorize,cut=False):
 pincheck(expected)
 with open(witness/'lock','a') as lock:
  fcntl.flock(lock,fcntl.LOCK_EX)
  if (witness/'pin').read_text()!=expected:raise ValueError('stale highwater')
  old=restore(root,expected);new=replay(state,state['tip']);n=len(old['events'])
  if len(new['events'])<=n or new['events'][:n]!=old['events'] or new['history'][:len(old['history'])]!=old['history']:raise ValueError('nonextension')
  if authorize(expected,new['tip']) is not True:raise ValueError('fresh authorization required')
  target=root/(new['tip']+'.json')
  if target.exists():restore(root,new['tip'])
  else:write(target,encode(new))
  if cut:raise InterruptedError('before highwater update')
  write(witness/'pin',new['tip'].encode(),True)
  return new['tip']
