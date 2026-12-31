"""Sentences made at random from the grammar, to look for crashes and for brackets that don't do what they say.

For each sentence: reading it either works or gives a reason. Every bracketing that a refusal offers is read back and has to give
exactly that reading. Every accepted formula is judged by the plain evaluator on random histories and by the solver on its own
examples; the two have to agree. And whatever comes first in the sentence has to be the widest.      python3 tests/test_fuzz.py [seconds per process] [seed]"""
import sys, os, random, time, collections, multiprocessing, traceback
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from meaninglore import Document, Refused, readings
from meaninglore.reading import INDEX, CLASSES
from meaninglore.grammar import RULES, ONES
from meaninglore.model import Event
from meaninglore.resolve import canon
from meaninglore import meaning, reading
from meaninglore.say import Say
from meaninglore.words import an
from words import LOGS, HOUSE, CPUS
DEPTH = {}
def depths():                   # how deep the shallowest tree of each symbol is
    for s in CLASSES: DEPTH[s] = 0
    change = True
    while change:
        change = False
        for l, r, _ in RULES:
            d = 1 + max((DEPTH.get(x, 99) if x in INDEX or x in CLASSES else 0) for x in r)
            if d < DEPTH.get(l, 99): DEPTH[l] = d; change = True
depths()
def word(rng, w, c):
    if c == 'Label': return rng.choice('XY')
    if c in ('It', 'Its', 'Of', 'By'): return c.lower()
    if c == 'Num' or c == 'Many': return rng.choice('23')
    if c == 'One': return '1'
    if c == 'Which': return 'which'
    if c == 'Date': return '2026-01-0%d' % rng.randint(1, 9)
    if c.startswith('One.'): return ONES[c[4:]][0]
    if c.startswith('Occur.'): return {'base': 'happen', 's': 'happens', 'past': 'happened'}.get(c[6:], 'happen')
    ks = list(w.forms.get(c, ())); return ' '.join(rng.choice(ks)) if ks else None
def make(rng, w, s, left):
    if s in CLASSES and (s not in INDEX):
        x = word(rng, w, s)
        if x is None: raise LookupError(s)
        return x
    if s not in INDEX: return s
    rs = [RULES[i][1] for i in INDEX[s] if RULES[i][1] != ()]; ok = [r for r in rs if max((DEPTH[x] if x in INDEX else 0) for x in r) < max(left, DEPTH[s])]
    return ' '.join(make(rng, w, x, left - 1) for x in rng.choice(ok))
def sentence(rng, w):
    s = make(rng, w, rng.choice(['CLAIM'] * 5 + ['QUESTION']), rng.randint(5, 9)); s = s.replace(' ,', ',').replace(' .', '.').replace(' ?', '?').replace(" 's", "'s"); return s[0].upper() + s[1:]
class Typed:
    """Sentences whose words fit each other, so that most of them get past the word list"""
    def __init__(self, rng, w): self.r, self.w = rng, w; self.seen = []
    def pick(self, *xs): return self.r.choice(xs)
    def chance(self, p): return self.r.random() < p
    def kind(self, ks):
        subs = [k for k in self.w.kinds if any(self.w.is_a(k, a) for a in ks) and (k,) in self.w.forms['Noun.sg'] and k != 'thing']; return self.r.choice(subs)
    def det(self, neg): return 'any' if neg and self.chance(.8) else self.pick('every', 'every', 'a', 'a', 'a', 'no', 'at least 2', 'exactly 1', 'at most 1', 'the')
    def np(self, ks, neg=False, d=1, det=None):
        names = [n for n, a in self.w.names.items() if self.w.fits(a, ks)]
        if names and not det and self.chance(.3): return self.r.choice(names)
        if det is None and self.seen and self.chance(.2): return self.pick('it', 'the ' + self.r.choice(self.seen))
        k = self.kind(ks); det = det or self.det(neg)
        if det == 'the': return 'the ' + (self.r.choice(self.seen) if self.seen else k)
        self.seen.append(k); n = k if not det.endswith('2') else ' '.join(next(p for p, v in self.w.forms['Noun.pl'].items() if k in v))
        if det == 'a': det = an(k).split()[0]
        return '%s %s%s' % (det, n, self.described(k, d) if d and self.chance(.35) else '')
    def described(self, k, d):
        if self.w.is_a(k, 'event'):
            if self.chance(.6): return ' ' + self.when(d - 1)
            rs = self.w.event_roles.get(k, {}); r = self.r.choice(list(rs)) if rs else None; return ' %s %s' % (r, self.np(rs[r], self.chance(.3), d - 1)) if r in ('by', 'of', 'to', 'with', 'in') else ''
        x = self.r.random()
        if x < .4: return ' that ' + self.vp(k, 's', self.chance(.3), d - 1)
        facts = [(p, a, b) for p, sg in [*self.w.fixed.items(), *self.w.states.items()] for a, b in sg if b and b != 'claim' and self.w.fits((k,), a)]
        if x < .6 and any(f[0] == 'have' for f in facts): return ' with ' + self.np(next(f[2] for f in facts if f[0] == 'have'), False, d - 1)
        vs = [v for v in self.w.verbs.values() if 'of' in v.roles and 'by' in v.roles and self.w.fits((k,), v.roles['of'])]
        if vs: v = self.r.choice(vs); return ' that %s %s' % (self.np(v.roles['by'], False, 0), self.form(v.base, self.pick('s', 'past')))
        return ''
    def form(self, b, f):
        for c in ('Vt.', 'Vi.', 'Vs.'):
            for ws, vs in self.w.forms.get(c + f, {}).items():
                if b in vs: return ' '.join(ws)
    def when(self, d=1, neg=False):
        ev = [k for k in self.w.kinds if self.w.is_a(k, 'event') and k not in ('event', 'lasting event')]; long = [k for k in ev if self.w.is_a(k, 'lasting event')]
        if self.chance(.45): return self.pick('during', 'during', 'during', 'outside', 'throughout') + ' ' + self.np(long, neg, d)
        x = self.np([k for k in ev if k not in long] if self.chance(.6) else long, neg, d, self.pick('the', 'a', 'any' if neg else 'a')); k = x.split(' ', 1)[1]
        if any(k.startswith(l) for l in long): x = self.pick('the start of ', 'the end of ') + x
        return self.pick('within 10 s after ', 'within 10 s after ', 'after ', 'before ', 'at least 200 ms after ', 'at most 3 s before ') + x
    def count(self): return self.pick('exactly once', 'at least twice', 'at most 2 times', 'more than once', 'fewer than 3 times')
    def vp(self, k, f, neg=False, d=1):
        w = self.w; st = [(p, a, b) for p, sg in [*w.states.items(), *w.fixed.items()] for a, b in sg if b != 'claim' and w.fits((k,), a)]; vs = [v for v in w.verbs.values() if v.subject in v.roles and w.fits((k,), v.roles[v.subject])]
        psv = [v for v in w.verbs.values() if v.subject == 'by' and 'of' in v.roles and w.fits((k,), v.roles['of'])]; x = self.r.random(); be = {'base': 'be', 's': 'is', 'past': 'was'}[f]
        if st and (x < .35 or not vs and not psv):
            p, a, b = self.r.choice(st); adv = self.pick('', '', 'already ', 'then ', 'always '); verb = self.form(p, f) if self.w.shape.get(p) else None
            s = '%s%s' % (adv, verb) if verb else '%s %s%s' % (be, adv, p)
            return s + (' ' + self.np(b, neg, d) if b else '') + (' ' + self.pick('throughout ', 'at the end of ', 'during ') + self.np(('lasting event',), neg, 0) if not adv and self.chance(.5) else '')
        if psv and (x < .55 or not vs): v = self.r.choice(psv); return '%s %s%s%s' % (be, self.form(v.base, 'pp'), ' by ' + self.np(v.roles['by'], neg, d) if self.chance(.6) else '', self.tail(v, neg, d))
        if not vs: return be + ' ' + an(self.kind((k,)))
        v = self.r.choice(vs); return self.form(v.base, f) + (' ' + self.np(v.roles['of'], neg, d) if 'of' in v.roles and v.subject != 'of' else '') + self.tail(v, neg, d)
    def tail(self, v, neg, d):
        s = ''.join(' %s %s' % (r, self.np(ks, neg, 0)) for r, ks in v.roles.items() if r not in ('by', 'of') and self.chance(.7)); x = self.r.random()
        if d and x < .5: s += ' ' + self.when(1 if self.chance(.3) else 0, neg)
        if d and self.chance(.2): s += ' ' + self.count()
        return s
    def body(self, d=1):
        w = self.w; ks = [k for k in w.kinds if (k,) in w.forms['Noun.sg'] and k != 'thing' and not w.is_a(k, 'event') and k not in ('person', 'place')]; k = self.r.choice(ks); x = self.r.random()
        if x < .12: e = self.kind([v.kind for v in w.verbs.values()]); return self.np((e,), False, d, self.pick('every', 'no')).replace('no ', 'every ', 1) + self.pick(' must happen ', ' must come ', ' must be ') + self.when(d)
        if x < .2: return 'there must be ' + self.np((k,), False, 1, self.pick('a', 'at least 2', 'exactly 1', 'at most 1'))
        if x < .3: return 'no ' + k + (self.described(k, d) if self.chance(.3) else '') + ' may ' + self.vp(k, 'base', True, d)
        if x < .36: return 'only %s may %s' % (self.np((k,), False, 0, self.pick(None, 'a')), self.vp(k, 'base', self.chance(.5), d))
        s = self.np((k,), False, d, self.pick('every', 'every', 'the', None, None))
        for n, a in w.names.items():
            if s == n: k = a[0]
        if x < .55: return s + self.pick(' must not ', ' must never ') + self.vp(k, 'base', True, d)
        if x < .7: return s + ' ' + self.vp(k, 'past', False, d)
        return s + ' must ' + self.vp(k, 'base', False, d)
    def sentence(self):
        x = self.r.random(); w = self.w; self.seen = []; k = self.r.choice([k for k in w.kinds if (k,) in w.forms['Noun.sg'] and k != 'thing' and not w.is_a(k, 'event') and k not in ('person', 'place')])
        if x < .08:
            s = self.pick('which %s ' % k, 'how many %s ' % ' '.join(next(p for p, v in w.forms['Noun.pl'].items() if k in v))) + self.vp(k, 'past', False, 1) + '?'
        elif x < .5: s = self.body() + '.'
        elif x < .8: s = '%s %s %s, %s.' % (self.pick('when', 'when', 'when', 'if', 'while'), self.np((k,), False, 0, self.pick('a', 'a', None)), self.vp(k, 's', False, 0), self.body(1))
        elif x < .85: s = 'at %s, %s.' % (self.pick('every moment', 'the end of every ' + self.kind(('lasting event',))), self.body())
        elif x < .9: s = 'there is a %s %s %s.' % (self.kind(('lasting event',)), self.pick('X such that', 'during which'), self.body())
        else: s = '%s, %s.' % (self.when(0), self.body(0))
        return s[0].upper() + s[1:]
VARS = {}
class Noted(meaning.Meaning):   # remembers where in the sentence each variable came from
    def var(self, *a, **k): v = meaning.Meaning.var(self, *a, **k); VARS[v] = self.vars[v]; return v
reading.Meaning = Noted
def turned_round(f, outer=()):
    """Quantifiers that are wider than one that comes before them, where the order matters"""
    if not isinstance(f, tuple) or not f or f[0] == 'q' and any(g[0] == 'overlap' or g[0] == 'not' and g[1][0] == 'overlap' for g in f[4:]): return []       # 'outside every ...' is about one event wherever it stands
    out = []
    if f[0] == 'q' and not VARS[f[2]].hidden and VARS[f[2]].pos:
        v = VARS[f[2]]; out = [(o.noun, v.noun) for q, o in outer if o.pos > v.pos and (q != f[1] or q not in ('all', 'ex'))]; outer += ((f[1], v),)
    return out + [x for g in f for x in turned_round(g, outer)]
def history(rng, doc, many=7):
    w = doc.words; things = {}; n = rng.randint(0, 2)
    for k in w.kinds:
        if k in ('thing', 'person', 'place', 'claim') or w.is_a(k, 'event'): continue
        for i in range(rng.randint(0, n)): things['%s %d' % (k, i)] = (k,)
    def pick(ks, evs): return rng.choice([x for x, a in [*w.names.items(), *things.items()] if w.fits(a, ks)] + [e.id for e in evs if w.fits((e.kind,), ks)] or [None])
    evs = []
    for i in range(rng.randint(0, many)):
        k = rng.choice([k for k in w.kinds if w.is_a(k, 'event') and k not in ('event', 'lasting event')]); t = rng.choice([0, 100, 200, 5000, 3600000]) + i; roles = {r: pick(ks, evs) for r, ks in w.event_roles.get(k, {}).items()}
        if None in roles.values(): continue
        evs.append(Event('%s %d' % (k, i), k, (t, 0), (t + (rng.choice([3, 200]) if w.is_a(k, 'lasting event') else 0), 0), i, **roles))
    def facts(table):
        out = []
        for p, sigs in table.items():
            for a, b in sigs:
                if b == 'claim': continue
                for _ in range(rng.randint(0, 2)):
                    x, y = pick(a, evs), b and pick(b, evs)
                    if x and (y or not b): out.append((p, x, y))
        return out
    doc.fixed, doc.begin = set(), facts(w.states); return doc.run(evs, things, facts(w.fixed))
def work(args):
    seed, seconds, solver = args; rng = random.Random(seed); end = time.time() + seconds; n = collections.Counter(); bad = []; docs = [Document(LOGS), Document(HOUSE)]; seen = set()
    if solver: import z3; from meaninglore import solve
    while time.time() < end:
        d = rng.choice(docs); w = d.words
        try: s = Typed(rng, w).sentence() if rng.random() < .85 else sentence(rng, w)
        except (LookupError, StopIteration): continue
        if s in seen or len(s.split()) > 40: continue
        seen.add(s); n['sentences'] += 1; start = 'QUESTION' if s.endswith('?') else 'CLAIM'
        try: rs, _ = readings(w, s, start)
        except Refused as e:
            n['refused'] += 1
            continue
        except RecursionError: raise
        except Exception: bad.append((s, traceback.format_exc()[-600:])); continue
        try:
            if len(rs) > 1:
                n['several readings'] += 1
                for r in rs:
                    if r.its or not r.plain: n['readings brackets cannot show'] += not r.plain; continue
                    n['bracketings'] += 1; back, _ = readings(w, r.text, start)
                    if len(back) != 1 or canon(back[0].formula) != canon(r.formula): bad.append((s, 'brackets', r.text, len(back)))
                continue
            f = rs[0].formula; t = turned_round(f)
            if t: bad.append((s, 'the order of the sentence is not the order of the formula', t))
            if rs[0].opens: n['refused'] += 1; continue
            n['accepted'] += 1; Say(w).of(f)
            if start == 'QUESTION':
                for _ in range(3): d.history = history(rng, d); d.answer(rs[0])
                continue
            hs = [history(rng, d) for _ in range(12)]; vs = [h.true(f) for h in hs]; n['judged both ways'] += len(set(vs)) == 2
            if solver and rng.random() < .3 and '2026' not in s:
                d.fixed, d.begin = set(), []
                x = solve.World(d, [f], 1); z = solve.solver(3); z.set('random_seed', rng.randrange(1000)); z.add(x.wf['they'] + x.wf['we']); said = x.true(f)
                for _ in range(3):          # any history of the solver's, whatever it says about the sentence
                    z.push(); z.add([v if v.sort() == z3.BoolSort() else v > rng.choice([0, 0, 100]) for v in rng.sample(x.vars['they'], min(3, len(x.vars['they'])))])
                    if str(z.check()) != 'sat': z.pop(); n['solver histories refused'] += 1; continue
                    m = z.model(); n['solver histories'] += 1; h = x.history(m)
                    if z3.is_true(m.eval(said, model_completion=True)) != h.true(f): bad.append((s, 'the solver misjudges a history', *solve.tell(d, h)))
                for want in (True, False):
                    g = f if want else ('not', f); x = solve.World(d, [f], 1); z = solve.solver(3); z.add(x.wf['they'] + x.wf['we'] + [x.true(g)]); a = str(z.check()); n['solver ' + a] += 1
                    if a == 'sat' and x.history(z.model()).true(f) != want: bad.append((s, 'the solver and the evaluator disagree', want, *solve.tell(d, x.history(z.model()))))
        except Exception: bad.append((s, traceback.format_exc()[-600:]))
    return n, bad
if __name__ == '__main__':
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 40; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    try: import z3; solver = True
    except ImportError: solver = False; print('z3-solver is not installed, so the solver part is skipped')
    with multiprocessing.get_context('fork').Pool(CPUS) as pool: out = pool.map(work, [(seed * 100 + i, secs, solver) for i in range(CPUS)])
    n = sum((x[0] for x in out), collections.Counter()); bad = [b for x in out for b in x[1]]
    for k, v in n.items(): v and print('%7d %s' % (v, k))
    print(len(bad), 'problems')
    one = {}
    for b in sorted(bad, key=lambda b: len(b[0])): one.setdefault(b[-1] if len(b) == 2 else b[1], []).append(b)
    for b in [b for bs in one.values() for b in bs[:4]]: print('-', *b, sep='\n    ')
    sys.exit(bool(bad))
