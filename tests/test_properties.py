"""What has to be true of every sentence and every history, tried on random ones.

Same:       two ways to say one thing get the same verdict on every history.
Follows:    whenever the first sentence is true, so is the second.
Answers:    which and how many agree, and 'answered' and 'not answered' share out all the requests.
Brackets:   writing down any group of an accepted sentence changes nothing.
Words:      other nouns in the word list change nothing but those nouns.
Histories:  moved in time, with other ids, or read from a log with its lines in any order, a history gets the same verdict.
Reports:    a file has something to report exactly when one of its rules is false.
Choices:    a story with choices and optional scenes says on each path what the story says in which only those scenes are written down,
            and it doesn't matter what the options are called or in which order they come.
Short cuts: the parser and the evaluator skip work that can't matter. Without the short cuts they say the same.
                                                                  python3 tests/test_properties.py [seconds per process] [seed]"""
import sys, os, re, ast, json, random, time, collections, multiprocessing, traceback
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from meaninglore import Document, Problem, Refused, Words, read, readings
from meaninglore.model import Event, History
from meaninglore.reading import Chart, cover, join, split
from meaninglore.resolve import canon
from test_fuzz import Typed, history
from test_paths import WORDS, RULES, CHOICES, make, fit, fails, told, labels_of, covers
from words import LOGS, HOUSE, CPUS, show
try: import z3
except ImportError: z3 = None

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
 ('Ana must <open|lock> every door.', 'Every door must be <opened|locked> by Ana.'),
 # amounts that change, differences, and what is known of
 ('Ana must always have a purse of at least 1 euro.', 'The purse of Ana must always be at least 1 euro.', 'At every moment, Ana must have a purse of at least 1 euro.', 'The purse of Ana must never be less than 1 euro.'),
 ('Ana must be at least 2 euros richer than the thief at the end of every story night.', 'The thief must be at least 2 euros poorer than Ana at the end of every story night.', 'The purse of Ana must be at least 2 euros more than the purse of the thief at the end of every story night.'),
 ('While the purse of Ana is less than 2 euros, Ana must not open any door.', 'While Ana has a purse of less than 2 euros, Ana must not open any door.', 'When Ana opens a door, Ana must already have a purse of at least 2 euros.'),
 ('When Ana pays a character, Ana must then have a purse of at most 5 euros.', 'When Ana pays a character, the purse of Ana must then be at most 5 euros.', 'When a character is paid by Ana, Ana must then have a purse of at most 5 euros.'),
 ('The average purse of all characters must never be more than 4 euros.', 'The average purse of all characters must always be at most 4 euros.'),
 ('At every moment, no room may be cosier than 3 °C.', 'Every room must always have a warmth of at most 3 °C.'),
 ('The thief must never know of any opening.', 'At every moment, the thief must not know of any opening.', 'For every opening, the thief must never know of the opening.', 'For every door, the thief must never know that anyone opened the door.'),
 ('For every character X, X must never know of any opening.', 'At every moment, no character may know of any opening.'),
 # how many, how long, what has happened by then, what is known to be so
 ('Ana must open more doors than the thief.', 'The thief must open fewer doors than Ana.', 'Ana must open at least 1 more door than the thief.', 'The number of doors that Ana opens must be more than the number of doors that the thief opens.'),
 ('During every story night, Ana must be awake for at least 50 ms in total.', 'Ana must be awake for at least 50 ms in total during every story night.'),
 ('No character may be in the vault for more than 50 ms without a break during any story night.', 'For every character X, X must not be in the vault for more than 50 ms without a break during any story night.'),
 ('There must always be a guard in the vault.', 'There must always be at least 1 guard in the vault.', 'The number of guards in the vault must always be at least 1.'),
 ('The purse of Ana must always be at least twice the purse of the thief.', 'The purse of the thief must always be at most half the purse of Ana.'),
 ('Ana must always know that the baker is awake.', 'At every moment, Ana must know that the baker is awake.'),
 ('When Ana enters the vault, Ana must already have opened every door.', 'When Ana enters the vault, every door must already have been opened by Ana.')]]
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
 ('Every character must know every clue at the end of every story night.', 'Every guard must know every clue at the end of every story night.', 'Ana must know the letter at the end of every story night.'),
 ('Ana must know every opening at the end of every story night.', 'Ana must know of every opening at the end of every story night.'), ('The thief must never know of any opening.', 'The thief must never know any opening.', 'For every door, the thief must never know that Ana opened the door.'),
 ('At the end of every story night, for every door, Ana must know who opened the door.', 'At the end of every story night, for every door, Ana must know that someone opened the door.'),
 ('The purse of Ana must always be at least 5 euros.', 'The purse of Ana must always be at least 2 euros.', 'The purse of Ana must be at least 2 euros at the end of every story night.', 'The purse of Ana must be more than 1 euro at the end of every story night.'),
 ('Ana must be at least 2 euros richer than the thief at the end of every story night.', 'Ana must be at least 1 euro richer than the thief at the end of every story night.', 'Ana must be richer than the thief at the end of every story night.'),
 ('Ana must open more doors than the thief.', 'Ana must open a door.'), ('Ana must open more doors than every guard.', 'Every guard that is not Ana must open fewer doors than Ana.'),
 ('Ana must be awake for at least 50 ms without a break during every story night.', 'Ana must be awake for at least 50 ms in total during every story night.', 'Ana must be awake for at least 2 ms in total during every story night.', 'Ana must be awake at some moment during every story night.'),
 ('Ana must always know that the baker is awake.', 'Ana must know that the baker is awake at the end of every story night.', 'The baker must be awake at the end of every story night.'), ('When Ana opens a door, Ana must already know that Ana knows that Ana is awake.', 'When Ana opens a door, Ana must already know that Ana is awake.', 'When Ana opens a door, Ana must already be awake.'),
 ('Every character must always be richer than 2 euros.', 'The average purse of all characters must always be more than 2 euros.', 'The average purse of all characters must always be at least 1 euro.')]]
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
def by_line(d, at=None):         # at: which line each line was before. An event is called after its line too: 'opening #3'
    def back(x): return tuple(map(back, x)) if isinstance(x, tuple) else re.sub(r'#(\d+)$', lambda m: '#%d' % at[int(m[1])], x) if isinstance(x, str) else x
    return {(at[x[0]] if x[0] is not None else None, *back(x[1:])) for x in fails(d)} if at else {*fails(d)}
def choosing(rng, expect):
    lines, start = make(rng); lines = fit(lines); d = Document(told(lines, start, rng.sample(RULES, 8))); text = told(lines, start, [x for _, x, _ in d.rules])[len(WORDS):]
    if not d.marks: return
    for _ in range(3):
        off = d.path([rng.choice(c) for c in d.choices], [m for m in labels_of(d) if rng.random() < .4]); d.history = d.play(off)
        left = [i for i in range(len(lines)) if i not in d.history.gone]; alone = [re.sub(r'\((optional|if)[^)]*\) ', '', lines[i]) for i in left]
        if not left: continue               # nothing happens at all, so there is nothing to check
        try: e = Document(told(alone, start, [])); e.rules = d.rules
        except Problem: continue            # it speaks of an opening that isn't in it
        x, y = by_line(d), by_line(e, left); expect('written down', x == y, text, off, x ^ y)
    if z3 and d.choices:
        cs = [[*re.split(', | or ', c)] for c in CHOICES]; [rng.shuffle(c) for c in cs]; rng.shuffle(cs); names = {x: 'the ' + n for x, n in zip(sum(cs, []), rng.sample('moon star comet planet sun cloud'.split(), 5))}         # what the options are called instead
        new = lambda x: re.sub('|'.join(names), lambda m: names[m[0]], x); e = Document(told([*map(new, lines)], start, [], [new(' or '.join(filter(None, (', '.join(c[:-1]), c[-1])))) for c in cs])); e.rules = d.rules
        def where(d, ps, old=lambda x: x): return {(d.key(r), frozenset(map(old, w))) for what, rs in ps if what is not None for w in covers(d, what)[1] for r in rs}          # what fails with what picked
        ps, qs = d.paths(), e.paths(); back = {y: x for x, y in names.items()}; a, b = where(d, ps), where(e, qs, back.get); any(what is None for what, _ in ps + qs) or expect('other options', a == b, text, names, a ^ b)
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
        if rng.random() < .2: choosing(rng, expect)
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
                expect('moved in time', changed(h, time=lambda t: t + 7 * 86400000).true(f) == v, s); expect('other ids', changed(h, id=lambda x: x + ' b').true(f) == v, s)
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
    lazy = [ss[0] for ss, vs in seen.items() if len(vs) < 2 and secs * CPUS > 100];       # a short run may just have been unlucky
    print('sentences whose verdict never changed:', lazy or 'none'); print(len(bad), 'problems'); show(bad, lambda b: b[0])
    sys.exit(bool(bad or lazy))
