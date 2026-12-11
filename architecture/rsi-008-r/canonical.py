import json
LIMIT=2**53-1
# Restricted domain: safe integral numbers, scalar Unicode, ASCII object keys.
def canonical(v,depth=0):
    if depth>32: raise ValueError('depth')
    if v is None or type(v) is bool: return json.dumps(v)
    if type(v) in (int,float):
        if not (-LIMIT<=v<=LIMIT) or int(v)!=v: raise ValueError('number')
        return str(int(v))
    if isinstance(v,str):
        if any(0xd800<=ord(c)<=0xdfff for c in v): raise ValueError('unicode')
        return json.dumps(v,ensure_ascii=False)
    if isinstance(v,list): return '['+','.join(canonical(x,depth+1) for x in v)+']'
    if isinstance(v,dict):
        if any(not isinstance(k,str) or not k.isascii() for k in v): raise ValueError('key')
        return '{'+','.join(canonical(k,depth+1)+':'+canonical(v[k],depth+1) for k in sorted(v))+'}'
    raise ValueError('type')
