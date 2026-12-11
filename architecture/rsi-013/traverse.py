import json,os,stat
from custody import pin,verify,encode
GENESIS='0'*64

def traverse(root,tip,retained,max_records=1024,max_bytes=16*1024*1024):
    pin(tip);pin(retained)
    if tip!=retained or tip==GENESIS: raise ValueError('highwater mismatch')
    if not 1<=max_records<=1024 or not 1<=max_bytes<=16*1024*1024: raise ValueError('budget')
    seen=set();out=[];total=0
    d=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        while tip!=GENESIS:
            pin(tip)
            if tip in seen: raise ValueError('cycle')
            if len(out)>=max_records: raise ValueError('record capacity')
            limit=min(1048576,max_bytes-total)
            fd=os.open(tip+'.json',os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=d)
            with os.fdopen(fd,'rb') as f:
                if not stat.S_ISREG(os.fstat(f.fileno()).st_mode): raise ValueError('file type')
                data=f.read(limit+1)
            if len(data)>limit: raise ValueError('byte capacity')
            total+=len(data)
            r=json.loads(data)
            if encode(r)!=data: raise ValueError('noncanonical receipt')
            if not isinstance(r,dict) or not isinstance(r.get('payload'),list) or len(r['payload'])!=6: raise ValueError('schema')
            prev=r['payload'][1];pin(prev)
            raw=verify(r,tip,prev)
            seen.add(tip);out.append(raw);tip=prev
        return list(reversed(out)),total
    finally: os.close(d)
