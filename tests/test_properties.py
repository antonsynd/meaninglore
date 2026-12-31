"""What has to be true of every sentence and every history, tried on random ones.

Same:       two ways to say one thing get the same verdict on every history.
Follows:    whenever the first sentence is true, so is the second.
Answers:    which and how many agree, and 'answered' and 'not answered' share out all the requests.
Brackets:   writing down any group of an accepted sentence changes nothing.
Words:      other nouns in the word list change nothing but those nouns.
Histories:  moved in time, with other ids, or read from a log with its lines in any order, a history gets the same verdict.
Reports:    a file has something to report exactly when one of its rules is false.
Short cuts: the parser and the evaluator skip work that can't matter. Without the short cuts they say the same.
                                                                  python3 tests/test_properties.py [seconds per process] [seed]"""
import sys, os, re, ast, json, random, time, collections, multiprocessing, traceback
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from meaninglore import Document, Refused, Words, read, readings
from meaninglore.model import Event, History
from meaninglore.reading import Chart, cover, join, split
from meaninglore.resolve import canon
from test_fuzz import Typed, history
from words import LOGS, HOUSE, CPUS

# <a|b> is a choice: the first option everywhere in the group, or the second everywhere
SAME = [(LOGS, *g) for g in [
 ('Every request must be <answered|logged> by the server.', 'The server must <answer|log> every request.', 'The server must <answer|log> every request at least once.', 'The server must <answer|log> every request [at least 1 time].'),
 ('Every request must be <answered|logged>.', 'There must be no request that is not <answered|logged>.'),
 ('The server must log every request <exactly once|at least twice|at most 2 times>.', 'Every request must be logged by the server <exactly once|at least twice|at most 2 times>.'),
 ('The server must log every request more than once.', 'The server must log every request at least twice.'),
 ('The server must log every request fewer than 3 times.', 'The server must log every request at most twice.'),
 ('The server must log every request within 10 s after the request.', 'The server must log every request at most 10 s after the request.', 'The server must log every request within 10000 ms after it.'),
 ('During every maintenance, the server must not answer any request.', 'No answer by the server may happen during any maintenance.'),
 ('If a request has a token, the server must answer the request.', 'The server must answer every request that has a token.', 'The server must answer every request with a token.'),
 ('There must be at most 1 deploy.', 'There must not be more than 1 deploy.'),
 ('Every maintenance must be after a deploy.', 'Every maintenance must come after a deploy.', 'Every maintenance must happen after a deploy.'),
 ('Every request must have a size of <at most|less than|exactly> 5 MB.', 'The size of every request must be <at most|less than|exactly> 5 MB.'),
 ('No request may be larger than 2 MB.', 'Every request must have a size of at most 2 MB.'),
 ('Every answer must be smaller than its request.', 'The size of every answer must be less than the size of the request of the answer.'),
 ('At least 100% of requests must be <answered|logged>.', 'Every request must be <answered|logged>.'), ('At most 0% of requests may be <answered|logged>.', 'No request may be <answered|logged>.'),
 ('The server must not <answer|log> any request unless the request has a token.', 'The server must not <answer|log> any request that has no token.'),
 ('The server must log every request and must not answer any request.', 'The server must log every request and the server must not answer any request.'),
 ('No request may fail for the <second|third> time.', 'Every request must fail <at most once|at most 2 times>.'),
 ('There must be no request that arrives <during a maintenance|within 10 s after a failure>.', 'No request may arrive <during any maintenance|within 10 s after any failure>.')]] + [(HOUSE, *g) for g in [
 ('No guard may <open|lock|unlock> any door.', 'No door may be <opened|locked|unlocked> by any guard.'),
 ('Only a guard may open a door.', 'No character that is not a guard may open any door.'),
 ('If a key is red, a character has the key.', 'For every key that is red, a character has it.', 'Every key that is red must be had by a character.'),
 ('Before the thief enters the vault, Ana must enter the kitchen.', 'Ana must enter the kitchen before the thief enters the vault.'),
 ('Ana must enter the kitchen within 10 s after the thief enters the vault.', 'When the thief enters the vault, Ana must enter the kitchen within 10 s after the entry.', 'Within 10 s after the thief enters the vault, Ana must enter the kitchen.'),
 ('Only Ana may open a door.', 'No character that is not Ana may open any door.'), ('Every guard that is not Ana must be taller than Ana.', 'Ana must be shorter than every guard that is not Ana.'),
 ('Every door must always be locked unless the door is taller than 2 cm.', 'At every moment, every door must be locked unless the door is taller than 2 cm.', 'Every door that is not taller than 2 cm must always be locked.'),
 ('Ana must always believe that every door is locked.', 'At every moment, Ana must believe that every door is locked.', 'For every door, Ana must always believe that the door is locked.'),
 ('Every door must always be locked.', 'At every moment, every door must be locked.'),
 ('Every door must be locked throughout every story night.', 'During every story night, every door must always be locked.', 'Throughout every story night, every door must be locked.'),
 ('Every character must know every clue at the end of every story night.', 'Every clue must be known by every character at the end of every story night.'),
 ('Ana must <open|lock> every door.', 'Every door must be <opened|locked> by Ana.')]]
FOLLOWS = [(LOGS, *g) for g in [
 ('The server must answer every request within 200 ms after the request.', 'The server must answer every request within 10 s after the request.', 'The server must answer every request.', 'Every request must be answered.'),
 ('The server must log every request exactly 2 times.', 'The server must log every request at least twice.', 'The server must log every request.'),
 ('There must be an admin that approves every deploy.', 'Every deploy must be approved by an admin.'),
 ('Every request must be answered.', 'At least 90% of requests must be answered.', 'More than 50% of requests must be answered.', 'At least 50% of requests must be answered.'),
 ('No request may be larger than 1 MB.', 'The average size of all requests must be at most 1 MB.', 'The average size of all requests must be less than 5 MB.'),
 ('The server must answer every request.', 'The server must answer every request unless the request has a token.', 'The server must answer the first request unless the request has a token.'),
 ('The server must not answer any request.', 'The server must not answer any request after the first failure of the request.', 'The server must not answer any request within 10 s after the first failure of the request.'),
 ('No request may be answered.', 'No request that has a token may be answered.', 'During every maintenance, the server must not answer any request that has a token.'),
 ('Every answer must be at most 200 ms after its request.', 'Every answer must be at most 1 s after its request.'),
 ('Every 2 retries of the same request must be at least 6 s apart.', 'Every 2 retries of the same request must be at least 3 s apart.')]] + [(HOUSE, *g) for g in [
 ('Every door must always be locked.', 'Every door must be locked throughout every story night.', 'Every door must be locked at the end of every story night.'),
 ('No character may open any door.', 'Only a guard may open a door.', 'The thief must not open any door.'),
 ('Every character must know every clue at the end of every story night.', 'Every guard must know every clue at the end of every story night.', 'Ana must know the letter at the end of every story night.')]]
def spell_out(groups):
    for text, *ss in groups:
        for i in range(max(x.count('|') for s in ss for x in re.findall('<.*?>', s) + ['']) + 1): yield text, *[re.sub('<(.*?)>', lambda m: m[1].split('|')[i], s) for s in ss]
NEW = {'request': 'zorb', 'server': 'mib', 'client': 'dak', 'admin': 'oglet', 'token': 'wug', 'service': 'fep', 'deploy': 'tove', 'maintenance': 'brillig', 'owner': 'ulm', 'span': 'gyre', 'guard': 'dak', 'character': 'mib', 'door': 'wug', 'key': 'gimbel', 'clue': 'tove', 'dog': 'fep', 'animal': 'ulm', 'room': 'zorb'}
def renamed(text): return re.sub(r"\b(%s)(s?)\b" % '|'.join(NEW), lambda m: NEW[m[1]] + m[2], text, flags=re.I)
class Everything:
    def __contains__(self, x): return True
class LongWay(Chart):           # tries every symbol at every word
    def begin(self, i): return Everything()
def changed(h, id=lambda x: x, time=lambda t: t):       # the same history with other ids or times
    def of(x): return ('that', x[1], of(x[2]), of(x[3]), x[4]) if isinstance(x, tuple) else id(x) if x and x not in h.words.names else x
    evs = [Event(id(e.id), e.kind, (time(e.start[0]), e.start[1]), (time(e.end[0]), e.end[1]), e.line, **{r: of(x) for r, x in e.roles.items()}) for e in h.events]
    d = Document.__new__(Document); d.words, d.effects, d.changes, d.start, d.sizes, d.begin = h.words, h.doc.effects, h.doc.changes, None, [], [(p, of(a), of(b)) for p, a, b in h.first]
    return d.run(evs, {id(x): k for x, k in h.things.items() if x not in h.words.names}, [(p, of(a), of(b)) for p, a, b in h.fixed], {(a, of(x)): n for (a, x), n in h.amounts.items()})
plain = lambda f: re.sub(r'Fraction\((-?\d+), (\d+)\)', lambda m: str(int(m[1]) / int(m[2])), repr(f))
def as_log(rng, d, h):          # written out as a log, with the lines in any order
    rows = [{'event': d.words.verb_of[e.kind].noun or d.words.verb_of[e.kind].base if e.kind in d.words.verb_of else e.kind, 'id': e.id, 't': e.start[0], 'end': e.end[0], **e.roles, **{a: float(n / d.words.amounts[a].scale) for (a, x), n in h.amounts.items() if x == e.id}} for e in h.events]; ids = {e.id for e in h.events}
    rows += [{'thing': x, 'kind': ', '.join(k)} for x, k in h.things.items() if x not in d.words.names] + [{'fact': p, 'of': [x for x in xs if x]} for p, *xs in h.fixed] + [{'fact': a, 'of': x, 'is': float(n / d.words.amounts[a].scale)} for (a, x), n in h.amounts.items() if x not in ids]
    rng.shuffle(rows); d.begin = h.first; return d.load([json.dumps(r) for r in rows])
def some(rng, d, many=7): h = history(rng, d, many); h.doc, h.first = d, d.begin; return h
def work(args):
    seed, seconds = args; rng = random.Random(seed); n = collections.Counter(); bad = []; seen = collections.defaultdict(set); docs = {t: Document(t) for t in (LOGS, HOUSE)}; other = {t: Words(renamed(t)) for t in docs}
    groups = [(kind, t, tuple(ss), [read(docs[t].words, s).formula for s in ss]) for kind, gs in (('same', SAME), ('follows', FOLLOWS)) for t, *ss in spell_out(gs)]
    def expect(what, ok, *x): n[what] += 1; ok or bad.append((what, *x))
    end = time.time() + seconds
    while time.time() < end:
        t = rng.choice(list(docs)); d = docs[t]; w = d.words; h = some(rng, d, 16)
        for kind, t2, ss, fs in groups:
            if t2 != t: continue
            vs = [h.true(f) for f in fs]
            for s, v in zip(ss, vs): seen[ss[0], s].add(v)
            expect(kind, len(set(vs)) == 1 if kind == 'same' else vs == sorted(vs), *ss, vs)
        if t == LOGS:
            d.history = h; yes, no = d.ask('Which requests were answered?'), d.ask('Which requests were not answered?')
            expect('answers', sorted(yes + no) == sorted(h.domain('request')) and d.ask('How many requests were answered?') == len(yes), yes, no)
        for _ in range(8):
            try: s = Typed(rng, w).sentence()
            except LookupError: continue
            if len(s.split()) > 30 or s.endswith('?'): continue
            try: rs, _ = readings(w, s, 'CLAIM')
            except Refused: rs = []
            if rng.random() < .1:
                toks, spans = split(s); a, b = [{repr(x) for x in C(w, toks, spans).trees('CLAIM')} for C in (Chart, LongWay)]; expect('parser short cut', a == b, s)
            try: again = readings(other[t], renamed(s), 'CLAIM')[0]
            except Refused: again = []
            m = lambda rs: sorted(repr(canon(ast.literal_eval(re.sub(r'\w+', lambda x: NEW.get(x[0], x[0]), plain(r.formula))))) for r in rs); expect('words', m(rs) == sorted(repr(canon(ast.literal_eval(plain(r.formula)))) for r in again), s, renamed(s))
            if len(rs) != 1 or rs[0].opens: continue
            f = rs[0].formula; toks, spans = split(s); groups_ = sorted(cover(rs[0].trees[0]))
            for p in rng.sample(groups_, min(2, len(groups_))):
                x = join(toks, [*spans, p])
                try: expect('brackets', canon(read(w, x).formula) == canon(f), s, x)
                except Refused as e: expect('brackets', False, s, x, str(e))
            for _ in range(4):
                h = some(rng, d); v = h.true(f)
                full = changed(h); full.among = lambda kind, *_: full.domain(kind); expect('evaluator short cut', full.true(f) == v, s)
                expect('moved in time', changed(h, time=lambda t: t + 86400000).true(f) == v, s); expect('other ids', changed(h, id=lambda x: x + ' b').true(f) == v, s)
                if len({p[0] for p in h.points}) == len(h.points): expect('from a log', as_log(rng, d, h).true(f) == v, s)
                d.history = h; d.rules = [(1, s, f)]; rs = [r for r in d.reports() if r[2] == 1]; expect('reports', bool(rs) != v, s, rs)
    return n, bad, seen
if __name__ == '__main__':
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 20; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    with multiprocessing.get_context('fork').Pool(CPUS) as pool: out = pool.map(work, [(seed * 100 + i, secs) for i in range(CPUS)])
    n = sum((x[0] for x in out), collections.Counter()); bad = [b for x in out for b in x[1]]; seen = collections.defaultdict(set)
    for x in out:
        for ss, vs in x[2].items(): seen[ss] |= vs
    for k, v in n.items(): print('%8d %s' % (v, k))
    lazy = [ss[0] for ss, vs in seen.items() if len(vs) < 2 and secs * CPUS > 20];       # a short run may just have been unlucky
    print('sentences whose verdict never changed:', lazy or 'none'); print(len(bad), 'problems'); one = collections.defaultdict(list)
    for b in sorted(bad, key=lambda b: len(str(b))): one[b[0]].append(b)
    for b in [b for bs in one.values() for b in bs[:3]]: print('-', *b, sep='\n    ')
    sys.exit(bool(bad or lazy))
