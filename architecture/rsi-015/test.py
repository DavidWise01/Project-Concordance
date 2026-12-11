import json,tempfile
from pathlib import Path
from custody import issue,encode
from classify import classify,GENESIS
A=issue(b'1',GENESIS); B=issue(b'2',A['tip']); C=issue(b'3',A['tip']); D=issue(b'4',C['tip']); E=issue(b'5','f'*64); F=issue(b'6',E['tip']); G=issue(b'7',B['tip']); H=issue(b'8',GENESIS)
results=[]
def check(name,condition):
    assert condition,name
    results.append(name);print('PASS',name)
def rejects(fn):
    try: fn()
    except ValueError:return True
    return False
with tempfile.TemporaryDirectory() as t:
    root=Path(t)
    def put(r): (root/(r['tip']+'.json')).write_bytes(encode(r))
    def snap():return {p.name:p.read_bytes() for p in root.iterdir()}
    for r in (H,F,D,B,A,C,G,E):put(r)
    before=snap();v=classify(root,B['tip']);g={x[0]:x[1:] for x in v['payload'][3]}
    check('ancestry',v['payload'][2]==[A['tip'],B['tip']])
    check('competing',g[C['tip']]==['competing',A['tip'],1])
    check('deep competing',g[D['tip']]==['competing',A['tip'],2])
    check('detached',g[E['tip']]==['detached','f'*64,1])
    check('deep detached',g[F['tip']]==['detached','f'*64,2])
    check('continuation',g[G['tip']]==['continuation',B['tip'],1])
    check('alternate genesis',g[H['tip']]==['alternate_genesis',GENESIS,1])
    check('preservation',snap()==before)
    check('determinism',classify(root,B['tip'])==v)
    check('capacity',rejects(lambda:classify(root,B['tip'],max_entries=7)))
    check('bytes',rejects(lambda:classify(root,B['tip'],max_bytes=v['payload'][4]-1)))
    p=root/(C['tip']+'.json');p.write_bytes(encode(C)+b' ')
    check('corruption',rejects(lambda:classify(root,B['tip'])))
    put(C);check('restoration',classify(root,B['tip'])==v and snap()==before)
Path(__file__).with_name('receipt.json').write_text(json.dumps({'phase':'RSI-015','passed':len(results),'tests':results,'inventory':v},indent=2)+'\n')
print(v)
