"""The verdicts against answer keys written by others: log_key.py and story_key.py come from separate agents that saw only a page of
reading rules, never this code or the prototype. The checks in MORE were written by hand from the meaning of each sentence.
  python3 tests/test_keys.py [histories per process] [stories per process] [seed]"""
import sys, os, random, collections, multiprocessing
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.join(os.path.dirname(os.path.abspath(__file__)), 'keys')]
from meaninglore import Document, Words, read
from meaninglore.model import History, Event
import random_logs, story_key
from log_key import ORACLE
from words import LOGS, CPUS

# number in the key -> the sentence. A few are reworded, because the key's own wording is now refused as having two meanings (14, 15, 16, 25)
KEY = {1: "The server must answer every request within 200 ms after the request.", 2: "During every maintenance, the server must not answer any request.",
 3: "The server must answer every request that arrives outside every maintenance within 200 ms after the request.", 4: "Every answer must be at least 20 ms after the request of the answer.",
 5: "Every answer must be at most 200 ms after its request.", 6: "When a request fails, the sender of the request must retry it within 10 s after the failure, exactly 3 times in that period.",
 7: "When a request fails, its sender must retry the request at least once within 10 s after the failure.", 8: "When a request fails, the server must not answer it within 200 ms after the failure.",
 9: "Every two retries of the same request must be at least 6 s apart.", 10: "Every deploy must be approved by an admin.", 11: "There must be an admin that approves every deploy.",
 12: "Every deploy must be approved by at least two admins.", 13: "Every deploy must be approved by every admin.", 14: "At least 2 admins must each approve a deploy.", 15: "There must be exactly 1 admin that approves no deploy.",
 16: "There must be at most 1 deploy that an admin approves.", 17: "Every service has exactly 1 owner.", 18: "If a service has a token, the service has exactly 1 owner.", 19: "Every service has every token.",
 20: "Every token must be covered by exactly 1 span.", 21: "No client may retry any request within 6 s after the request.", 22: "During every maintenance, no server may answer any request.", 23: "The server must log no request.",
 24: "The server must log every request at most once.", 25: "The server must log every request [exactly 1 time within 200 ms after the request].", 26: "The server must log every request within 200 ms after the request, exactly 1 time in that period.",
 27: "Every client must retry every request at most twice.", 28: "The server must answer every request within 200 ms after the request, each answer during a maintenance.", 29: "The server must answer at least 2 requests, each answer during a maintenance.",
 30: "The server must log every request with a token.", 31: "There is a token X such that the server must log every request that has X.", 32: "There must be a request that the server does not answer.", 33: "The server must log a request within 200 ms after the request."}
inm = lambda e, m: m['t'] <= e['t'] <= m['end']
A = lambda W, r: [a for a in W['answer'] if a['of'] == r['id'] and a['by'] == 'server']; L = lambda W, r: [a for a in W['log'] if a['of'] == r['id'] and a['by'] == 'server']
am = lambda W, e: any(inm(e, m) for m in W['maintenance']); ot = lambda r, l, d=200: 0 <= l['t'] - r['t'] <= d; R = lambda W: W['request']
F = lambda W, r: [f for f in W['failure'] if f['of'] == r['id']]; token = lambda W, r: any(a == r['id'] and any(b == t['id'] for t in W['token']) for a, b in W['has']); D = 10000
MORE = [
 (["The server must not [answer any request] during any maintenance.", "No answer by the server may happen during any maintenance.", "For every maintenance X, during X, the server must not answer any request."], lambda W: not any(am(W, a) for r in R(W) for a in A(W, r))),
 (["The server must not answer any request that arrives during any maintenance.", "The server must not answer any [request during any maintenance].", "No request during any maintenance may be answered by the server."], lambda W: not any(am(W, r) and A(W, r) for r in R(W))),
 (["The server must log every request exactly 1 time in total, within 200 ms after the request.", "The server must [log every request exactly once] within 200 ms after the request."], lambda W: all(len(L(W, r)) == 1 and ot(r, L(W, r)[0]) for r in R(W))),
 (["The server must log every request exactly 2 times in total, each log during a maintenance."], lambda W: all(len(L(W, r)) == 2 and all(am(W, l) for l in L(W, r)) for r in R(W))),
 (["There is a maintenance during which the server must answer at least 2 requests."], lambda W: any(sum(any(inm(a, m) for a in A(W, r)) for r in R(W)) >= 2 for m in W['maintenance'])),
 (["There is a maintenance X such that the server must answer at least 2 requests that arrive during X."], lambda W: any(sum(inm(r, m) and bool(A(W, r)) for r in R(W)) >= 2 for m in W['maintenance'])),
 (["The server must answer at least 2 requests that arrive during any maintenance."], lambda W: sum(am(W, r) and bool(A(W, r)) for r in R(W)) >= 2),
 (["The server must [answer every request] outside every maintenance."], lambda W: all(any(not am(W, a) for a in A(W, r)) for r in R(W))),
 (["When a request fails, within 10 s after the failure, the server must log it."], lambda W: all(any(ot(f, l, D) for l in L(W, r)) for r in R(W) for f in F(W, r))),
 (["The server must log [every request that has a token] during a maintenance."], lambda W: all(any(am(W, l) for l in L(W, r)) for r in R(W) if token(W, r))),
 (["No request that arrives within 10 s after a failure may be logged by the server."], lambda W: not any(ot(f, q, D) and L(W, q) for r in R(W) for f in F(W, r) for q in R(W))),
 (["Every log must come after an answer of the same request."], lambda W: all(any(a['t'] < l['t'] and a['of'] == l['of'] for a in W['answer']) for l in W['log'])),
 (["Every log must come after an answer by the same server."], lambda W: all(any(a['t'] < l['t'] and a['by'] == l['by'] for a in W['answer']) for l in W['log'])),
 (["Every log must come after the end of a maintenance."], lambda W: all(any(m['end'] < l['t'] for m in W['maintenance']) for l in W['log'])),
 (["When a request fails, during the 10 s after the failure, the server must not log the request."], lambda W: not any(ot(f, l, D) for r in R(W) for f in F(W, r) for l in L(W, r))),
 (["There is a maintenance X such that the server must not answer any request that arrives within 200 ms after the end of X."], lambda W: any(not any(0 <= r['t'] - m['end'] <= 200 and A(W, r) for r in R(W)) for m in W['maintenance'])),
 (["When a request fails, the server must log [every request that arrives during a maintenance] within 10 s after the failure."], lambda W: all(any(ot(f, l, D) for l in L(W, q)) for r in R(W) for f in F(W, r) for q in R(W) if am(W, q))),
 # wordings that are new here
 (["Only the server may answer a request."], lambda W: all(a['by'] == 'server' for a in W['answer'])),
 (["Every request that fails must be [answered or logged] within 10 s after it."], lambda W: all(any(ot(r, a, D) for a in W['answer'] + W['log'] if a['of'] == r['id']) for r in R(W) if F(W, r))),
 (["The server must answer or log every request within 200 ms after the request."], lambda W: all(any(ot(r, x) for x in A(W, r) + L(W, r)) for r in R(W))),
 (["If a request has no token, the server must not log it.", "The server must not log any request without a token."], lambda W: not any(L(W, r) for r in R(W) if not token(W, r))),
 (["When a request fails, the server must log it within 10 s after the failure, and its sender must retry it within 12 s after the failure."], lambda W: all(any(ot(f, l, D) for l in L(W, r)) and any(ot(f, y, 12000) for y in W['retry'] if y['of'] == r['id'] and y['by'] == r['sender']) for r in R(W) for f in F(W, r))),
 (["The server must not log any request more than once."], lambda W: all(len(L(W, r)) <= 1 for r in R(W))),
 (["Every retry must come after its request.", "Every retry must come after the request of the retry."], lambda W: all(y['t'] > next(r['t'] for r in R(W) if r['id'] == y['of']) for y in W['retry'])),
 (["Every request must be answered.", "Every request was answered.", "There must not be any request that is not answered."], lambda W: all(any(a['of'] == r['id'] for a in W['answer']) for r in R(W))),
 (["The server answered every request within 200 ms after the request.", ], lambda W: all(any(ot(r, a) for a in A(W, r)) for r in R(W))),
 (["Every request must be logged between the start of a maintenance and the end of the maintenance."], lambda W: all(any(inm(l, m) for m in W['maintenance'] for l in W['log'] if l['of'] == r['id']) for r in R(W))),
]
def dense(rng):                 # answers, logs and maintenance packed together, so close readings come apart
    W = {k: [] for k in ('server', 'client', 'admin', 'service', 'owner', 'token', 'span', 'deploy', 'failure', 'retry', 'approval', 'has', 'covers')}
    W['server'] = [{'id': 'server'}]; W['client'] = [{'id': 'c0'}]
    W['request'] = [dict(id='r%d' % i, t=rng.choice([0, 50, 100, 300, 400, 500]), sender='c0') for i in range(rng.randint(1, 3))]
    W['maintenance'] = [dict(id='m%d' % i, t=(a := rng.randrange(0, 700, 50)), end=a + rng.choice([0, 50, 150])) for i in range(rng.randint(0, 3))]
    for k in ('answer', 'log'): W[k] = [dict(id=k + str(i), of=(r := rng.choice(W['request']))['id'], t=r['t'] + rng.choice([0, 50, 150, 200, 250, 300]), by='server') for i in range(rng.randint(0, 5))]
    W['failure'] = [dict(id='f%d' % i, of=(r := rng.choice(W['request']))['id'], t=r['t'] + rng.choice([0, 100])) for i in range(rng.randint(0, 2))]
    W['token'] = [{'id': 't0'}]; W['has'] = [(r['id'], 't0') for r in W['request'] if rng.random() < .5]
    return W
WORDS = Words(LOGS)
def history(W):
    ev = []; things = {}; nm = lambda x: 'the server' if x == 'server' else x
    for k, xs in W.items():
        if k in ('has', 'covers'): continue
        for x in xs:
            if 't' in x: ev.append(Event(x['id'], k, (x['t'], 0), (x.get('end', x['t']), 0), None, **{r: nm(v) for r, v in x.items() if r not in ('id', 't', 'end')}))
            elif x['id'] != 'server': things[x['id']] = (k,)
    return History(WORDS, things, ev, [('have', a, b) for a, b in W['has']] + [('cover', a, b) for a, b in W['covers']])
def logs(args):
    seed, n = args; rng = random.Random(seed); wrong = collections.Counter(); yes = collections.Counter()
    jobs = [(s, read(WORDS, s).formula, ORACLE[str(i)]) for i, s in KEY.items()] + [(s, read(WORDS, s).formula, k) for ss, k in MORE for s in ss]
    for i in range(n):
        W = random_logs.make(rng) if i % 2 else dense(rng); h = history(W)
        for s, f, k in jobs: want = bool(k(W)); wrong[s] += h.true(f) != want; yes[s] += want
    return len(jobs), wrong, yes

STORY = '''KINDS
character: person
clue
place
NAMES
the apprentice, the baker, the innkeeper: character
the riddle, the letter: clue
the market, the harbor: place
STATES
character knows clue | past knew | participle known
character is in place
clue is lost
EVENTS
teller (character) tells clue to listener (character) | past told | noun telling
  needs the teller knows the clue
  starts the listener knows the clue
character finds clue | past found | noun finding
  needs the clue is not lost
  starts the character knows the clue
character recovers clue | noun recovery
  needs the clue is lost
  starts the character knows the clue
  ends the clue is lost
character forgets clue | past forgot | participle forgotten | noun forgetting
  ends the character knows the clue
character explains clue | noun explanation
clue vanishes | noun loss
  starts the clue is lost
character enters place | noun arrival
  starts the character is in the place
character leaves place | past left | noun departure
  needs the character is in the place
  ends the character is in the place
START
%sRULES
When the apprentice explains a clue, the apprentice must already know it.
When a character explains a clue, the clue must not already be lost.
Every explanation must come after a finding of the same clue.
At every moment, every character must be in at most 1 place.
When a character tells a clue to a character X, X must not already know the clue.
When the letter vanishes, the innkeeper must not explain it within 2 scenes after the loss.
SCENES
%s'''
P, C, PL = ['apprentice', 'baker', 'innkeeper'], ['riddle', 'letter'], ['market', 'harbor']
VERB = dict(telling='tells', finding='finds', recovery='recovers', forgetting='forgets', explanation='explains', loss='vanishes', arrival='enters', departure='leaves')
def story(rng):
    small = rng.random() < .6; p = ['apprentice', 'innkeeper'] if small else P; c = ['letter'] if small and rng.random() < .6 else C
    def fact(): k = rng.choice(['knows', 'knows', 'in', 'lost']); return [k, rng.choice(p), rng.choice(c)] if k == 'knows' else [k, rng.choice(p), rng.choice(PL)] if k == 'in' else [k, rng.choice(c)]
    start = []; scenes = []; n = 1
    for _ in range(rng.choice([0, 0, 1, 2, 3])):
        f = fact(); start += [f] if f not in start else []
    for _ in range(rng.randint(1, 9)):
        n += rng.choice([0, 0, 1, 1, 1, 2, 3])
        if rng.random() < .15: scenes.append(dict(scene=n, claim=fact(), value=rng.random() < .5)); continue
        e = rng.choice(list(VERB) + ['explanation', 'telling', 'forgetting', 'finding']); d = dict(scene=n, event=e, of=rng.choice(PL if e in ('arrival', 'departure') else c))
        if e != 'loss': d['by'] = rng.choice(p)
        if e == 'telling': d['to'] = rng.choice(p)
        scenes.append(d)
    return dict(start=start, scenes=scenes)
def say(f, yes=True):
    if f[0] == 'knows': return 'the %s %s the %s' % (f[1], 'knows' if yes else 'does not know', f[2])
    return 'the %s is %s%s' % (f[1], '' if yes else 'not ', 'in the ' + f[2] if f[0] == 'in' else 'lost')
def happens(l): return 'the %s %s%s%s' % (l.get('by', l['of']), VERB[l['event']], ' the ' + l['of'] if 'by' in l else '', ' to the ' + l['to'] if 'to' in l else '')
def stories(args):
    seed, n = args; rng = random.Random(seed); wrong = []; kinds = collections.Counter(); back = {'know': 'knows'}; the = lambda x: x[4:] if x else None
    for _ in range(n):
        J = story(rng); lines = ''
        for l in J['scenes']: lines += '%d  %s\n' % (l['scene'], say(l['claim'], l['value']) if 'claim' in l else happens(l))
        d = Document(STORY % (''.join('At the start, %s.\n' % say(f) for f in J['start']), lines)); assert not d.problems, d.problems
        fact = lambda f: [back.get(f[0], f[0])] + [the(x) for x in f[1:] if x]
        mine = {repr([k, -1 if l is None else l, 'R%d' % s if isinstance(s, int) else s, (['in', the(f[0]), None] if s == 4 else None if k == 'broken' else fact(f))]) for k, l, s, f, _ in d.reports()}
        want = {repr(r) for r in story_key.reports(J)}
        for r in want: kinds[eval(r)[0]] += 1
        if mine != want: wrong.append((J, sorted(mine - want), sorted(want - mine)))
        for t in {l['scene'] for l in J['scenes']} | {0}:
            if sorted(map(repr, map(fact, d.state(t)))) != sorted(map(repr, story_key.true_after(J, t))): wrong.append((J, t, 'state'))
    return n, wrong, kinds
if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 1500; m = int(sys.argv[2]) if len(sys.argv) > 2 else 400; seed = 1000 * int(sys.argv[3]) if len(sys.argv) > 3 else 0; bad = 0
    with multiprocessing.get_context('fork').Pool(CPUS) as pool:
        a = pool.map_async(logs, [(seed + s, n) for s in range(CPUS)]); b = pool.map_async(stories, [(seed + 100 + s, m) for s in range(CPUS)]); a, b = a.get(), b.get()
    wrong = sum((x[1] for x in a), collections.Counter()); yes = sum((x[2] for x in a), collections.Counter())
    print('logs: %d sentences on %d random logs, %d verdicts, %d wrong' % (a[0][0], n * CPUS, a[0][0] * n * CPUS, sum(wrong.values())))
    for s, c in wrong.items(): bad += c; c and print('   WRONG', c, s)
    lazy = [s for s in yes if yes[s] in (0, n * CPUS)]; print('   sentences whose verdict never changed:', lazy or 'none')
    print('stories: %d random stories, %d wrong; reports compared: %s' % (m * CPUS, sum(len(x[1]) for x in b), dict(sum((x[2] for x in b), collections.Counter()))))
    for x in [w for r in b for w in r[1]][:3]: print('   WRONG', *x, sep='\n      ')
    sys.exit(bool(bad or lazy or any(x[1] for x in b)))
