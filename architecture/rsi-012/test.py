import json,subprocess,copy
from pathlib import Path
from custody import issue
from chain import chain
f=json.loads(Path('fixture.json').read_text()); a,b=f['first'],f['second']; tip=b['tip']; p='0'*64
c=issue(b'2',tip); alt=issue(b'1.0',a['tip'])
x=copy.deepcopy(b);x['payload'][4]='312e30'
y=copy.deepcopy(b);y['payload'][3]='0'*64
cases=[('original',[a,b],tip,['31','312e303030']),('extension',[a,b,c],c['tip'],['31','312e303030','32']),('missing first',[b],tip,None),('reorder',[b,a],tip,None),('truncate',[a],tip,None),('competing',[a,alt],tip,None),('equivalent substitution',[a,x],tip,None),('canonical substitution',[a,y],tip,None),('wrong pin',[a,b],p,None),('empty',[],tip,None),('duplicate',[a,a,b],tip,None),('missing middle',[a,c],c['tip'],None)]
results=[]
for name,records,pin,want in cases:
    try: py=chain(records,pin)
    except ValueError: py=None
    js=json.loads(subprocess.check_output(['node','-e',"const {chain}=require('./chain.js');const x=JSON.parse(require('fs').readFileSync(0,'utf8'));try{console.log(JSON.stringify(chain(...x)))}catch(e){console.log('null')}"],input=json.dumps([records,pin]).encode()))
    assert py==js==want,(name,py,js,want)
    results.append({'name':name,'restored':py}); print('PASS',name,flush=True)
Path('receipt.json').write_text(json.dumps({'phase':'RSI-012','passed':len(results),'results':results,'retained_tip':tip,'extension_tip':c['tip']},indent=2)+'\n')
