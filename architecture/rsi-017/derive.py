from custody import encode
from classify import classify
from succession import reconcile

def derive(before_root,after_root,retained,before,after,expected):
    a=classify(before_root,retained)
    b=classify(after_root,retained)
    if encode(a)!=encode(before) or encode(b)!=encode(after):
        raise ValueError('independent derivation mismatch')
    return reconcile(a,b,expected)
