from custody import encode,hashbytes,pin
from classify import classify

def reconcile(before,after,expected):
    pin(expected)
    for r in (before,after):
        if set(r)!={'payload','tip'} or hashbytes(encode(r['payload']))!=r['tip']: raise ValueError('inventory commitment')
        if len(r['payload'])!=5 or r['payload'][0]!='RSI-015/v1': raise ValueError('version')
    a,b=before['payload'],after['payload']
    if before['tip']!=expected or a[1:3]!=b[1:3]: raise ValueError('retained boundary')
    old={x[0]:x[1:] for x in a[3]};new={x[0]:x[1:] for x in b[3]}
    if not old.keys()<=new.keys() or b[4]<a[4]: raise ValueError('nonextension')
    if not new.keys()-old.keys(): raise ValueError('no new observations')
    changes=[[k,old[k],new[k]] for k in sorted(old) if old[k]!=new[k]]
    payload=['RSI-016/v1',expected,after['tip'],a[1],sorted(new.keys()-old.keys()),changes]
    return {'payload':payload,'tip':hashbytes(encode(payload))}

def observe(root,retained):
    return classify(root,retained)
