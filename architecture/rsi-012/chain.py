from custody import verify,pin

def chain(records,tip):
    pin(tip)
    if not isinstance(records,list) or not 1<=len(records)<=1024: raise ValueError('chain capacity')
    prev='0'*64; out=[]
    for r in records:
        out.append(verify(r,r['tip'],prev).hex())
        prev=r['tip']
    if prev!=tip: raise ValueError('highwater mismatch')
    return out
