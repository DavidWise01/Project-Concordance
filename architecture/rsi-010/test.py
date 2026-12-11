from raw import admit
import hashlib,json
cases=[('integer',b'1',b'1'),('decimal',b'1.000',b'1'),('exponent',b'100e-2',b'1'),('negative zero',b'-0.0',b'0'),('rounded fraction',b'1.00000000000000001',None),('underflow',b'1e-999',None),('unsafe',b'9007199254740992',None),('safe max',b'9007199254740991.0',b'9007199254740991'),('safe min',b'-9007199254740991',b'-9007199254740991'),('duplicate',b'{"a":1,"a":2}',None),('nested duplicate',b'{"x":{"a":1,"a":2}}',None),('escaped duplicate',br'{"a":1,"\u0061":2}',None),('order',b'{"z":1,"a":2}',b'{"a":2,"z":1}'),('nonfinite',b'NaN',None),('surrogate',br'"\ud800"',None),('invalid UTF8',b'"\xff"',None),('depth',b'['*34+b'0'+b']'*34,None),('capacity',b' '*65536+b'0',None),('huge exponent',b'1e999999',None),('nonascii key','{"é":1}'.encode(),None),('zero exponent',b'0e999999',b'0'),('unicode','"é😀"'.encode(),'"é😀"'.encode())]
import subprocess,base64
results=[]
for name,raw,want in cases:
    try: got=admit(raw)
    except ValueError: got=None
    assert got==want,(name,got,want)
    py=None if got is None else {'raw_sha256':hashlib.sha256(raw).hexdigest(),'canonical_sha256':hashlib.sha256(got).hexdigest(),'canonical':got.hex()}
    js=json.loads(subprocess.check_output(['node','-e',"try{console.log(JSON.stringify(require('./raw.js').receipt(Buffer.from(process.argv[1],'base64'))))}catch(e){console.log('null')}", '--',base64.b64encode(raw).decode()],text=True)) if len(raw)<65536 else json.loads(subprocess.check_output(['node','-e',"try{console.log(JSON.stringify(require('./raw.js').receipt(require('fs').readFileSync(0))))}catch(e){console.log('null')}"],input=raw))
    assert py==js,(name,py,js)
    results.append({'name':name,'receipt':py})
    print('PASS',name,flush=True)
assert len({r['receipt']['raw_sha256'] for r in results[:3]})==3 and len({r['receipt']['canonical_sha256'] for r in results[:3]})==1
print('PASS distinct raw commitments')
open('receipt.json','w').write(json.dumps({'passed':23,'fixtures':results},indent=2)+'\n')
