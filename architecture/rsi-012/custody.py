import hashlib,json,os,re,tempfile
from pathlib import Path
from raw import admit

def hashbytes(b): return hashlib.sha256(b).hexdigest()
def encode(v): return json.dumps(v,separators=(',',':'),ensure_ascii=True).encode()
def pin(v):
    if not isinstance(v,str) or not re.fullmatch('[0-9a-f]{64}',v): raise ValueError('pin')
def issue(raw,previous):
    pin(previous)
    canon=admit(raw)
    payload=['RSI-011/v1',previous,hashbytes(raw),hashbytes(canon),raw.hex(),canon.hex()]
    return {'payload':payload,'tip':hashbytes(encode(payload))}
def verify(r,expected,previous):
    pin(expected);pin(previous)
    if not isinstance(r,dict) or set(r)!={'payload','tip'}: raise ValueError('schema')
    p=r['payload']
    if not isinstance(p,list) or len(p)!=6 or p[0]!='RSI-011/v1' or p[1]!=previous: raise ValueError('predecessor')
    if not isinstance(p[4],str) or len(p[4])>131072: raise ValueError('raw capacity')
    raw=bytes.fromhex(p[4]);actual=issue(raw,previous)
    if actual!=r or actual['tip']!=expected: raise ValueError('receipt mismatch')
    return raw

def restore(root,expected,previous):
    pin(expected)
    with (Path(root)/(expected+'.json')).open('rb') as f: data=f.read(1048577)
    if len(data)>1048576: raise ValueError('receipt capacity')
    r=json.loads(data)
    if encode(r)!=data: raise ValueError('noncanonical receipt')
    return verify(r,expected,previous)

def publish(root,r,expected,previous,cut=False):
    verify(r,expected,previous);root=Path(root)
    fd,tmp=tempfile.mkstemp(dir=root)
    try:
        with os.fdopen(fd,'wb') as f:
            f.write(encode(r));f.flush();os.fsync(f.fileno())
        if cut: raise InterruptedError('before publication')
        os.link(tmp,root/(expected+'.json'))
        d=os.open(root,os.O_RDONLY|os.O_DIRECTORY)
        try: os.fsync(d)
        finally: os.close(d)
    finally: os.unlink(tmp)
    return expected
