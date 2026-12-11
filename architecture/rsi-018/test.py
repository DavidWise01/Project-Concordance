import random,tempfile,json
from pathlib import Path
from custody import issue,encode
from classify import classify
from mirror import mirror,Z
rng=random.Random(18)
results=[]
for n in range(1,65):
    with tempfile.TemporaryDirectory() as t:
        root=Path(t);rs=[]
        for i in range(n):
            parents=[Z,'f'*64]+[r['tip'] for r in rs]
            r=issue(str(i).encode(),Z if i==0 else rng.choice(parents));rs.append(r)
            (root/(r['tip']+'.json')).write_bytes(encode(r))
        pin=rs[0]['tip'];edges={r['tip']:r['payload'][1] for r in rs}
        total=sum(len(encode(r)) for r in rs)
        assert classify(root,pin)==mirror(edges,pin,total),n
        results.append(n)
print('PASS',len(results),'fixtures',sum(results),'receipt positions')
Path(__file__).with_name('receipt.json').write_text(json.dumps({'phase':'RSI-018','passed':len(results),'receipt_positions':sum(results),'seed':18},indent=2)+'\n')
