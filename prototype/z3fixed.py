"""Third implementation path: the Z3 encoder of check.py, with every world variable fixed to a concrete history."""
import check, z3
from lang import *
def truth(f,W):
    sizes={k:len(v) for k,v in W.items() if k not in('has','covers')}
    # check.World builds slots in dict order; targets must exist before events that point at them
    order=['server','client','admin','service','owner','token','span','request','deploy','maintenance','failure','answer','log','retry','approval']
    w=check.World({k:sizes[k] for k in order},'f'); s=z3.Solver()
    idx={k:{o['id']:i for i,o in enumerate(W[k])} for k in order}
    for k in order:
        for i,o in enumerate(W[k]):
            z=w.obj[k][i]; s.add(z['p'])
            if 't' in z: s.add(z['t']==o['t'])
            if 'end' in z: s.add(z['end']==o['end'])
            for r in check.ROLE.get(k,{}):
                tg,v=z[r]; s.add(v==idx[tg][o[r]])
    for name,key in(('owned','has'),('covers','covers')):
        have=set(W[key])
        for a in order[:8]:
            for b in order[:8]:
                for x in W[a]:
                    for y in W[b]: s.add(w.rel(name,(a,idx[a][x['id']]),(b,idx[b][y['id']]))==((x['id'],y['id']) in have))
    s.add(w.ev(f)); return s.check()==z3.sat
