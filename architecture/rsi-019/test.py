import tempfile,json,random
from pathlib import Path
from collections import Counter
from custody import issue,encode
from classify import classify
from mirror import mirror,Z
rng=random.Random(19)
count=positions=0; categories=Counter(); depths=Counter()
for n in range(1,65):
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);rs=[];eligible=set()
        for i in range(n):
            parent=Z if i==0 else rs[i-1]['tip'] if i%4==1 else rng.choice([Z,'f'*64]+[r['tip'] for r in rs])
            r=issue(str(i).encode(),parent);rs.append(r)
            if parent==Z or parent in eligible:eligible.add(r['tip'])
            (root/(r['tip']+'.json')).write_bytes(encode(r))
        edges={r['tip']:r['payload'][1] for r in rs};total=sum(len(encode(r)) for r in rs)
        for tip in sorted(eligible):
            a=classify(root,tip);b=mirror(edges,tip,total)
            assert a==b,(n,tip,a,b)
            count+=1;positions+=n;depths[len(a['payload'][2])]+=1
            categories.update(x[1] for x in a['payload'][3])
result={'phase':'RSI-019','seed':19,'inventories':64,'passed':count,'receipt_positions':positions,'categories':dict(categories),'retained_depths':dict(sorted(depths.items()))}
Path(__file__).with_name('receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
