import copy,tempfile,json
from pathlib import Path
from custody import issue,verify,publish,restore,hashbytes,encode
P='0'*64
A=issue(b'1',P); B=issue(b'1.000',A['tip'])
results=[]
def check(name,fn):
    assert fn(),name
    results.append(name);print('PASS',name)
def rejects(fn,cls=ValueError):
    try:fn()
    except cls:return True
    return False
def mutate(i,v):
    r=copy.deepcopy(A);r['payload'][i]=v;return r
check('original bytes',lambda:verify(A,A['tip'],P)==b'1')
check('equivalent meaning distinct raw',lambda:A['payload'][3]==B['payload'][3] and A['payload'][2]!=B['payload'][2])
check('raw hash substitution',lambda:rejects(lambda:verify(mutate(2,'0'*64),A['tip'],P)))
check('canonical hash substitution',lambda:rejects(lambda:verify(mutate(3,'0'*64),A['tip'],P)))
check('equivalent raw substitution',lambda:rejects(lambda:verify(mutate(4,b'1.0'.hex()),A['tip'],P)))
check('canonical byte substitution',lambda:rejects(lambda:verify(mutate(5,'32'),A['tip'],P)))
check('predecessor substitution',lambda:rejects(lambda:verify(A,A['tip'],'f'*64)))
check('reissued equivalent under old pin',lambda:rejects(lambda:verify(issue(b'1.0',P),A['tip'],P)))
check('missing original',lambda:rejects(lambda:verify(mutate(4,''),A['tip'],P)))
check('invalid pin',lambda:rejects(lambda:verify(A,'../x',P)))
with tempfile.TemporaryDirectory() as t:
    root=Path(t);publish(root,A,A['tip'],P)
    check('filesystem restoration',lambda:restore(root,A['tip'],P)==b'1')
    check('interrupted publication',lambda:rejects(lambda:publish(root,B,B['tip'],A['tip'],True),InterruptedError))
    check('predecessor retained',lambda:restore(root,A['tip'],P)==b'1' and not (root/(B['tip']+'.json')).exists())
    publish(root,B,B['tip'],A['tip'])
    check('successor restored',lambda:restore(root,B['tip'],A['tip'])==b'1.000')
    check('duplicate publication',lambda:rejects(lambda:publish(root,B,B['tip'],A['tip']),FileExistsError))
    check('missing receipt',lambda:rejects(lambda:restore(root,'f'*64,P),FileNotFoundError))
    (root/(B['tip']+'.json')).write_bytes(encode(B)+b' ')
    check('noncanonical stored bytes',lambda:rejects(lambda:restore(root,B['tip'],A['tip'])))
print('TOTAL',len(results))
Path(__file__).with_name('receipt.json').write_text(json.dumps({'phase':'RSI-011','passed':len(results),'tests':results,'first':A,'second':B},indent=2)+'\n')
