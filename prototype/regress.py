"""One check per bug found in the first code reviews. Prints a line for each and exits with 1 if any fails.
The solver checks at the end are skipped without z3-solver."""
import sys
from lang import *
import log
bad=0
def ok(name,x):
    global bad; bad+=not x; print('ok  ' if x else 'FAIL',name)
def err(s,part,kind=Err):          # refused, with this in the message
    try: compile_(s); return False
    except kind as e: return part in str(e)
def rewrites(s):
    try: compile_(s); return {}
    except Two as e: return e.rw
F=lambda s:pretty(compile_(s))
NO="The server must not answer any request during any maintenance."
ok('"apart" takes only "at least"',all(err("Every 2 retries of the same request must be %s 6 s apart."%c,"at least") for c in('at most','exactly')))
ok('spacing does not matter',all(rewrites(NO.replace('request ',x))==rewrites(NO)!={} for x in('request\n','request  ')))
ok('the first letter does not matter',err("when a request fails, the sender of the request must retry the request exactly 3 times.","time phrase")
   and bool(rewrites("when a deploy fails, the server must not answer any request within 10 s after the failure.")))
W=["When a request fails, the server must not answer any request during any maintenance.","When a request fails, the server must log every request during a maintenance.",
   "When a request fails, the server must log at least 2 requests during a maintenance.","When a request fails, the server must log the request exactly 2 times during a maintenance."]
ok('rewrites keep the condition',all(rewrites(s) and all(r.startswith('When a request fails, ') for r in rewrites(s).values()) for s in W))
ok('every rewrite is accepted',all(accepted(r) for s in W for r in rewrites(s).values()))
ok('a reading with no wording is still named',err(W[3],'one maintenance: (no accepted wording yet)',Two))
ok('"the N of the M" and "the same N" are checked',err("Every answer must be at most 200 ms after the failure of the answer.","not of a failure")
   and err("Every 2 retries of the same admin must be at least 6 s apart.","not of an admin"))
ok('"after an answer of/by the same N" is checked too',err("Every log must come after an answer of the same admin.","of a request, not of an admin")
   and err("Every log must come after an answer by the same client.","by a server, not by a client") and err("Every service must come after an answer.","a service has no time"))
ok('passives are refused with rewrites',len(rewrites("Every deploy must be approved by at least 2 admins during a maintenance."))==2)
ok('an unknown verb is refused',err("The server must delete any request during any maintenance.","'delete' is not in the language"))
ok('the action noun is checked everywhere',err("Every deploy must be approved by an admin, each log during a maintenance.","the action here is 'approval'")
   and err("No server may answer any request with a log X such that X happens during any maintenance.","the action here is 'answer'"))
ok('"no" as an object is refused too',len(rewrites("The server must log no request during a maintenance."))==2)
ok('"during" needs a state, "after" a time',err("During every request, the server must not log any deploy.","no start and end")
   and err("The server must answer every request within 5 s after the server.","has no time"))
ok('a verb is not a noun before a label',F("There is a request X such that the server must not answer X during any maintenance.")
   =='∃X:request. ¬(∃m:maintenance. ∃a:answer. a during m ∧ of(a) = X ∧ by(a) = server)')
ok('two time phrases in a row, negated and passive',all(len(rewrites(s))==2 for s in("The server must not answer any request within 200 ms after the request during any maintenance.",
   "Every request must be answered by the server within 200 ms after the request during a maintenance.")))
ok('"by" needs an event that has a doer',err("No failure by the server may happen during any maintenance.","a failure has no 'by'")
   and err("No request by the server may happen during any maintenance.","a request has no 'by'"))
# the readings that the new rewrites give, on a log that tells them apart: r1 arrives in the maintenance and is logged after it
L=log.world([('server','server',{}),('request','r1',dict(t=5,sender='c')),('maintenance','m',dict(t=0,end=10)),('log','l1',dict(t=20,by='server',of='r1'))])
ok('the "no" rewrites mean what they say',{k:log.ev(compile_(r),L,{}) for k,r in rewrites("The server must log no request during a maintenance.").items()}=={'during -> log':True,'during -> request':False})
M="There is a maintenance X such that the server must log X within 10 s after X."
def opts(s): return list(rewrites(s).items())
ok('"after" a maintenance: its end first, then its start',[k for k,_ in opts(M)]==['after -> end','after -> start'] and 'after the end of X.' in opts(M)[0][1]
   and all(len(opts(s))==2 for s in("Every maintenance must be logged by the server within 10 s after the maintenance.","When a maintenance fails, during the 10 s after the maintenance, the server must not log any deploy.")))
ok('"must come after a maintenance" too',list(rewrites("Every log must come after a maintenance.").values())==["Every log must come after the %s of a maintenance."%x for x in('end','start')]
   and err("Every log must come after the end of a failure.","a failure has no start and end"))
ok('start and end only for what lasts',err("When a request fails, within 10 s after the end of the failure, the server must log the request.","a failure has no start and end"))
two2=rewrites("During every maintenance, the server must answer every deploy within 10 s after the maintenance.")
ok('two open choices give a rewrite each',len(two2)==4 and all(accepted(r) for r in two2.values()))
L2=log.world([('server','server',{}),('maintenance','m',dict(t=0,end=9000)),('log','l1',dict(t=12000,by='server',of='m'))])
ok('the end and the start differ on a log',[log.ev(compile_(r),L2,{}) for _,r in opts(M)]==[True,False])
ok('a When-claim needs a deadline for its own action',all(err(s,"says when to log") for s in("When a request fails, the server must log every request that arrives during a maintenance.",
   "When a request fails, the server must log at least 2 requests, each request arriving during a maintenance.")) and accepted("When a request fails, the server must not log any request that arrives during any maintenance."))
ok('labels do not hide a count or an attachment',len(rewrites("There is a request X such that the server must log X exactly 1 time within 10 s after X."))==2
   and all(len(rewrites("There is a failure X such that the server must %s within 10 s after X."%v))==2 for v in('not answer any request','answer every request','answer at least 2 requests')))
try: import check
except ImportError: print('skipped: the solver checks need z3-solver')
else:
    sz=dict(server=1,client=1,request=1,deploy=1,failure=1,log=1)
    P=["When a %s fails, the server must log the %s within 10 s after the failure.","When a %s fails, during the 10 s after the failure, the server must not log the %s."]
    trap=lambda n:check.analyse([p%(n,n) for p in P],sz)['trap']
    ok('contradictory rules are a trap for any sort',trap('request')==trap('deploy')=='sat')
    ok('another doer can keep the rule',check.analyse(["When a request fails, the server must retry the request within 10 s after the failure."],dict(server=1,client=1,request=1,failure=1,retry=1))['trap']=='unsat')
    ok('rules without a system event',check.analyse(["Every service has exactly 1 owner."],dict(service=1,owner=1))['plain']=='sat')
print('failed:',bad); sys.exit(bad>0)
