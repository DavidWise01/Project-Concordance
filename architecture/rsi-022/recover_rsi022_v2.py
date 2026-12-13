import hashlib, json, zipfile, sys
from pathlib import Path

def recover(archive, expected, target, topology, count):
    assert hashlib.sha256(archive.read_bytes()).hexdigest()==expected, 'archive commitment mismatch'
    report=json.loads(topology.read_text())['ranges']
    entries={}
    with zipfile.ZipFile(archive) as z:
        manifest=z.read('SHA256SUMS').decode().splitlines()
        assert 1<=count<=72
        assert len(manifest)==count
        assert len(z.namelist())==count+1 and len(set(z.namelist()))==count+1
        for i,line in enumerate(manifest):
            digest,name=line.split()
            assert name==f'receipt-{i}.json', name
            data=z.read(name)
            assert hashlib.sha256(data).hexdigest()==digest, name
            r=json.loads(data); t=report[i]; d=r['depths']; c=r['categories']; p=r['parity']
            assert r['phase']=='RSI-022' and r['nodes']==8 and r['range']==i and r['graphs']==5040
            assert sum(d.values())==p and sum(int(k)*v for k,v in d.items())==c['retained'] and sum(c.values())==8*p, name
            assert p+r['detached_rejected']==40320
            assert all(r[k]==t[k] for k in ('graphs','parity','detached_rejected','depths','categories')), name
            assert r.get('no_eligible',0)==t['no_eligible'], name
            dest=target/name
            if dest.exists(): assert dest.read_bytes()==data, f'existing divergence: {name}'
            entries[name]=data
    restored=[]
    for name,data in entries.items():
        dest=target/name
        if not dest.exists():
            with dest.open('xb') as f: f.write(data)
            restored.append(name)
        assert dest.read_bytes()==data, name
    print(json.dumps({'receipts':len(entries),'arithmetic':3*len(entries),'topology_matches':len(entries),'restored':restored}))

if __name__=='__main__':
    recover(Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]),int(sys.argv[5]))
