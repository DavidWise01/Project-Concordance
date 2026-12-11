import itertools,tempfile,json,math
from pathlib import Path
from collections import Counter
from custody import issue,encode
from classify import classify
from mirror import mirror,Z
n=6
counts=Counter(); depths=Counter(); categories=Counter()
with tempfile.TemporaryDirectory() as t:
    root=Path(t)
    for parents in itertools.product(*(range(-2,i) for i in range(n))):
        rs=[]; eligible=[]
        for i,p in enumerate(parents):
            parent=Z if p==-2 else 'f'*64 if p==-1 else rs[p]['tip']
            r=issue(str(i).encode(),parent); rs.append(r)
            eligible.append(p==-2 or (p>=0 and eligible[p]))
            (root/(r['tip']+'.json')).write_bytes(encode(r))
        edges={r['tip']:r['payload'][1] for r in rs}
        total=sum(len(encode(r)) for r in rs)
        counts['graphs']+=1
        if not any(eligible): counts['no_eligible']+=1
        for r,ok in zip(rs,eligible):
            tip=r['tip']
            if ok:
                a=classify(root,tip); b=mirror(edges,tip,total)
                assert a==b,(parents,tip,a,b)
                counts['parity']+=1; depths[len(a['payload'][2])]+=1
                categories['retained']+=len(a['payload'][2]); categories.update(x[1] for x in a['payload'][3])
            else:
                for fn in (lambda:classify(root,tip),lambda:mirror(edges,tip,total)):
                    try: fn()
                    except ValueError: pass
                    else: raise AssertionError(('detached accepted',parents,tip))
                counts['detached_rejected']+=1
        for r in rs: (root/(r['tip']+'.json')).unlink()
assert counts['graphs']==math.factorial(n+1)
assert counts['parity']+counts['detached_rejected']==n*counts['graphs']
result={'phase':'RSI-020','nodes':n,**counts,'depths':dict(sorted(depths.items())),'categories':dict(categories)}
Path(__file__).with_name('receipt.json').write_text(json.dumps(result,indent=2)+'\n'); print(json.dumps(result))
