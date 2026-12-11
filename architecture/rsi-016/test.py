import tempfile,json,copy
from pathlib import Path
from custody import issue,encode,hashbytes
from succession import reconcile,observe
Z='0'*64
A=issue(b'1',Z);B=issue(b'2',A['tip']);M=issue(b'3',A['tip']);C=issue(b'4',M['tip']);D=issue(b'5',C['tip'])
results=[]
def check(n,x):
    assert x,n
    results.append(n);print('PASS',n)
def rejects(fn):
    try:fn()
    except ValueError:return True
    return False
with tempfile.TemporaryDirectory() as t:
    root=Path(t)
    def put(r): (root/(r['tip']+'.json')).write_bytes(encode(r))
    for r in (A,B,C,D):put(r)
    snap={p.name:p.read_bytes() for p in root.iterdir()};a=observe(root,B['tip'])
    check('detached before',all(x[1]=='detached' for x in a['payload'][3]))
    put(M);b=observe(root,B['tip']);r=reconcile(a,b,a['tip'])
    check('competing after',all(x[1]=='competing' for x in b['payload'][3]))
    check('two reclassifications',len(r['payload'][5])==2)
    check('one new ancestor',r['payload'][4]==[M['tip']])
    check('original bytes preserved',all((root/k).read_bytes()==v for k,v in snap.items()))
    check('highwater preserved',a['payload'][1:3]==b['payload'][1:3])
    check('determinism',reconcile(a,b,a['tip'])==r)
    check('stale pin',rejects(lambda:reconcile(a,b,b['tip'])))
    check('rollback',rejects(lambda:reconcile(b,a,b['tip'])))
    check('no-op',rejects(lambda:reconcile(a,a,a['tip'])))
    bad=copy.deepcopy(b);bad['payload'][4]+=1
    check('tampered inventory',rejects(lambda:reconcile(a,bad,a['tip'])))
    bad=copy.deepcopy(b);bad['payload'][1]=A['tip'];bad['tip']=hashbytes(encode(bad['payload']))
    check('changed highwater',rejects(lambda:reconcile(a,bad,a['tip'])))
    receipt={'phase':'RSI-016','passed':len(results),'tests':results,'before':a,'after':b,'transition':r}
    Path(__file__).with_name('receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print('TOTAL',len(results),'bytes',a['payload'][4],b['payload'][4], 'tip',r['tip'])
