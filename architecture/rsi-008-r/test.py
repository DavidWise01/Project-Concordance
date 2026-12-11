import json,hashlib,subprocess
from pathlib import Path
from canonical import canonical
root=Path(__file__).parent
fixtures=[('integer','1','1'),('decimal','1.0','1'),('exponent','1e0','1'),('negative zero','-0.0','0'),('safe max','9007199254740991','9007199254740991'),('safe min','-9007199254740991','-9007199254740991'),('unsafe','9007199254740992',None),('fraction','0.5',None),('overflow','1e999',None),('keys','{"z":1,"a":2}','{"a":2,"z":1}'),('numeric keys','{"2":2,"10":10}','{"10":10,"2":2}'),('unicode','"é😀"','"é😀"'),('lone surrogate','"\\ud800"',None),('unicode key','{"é":1}',None),('nested','[true,null,{"b":-0.0,"a":1e0}]','[true,null,{"a":1,"b":0}]'),('depth','['*34+'0'+']'*34,None),('control','"\\u0000\\n"','"\\u0000\\n"')]
results=[]
for name,raw,expected in fixtures:
    try: py=canonical(json.loads(raw))
    except ValueError: py=None
    js=json.loads(subprocess.check_output(['node','-e',"const {canonical}=require('./canonical.js');const crypto=require('node:crypto');try{let s=canonical(JSON.parse(process.argv[1]));console.log(JSON.stringify({value:s,hash:crypto.createHash('sha256').update(s).digest('hex')}))}catch(e){console.log('null')}","--",raw],cwd=root,text=True))
    assert py==expected and (js is None if py is None else js=={'value':py,'hash':hashlib.sha256(py.encode()).hexdigest()}),(name,py,js,expected)
    results.append({'name':name,'input':raw,'canonical':py,'sha256':None if js is None else js['hash']})
    print('PASS',name)
(root/'receipt.json').write_text(json.dumps({'phase':'RSI-008-R','passed':len(results),'results':results,'scope':'Restricted canonicalization of parsed JSON only; integral safe numbers, ASCII keys, scalar Unicode, depth 32. Duplicate raw keys and pre-parse rounding not qualified. Not integrated into ledger.'},ensure_ascii=False,indent=2)+'\n')
