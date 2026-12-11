import tempfile,json,os
from pathlib import Path
from custody import issue,encode
from inventory import inventory,GENESIS
a=issue(b'1',GENESIS);b=issue(b'1.000',a['tip']);c=issue(b'2',b['tip']);o=issue(b'3',a['tip']);q=issue(b'4','f'*64)
results=[]
def check(name,fn):
    assert fn(),name
    results.append(name);print('PASS',name)
def reject(fn,cls=ValueError):
    try:fn()
    except cls:return True
    return False
with tempfile.TemporaryDirectory() as t:
    root=Path(t)
    def put(r): (root/(r['tip']+'.json')).write_bytes(encode(r))
    def snap(): return {p.name:p.read_bytes() for p in root.iterdir()}
    for r in (c,o,a,b,q):put(r)
    before=snap();v=inventory(root,c['tip']);size=sum(map(len,before.values()))
    check('ancestral order',lambda:v['payload'][2]==[r['tip'] for r in (a,b,c)])
    check('orphan classification',lambda:v['payload'][3]==sorted([o['tip'],q['tip']]))
    check('orphan preservation',lambda:snap()==before)
    check('deterministic inventory',lambda:inventory(root,c['tip'])==v)
    check('exact byte budget',lambda:inventory(root,c['tip'],max_bytes=size)==v)
    check('byte overflow',lambda:reject(lambda:inventory(root,c['tip'],max_bytes=size-1)))
    check('entry overflow',lambda:reject(lambda:inventory(root,c['tip'],max_entries=4)))
    check('missing retained pin',lambda:reject(lambda:inventory(root,'e'*64)))
    p=root/(b['tip']+'.json');p.unlink()
    check('missing ancestor',lambda:reject(lambda:inventory(root,c['tip'])))
    put(b);p=root/(o['tip']+'.json');p.write_bytes(encode(o)+b' ')
    check('corrupt orphan',lambda:reject(lambda:inventory(root,c['tip'])))
    put(o);p.unlink();p.symlink_to(root/(a['tip']+'.json'))
    check('symlink orphan',lambda:reject(lambda:inventory(root,c['tip']),OSError))
    p.unlink();put(o);p=root/'unknown';p.write_bytes(b'x')
    check('unknown entry',lambda:reject(lambda:inventory(root,c['tip'])))
    p.unlink();check('restored inventory',lambda:inventory(root,c['tip'])==v and snap()==before)
receipt={'phase':'RSI-014','passed':len(results),'tests':results,'inventory':v}
Path(__file__).with_name('receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt))
