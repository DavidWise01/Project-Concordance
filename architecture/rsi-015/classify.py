import os,json,re,stat
from custody import pin,verify,encode,hashbytes
GENESIS='0'*64

def classify(root,retained,max_entries=1024,max_bytes=16777216):
    pin(retained)
    if retained==GENESIS or not 1<=max_entries<=1024 or not 1<=max_bytes<=16777216: raise ValueError('budget or pin')
    records={};total=0
    d=os.open(root,os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW)
    try:
        with os.scandir(d) as entries:
            names=[]
            for entry in entries:
                if len(names)>=max_entries: raise ValueError('entry capacity')
                names.append(entry.name)
        for name in sorted(names):
            if not re.fullmatch('[0-9a-f]{64}\\.json',name): raise ValueError('unexpected entry')
            tip=name[:-5];limit=min(1048576,max_bytes-total)
            fd=os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=d)
            with os.fdopen(fd,'rb') as f:
                if not stat.S_ISREG(os.fstat(f.fileno()).st_mode): raise ValueError('file type')
                data=f.read(limit+1)
            if len(data)>limit: raise ValueError('byte capacity')
            total+=len(data);r=json.loads(data)
            if encode(r)!=data: raise ValueError('noncanonical receipt')
            if not isinstance(r,dict) or not isinstance(r.get('payload'),list) or len(r['payload'])!=6: raise ValueError('schema')
            prev=r['payload'][1];verify(r,tip,prev)
            records[tip]=prev
        chain=[];seen=set();tip=retained
        while tip!=GENESIS:
            if tip in seen or tip not in records: raise ValueError('missing or repeated ancestor')
            seen.add(tip);chain.append(tip);tip=records[tip]
        groups=[]
        for start in sorted(set(records)-seen):
            cur=start;visited=set();depth=0
            while cur not in seen and cur!=GENESIS and cur in records:
                if cur in visited: raise ValueError('orphan cycle')
                visited.add(cur);depth+=1;cur=records[cur]
            kind=('continuation' if cur==retained else 'competing') if cur in seen else ('alternate_genesis' if cur==GENESIS else 'detached')
            groups.append([start,kind,cur,depth])
        payload=['RSI-015/v1',retained,list(reversed(chain)),groups,total]
        return {'payload':payload,'tip':hashbytes(encode(payload))}
    finally: os.close(d)
