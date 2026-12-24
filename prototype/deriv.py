from lang import *
# worked derivation, printed with types, for: The server must answer every request within 200 ms after the request.
b='answer'
N=lambda t:pretty(strip(nf(t)))
steps=[('answer',verb(b)),('within 200 ms after the request',within(200,('ref','request'))),
('answer … within 200 ms after the request',app(within(200,('ref','request')),verb(b))),
('every request',quant('all','request')),
('OF (role head)',lam(Q,lambda q:role('of',q),'Q')),
('answer every request within 200 ms after the request',app(role('of',quant('all','request')),app(within(200,('ref','request')),verb(b)))),
('the server',ent(('name','server')))]
vp=steps[5][1]
steps.append(('subject applied',app(role('by',ent(('name','server'))),vp)))
steps.append(('closure',app(role('by',ent(('name','server'))),vp,CLOSE())))
for n,t in steps: print('%-55s %-28s %s'%(n,ty(typeof2(t)),N(t)))
