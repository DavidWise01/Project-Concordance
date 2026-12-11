import json,re
LIMIT=2**53-1

def number(s):
    m=re.fullmatch(r'(-?)(\d+)(?:\.(\d+))?(?:[eE]([+-]?\d+))?',s)
    sign,whole,frac,exp=m.groups(); frac=frac or ''
    digits=(whole+frac).lstrip('0')
    if not digits: return 0
    if exp and len(exp.lstrip('+-').lstrip('0'))>5: raise ValueError('exponent')
    shift=int(exp or '0')-len(frac)
    if shift<0:
        n=-shift
        if n>len(digits) or digits[-n:]!='0'*n: raise ValueError('fraction')
        digits=digits[:-n]
    elif len(digits)+shift>16: raise ValueError('range')
    else: digits+='0'*shift
    if len(digits)>16: raise ValueError('range')
    v=int(digits or '0')
    if v>LIMIT: raise ValueError('range')
    return -v if sign else v

def pairs(items):
    out={}
    for k,v in items:
        if k in out: raise ValueError('duplicate key')
        out[k]=v
    return out

def reject(s): raise ValueError('nonfinite')

def canonical(v,depth=0):
    if depth>32: raise ValueError('depth')
    if v is None or type(v) in (bool,int): return json.dumps(v)
    if isinstance(v,str):
        if any(0xd800<=ord(c)<=0xdfff for c in v): raise ValueError('unicode')
        return json.dumps(v,ensure_ascii=False)
    if isinstance(v,list): return '['+','.join(canonical(x,depth+1) for x in v)+']'
    if isinstance(v,dict):
        if any(not k.isascii() for k in v): raise ValueError('key')
        return '{'+','.join(canonical(k,depth+1)+':'+canonical(v[k],depth+1) for k in sorted(v))+'}'
    raise ValueError('type')

def admit(raw):
    if not isinstance(raw,bytes) or len(raw)>65536: raise ValueError('input capacity')
    try:
        v=json.loads(raw.decode('utf-8','strict'),parse_int=number,parse_float=number,parse_constant=reject,object_pairs_hook=pairs)
        return canonical(v).encode('utf-8')
    except RecursionError as e: raise ValueError('depth') from e
