# For subject Q1, object Q2 (and optional not): compare surface scope with the other orders over all relations on 3x3
import itertools
from fractions import Fraction
N=3
QS={'every':lambda S,n:len(S)==n,'a':lambda S,n:len(S)>=1,'no':lambda S,n:len(S)==0,'exactly 1':lambda S,n:len(S)==1,'at least 2':lambda S,n:len(S)>=2,'at most 1':lambda S,n:len(S)<=1}
def rels(a,b):
    for bits in itertools.product([0,1],repeat=a*b): yield [[bits[i*b+j] for j in range(b)] for i in range(a)]
def cmp(f,g):
    fg=gf=True;
    for a in range(1,N+1):
        for b in range(1,N+1):
            for R in rels(a,b):
                x,y=f(R,a,b),g(R,a,b)
                if x and not y: fg=False
                if y and not x: gf=False
    return 'same' if fg and gf else 'surface stronger' if fg else 'surface weaker' if gf else 'independent'
print('subject > object, no negation')
for s in QS:
    row=[]
    for o in QS:
        surf=lambda R,a,b:QS[s]([i for i in range(a) if QS[o]([j for j in range(b) if R[i][j]],b)],a)
        inv=lambda R,a,b:QS[o]([j for j in range(b) if QS[s]([i for i in range(a) if R[i][j]],a)],b)
        row.append('%s: %s'%(o,cmp(surf,inv)))
    print('  %-10s'%s,'; '.join(row))
print('Q > not vs not > Q (nonempty domain)')
for q in QS:
    f=lambda R,a,b:QS[q]([i for i in range(a) if not R[i][0]],a)
    g=lambda R,a,b:not QS[q]([i for i in range(a) if R[i][0]],a)
    print('  %-10s'%q,cmp(f,g))
