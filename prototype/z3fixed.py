"""Third implementation path: the Z3 encoder of check.py, with every world variable fixed to a concrete history."""
import check, z3
from lang import *
def fixed(W):                 # the solver world with everything in history W pinned down
    sizes={k:len(v) for k,v in W.items() if k not in('has','covers')}
    order=['server','client','admin','service','owner','token','span','request','deploy','maintenance','failure','answer','log','retry','approval']
    w=check.World({k:sizes[k] for k in order},'f'); s=z3.Solver()
    idx={k:{o['id']:i for i,o in enumerate(W[k])} for k in order}
    for k in order:
        for i,o in enumerate(W[k]):
            z=w.obj[k][i]; s.add(z['p'])
            if 't' in z: s.add(z['t']==o['t'])
            if 'end' in z: s.add(z['end']==o['end'])
            for r in check.ROLE.get(k,{}):
                to,v=z[r]; s.add(v==next(j for j,x in enumerate(to) if x['id'][1]==idx[x['id'][0]].get(o[r])))
    for name,key in(('owned','has'),('covers','covers')):
        have=set(W[key])
        for a in order[:8]:
            for b in order[:8]:
                for x in W[a]:
                    for y in W[b]: s.add(w.rel(name,(a,idx[a][x['id']]),(b,idx[b][y['id']]))==((x['id'],y['id']) in have))
    return w,s
LAST=(None,None,None)         # the last history and its solver: histories.py asks about every sentence on one history. Don't change W between calls
def truth(f,W):
    global LAST
    if LAST[0] is not W: LAST=(W,*fixed(W))
    _,w,s=LAST; s.push(); s.add(w.ev(f)); r=s.check()==z3.sat; s.pop(); return r
