from collections import defaultdict,deque
from custody import encode,hashbytes,pin
Z='0'*64

def mirror(edges,retained,total):
    pin(retained)
    if retained not in edges or Z in edges or len(edges)>1024: raise ValueError('boundary')
    children=defaultdict(list)
    for k,p in edges.items():
        pin(k);pin(p);children[p].append(k)
    chain=[];cur=retained;seen=set()
    while cur!=Z:
        if cur in seen or cur not in edges: raise ValueError('ancestry')
        seen.add(cur);chain.append(cur);cur=edges[cur]
    q=deque();groups={}
    for anchor in sorted(set(children)-set(edges)|seen):
        kind='continuation' if anchor==retained else 'competing' if anchor in seen else 'alternate_genesis' if anchor==Z else 'detached'
        for child in children[anchor]:
            if child not in seen:q.append((child,kind,anchor,1))
    while q:
        k,kind,anchor,depth=q.popleft()
        if k in groups:raise ValueError('repeated node')
        groups[k]=[k,kind,anchor,depth]
        for child in children[k]:q.append((child,kind,anchor,depth+1))
    if len(groups)+len(seen)!=len(edges):raise ValueError('unreachable cycle')
    p=['RSI-015/v1',retained,chain[::-1],[groups[k] for k in sorted(groups)],total]
    return {'payload':p,'tip':hashbytes(encode(p))}
