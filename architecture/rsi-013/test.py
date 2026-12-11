import json,tempfile,copy,sys
from pathlib import Path
from custody import issue,encode,publish
from traverse import traverse,GENESIS
f=json.loads(Path(sys.argv[1]).read_text());a,b=f['first'],f['second'];c=issue(b'2',b['tip']);records=[a,b,c];tip=c['tip'];tests=[]
def check(n,fn):
    assert fn(),n
    tests.append(n);print('PASS',n,flush=True)
def reject(fn,cls=ValueError):
    try:fn()
    except cls:return True
    return False
with tempfile.TemporaryDirectory() as t:
    root=Path(t)
    for r in records:publish(root,r,r['tip'],r['payload'][1])
    size=sum(len(encode(r)) for r in records)
    check('authentic chain',lambda:traverse(root,tip,tip)==([b'1',b'1.000',b'2'],size))
    check('exact byte budget',lambda:traverse(root,tip,tip,max_bytes=size)[1]==size)
    check('byte ceiling',lambda:reject(lambda:traverse(root,tip,tip,max_bytes=size-1)))
    check('record ceiling',lambda:reject(lambda:traverse(root,tip,tip,max_records=2)))
    check('rollback',lambda:reject(lambda:traverse(root,b['tip'],tip)))
    check('invalid pin',lambda:reject(lambda:traverse(root,'../x',tip)))
    path=root/(b['tip']+'.json');path.unlink()
    check('missing ancestor',lambda:reject(lambda:traverse(root,tip,tip),FileNotFoundError))
    x=copy.deepcopy(b);x['payload'][4]='32';path.write_bytes(encode(x))
    check('corrupted ancestor',lambda:reject(lambda:traverse(root,tip,tip)))
    x=copy.deepcopy(b);x['payload'][1]='../x';path.write_bytes(encode(x))
    check('invalid predecessor',lambda:reject(lambda:traverse(root,tip,tip)))
    x=copy.deepcopy(b);x['payload'][1]=tip;path.write_bytes(encode(x))
    check('forged cycle link',lambda:reject(lambda:traverse(root,tip,tip)))
    path.unlink();path.symlink_to(root/(a['tip']+'.json'))
    check('symlink ancestor',lambda:reject(lambda:traverse(root,tip,tip),OSError))
    path.unlink();path.write_bytes(encode(b)+b' ')
    check('noncanonical ancestor',lambda:reject(lambda:traverse(root,tip,tip)))
    path.write_bytes(encode(b))
    check('original restoration',lambda:traverse(root,tip,tip)[0]==[b'1',b'1.000',b'2'])
receipt={'phase':'RSI-013','passed':len(tests),'tests':tests,'fixture_tip':tip,'serialized_bytes':size,'records':3}
Path(__file__).with_name('receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt)
