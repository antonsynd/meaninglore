"""Random small histories, with times drawn near the limits the sentences mention."""
import random
OFF=[-5000,-200,-1,0,1,19,20,21,199,200,201,5999,6000,6001,9999,10000,10001,12000]
def make(rng):
    W={}
    n=lambda ws:rng.choices(range(len(ws)),ws)[0]
    W['server']=[{'id':'server'}]+([{'id':'server2'}] if rng.random()<.2 else [])
    W['client']=[{'id':'c%d'%i} for i in range(n([1,4,3]))] or [{'id':'c0'}]
    for so,ws in dict(admin=[1,3,4,2],service=[1,3,3],owner=[1,3,3],token=[1,3,3],span=[1,3,4,2]).items():
        W[so]=[{'id':'%s%d'%(so,i)} for i in range(n(ws))]
    pick=lambda so:rng.choice(W[so])['id']
    base=20000
    W['request']=[{'id':'r%d'%i,'t':base+rng.choice([0,0,1,200,6000]),'sender':pick('client')} for i in range(n([1,5,4,1]))]
    W['deploy']=[{'id':'d%d'%i,'t':base+rng.choice(OFF)} for i in range(n([1,4,4]))]
    W['maintenance']=[]
    for i in range(n([4,4,2])):
        a=base+rng.choice(OFF); W['maintenance'].append({'id':'m%d'%i,'t':a,'end':a+rng.choice([0,1,20,200,6000])})
    def ev(so,ws,mk): W[so]=[dict(id='%s%d'%(so,i),**mk()) for i in range(n(ws))]
    R=lambda:rng.choice(W['request'])
    if W['request']:
        def f():
            r=R();return dict(t=r['t']+rng.choice(OFF),of=r['id'])
        ev('failure',[4,5,2],f)
        near=lambda r:rng.choice([x['t'] for x in W['failure'] if x['of']==r['id']] or [r['t']])
        def srv(): return 'server2' if len(W['server'])>1 and rng.random()<.3 else 'server'
        def a():
            r=R();return dict(t=(r['t'] if rng.random()<.7 else near(r))+rng.choice(OFF),of=r['id'],by=srv())
        ev('answer',[2,4,4,2],a); ev('log',[2,4,4,2],a)
        def y():
            r=R();return dict(t=near(r)+rng.choice([0,0,1,5999,6000,6001,9999,10000,10001,12000,-1]),of=r['id'],by=r['sender'] if rng.random()<.85 else pick('client'))
        ev('retry',[2,3,3,4,2],y)
    else:
        for so in('failure','answer','log','retry'): W[so]=[]
    W['approval']=[]
    if W['deploy'] and W['admin']:
        ev('approval',[1,2,3,3,2],lambda:dict(t=base+rng.choice(OFF),of=pick('deploy'),by=pick('admin')))
    p=rng.choice([.3,.5,.8])
    W['has']=[(x['id'],y['id']) for a,b in(('service','owner'),('service','token'),('request','token')) for x in W[a] for y in W[b] if rng.random()<p]
    W['covers']=[(x['id'],y['id']) for x in W['span'] for y in W['token'] if rng.random()<p]
    return W
