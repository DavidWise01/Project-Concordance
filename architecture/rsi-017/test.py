import tempfile,copy,json
from pathlib import Path
from custody import issue,encode,hashbytes
from classify import classify
from derive import derive
from succession import reconcile
Z='0'*64
A=issue(b'1',Z); B=issue(b'2',A['tip']); M=issue(b'3',A['tip']); C=issue(b'4',M['tip']); D=issue(b'5',C['tip'])
results=[]
def check(name,ok):
    assert ok,name
    results.append(name);print('PASS',name)
def reject(fn):
    try:fn()
    except ValueError:return True
    return False
with tempfile.TemporaryDirectory() as t:
    p=Path(t)/'before';q=Path(t)/'after';p.mkdir();q.mkdir()
    for root,rs in [(p,[A,B,C,D]),(q,[A,B,C,D,M])]:
        for r in rs:(root/(r['tip']+'.json')).write_bytes(encode(r))
    a=classify(p,B['tip']);b=classify(q,B['tip'])
    def run(x=a,y=b,pin=a['tip']):return derive(p,q,B['tip'],x,y,pin)
    r=run();check('authentic',r==reconcile(a,b,a['tip']))
    for name,mutate in [('category',lambda x:x[3][0].__setitem__(1,'detached')),('depth',lambda x:x[3][0].__setitem__(3,99)),('terminal',lambda x:x[3][0].__setitem__(2,'f'*64)),('bytes',lambda x:x.__setitem__(4,x[4]+1)),('omission',lambda x:x[3].pop()),('duplicate',lambda x:x[3].append(x[3][0])),('order',lambda x:x[3].reverse())]:
        f=copy.deepcopy(b);mutate(f['payload']);f['tip']=hashbytes(encode(f['payload']));check(name,reject(lambda:run(y=f)))
    f=copy.deepcopy(a);f['payload'][4]+=1;f['tip']=hashbytes(encode(f['payload']));check('forged predecessor',reject(lambda:run(x=f,pin=f['tip'])))
    check('stale pin',reject(lambda:run(pin=b['tip'])))
    check('determinism',run()==r)
    check('nonmutation',all((p/(x['tip']+'.json')).read_bytes()==encode(x) for x in [A,B,C,D]) and all((q/(x['tip']+'.json')).read_bytes()==encode(x) for x in [A,B,C,D,M]))
Path(__file__).with_name('receipt.json').write_text(json.dumps({'phase':'RSI-017','passed':len(results),'tests':results,'transition':r},indent=2)+'\n')
