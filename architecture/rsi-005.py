import hashlib,json,os,sys,tempfile
from pathlib import Path

def encode(x):
    return json.dumps(x,ensure_ascii=False,separators=(',',':')).encode()

def digest(x):
    return hashlib.sha256(encode(x)).hexdigest()

def verify(s,pin):
    if not isinstance(pin,str) or len(pin)!=64: raise ValueError('missing checkpoint')
    if s.get('version')!='RSI-004/v1' or s.get('tip')!=pin or digest(['RSI-004/v1',s['events'],s['history']])!=pin: raise ValueError('checkpoint mismatch')
    return s

def restore(root,pin):
    return verify(json.loads((Path(root)/(pin+'.json')).read_bytes()),pin)

def publish(root,state,parent_pin,cut=None):
    root=Path(root); parent=restore(root,parent_pin); pin=state['tip']; verify(state,pin)
    if len(state['events'])<=len(parent['events']) or state['events'][:len(parent['events'])]!=parent['events'] or state['history'][:len(parent['history'])]!=parent['history']: raise ValueError('not append-only')
    target=root/(pin+'.json')
    if target.exists(): raise ValueError('already exists')
    fd,tmp=tempfile.mkstemp(dir=root,prefix='.staged-')
    def stop(name):
        if cut==name: os._exit(73)
    stop('before_write')
    with os.fdopen(fd,'wb') as f:
        raw=encode(state); f.write(raw[:len(raw)//2]); f.flush(); stop('partial_write')
        f.write(raw[len(raw)//2:]); f.flush(); stop('before_fsync'); os.fsync(f.fileno()); stop('after_fsync')
    os.link(tmp,target); stop('after_link'); os.unlink(tmp); stop('after_unlink')
    d=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
    try: os.fsync(d)
    finally: os.close(d)
    stop('after_dirsync')
    return pin

if __name__=='__main__':
    publish(sys.argv[1],json.loads(Path(sys.argv[2]).read_bytes()),sys.argv[3],sys.argv[4] if len(sys.argv)>4 else None)
