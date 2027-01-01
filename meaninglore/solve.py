"""Questions about the rules themselves, answered with the Z3 solver over small worlds: a few things and events of each kind.

  trap      Can the others behave so that whoever has to keep the rules no longer can? If so, the rules clash.
  follows   Does one rule already follow from the others?
A "no" only covers worlds up to the size that was tried. A "yes" comes with an example history, which can be checked without the solver.
Assumed of every world: a thing in a role exists; what an event is about isn't later than the event; two events that start and end
the same state, or set and change the same amount, don't fall on the same moment; what lasts has some length. If the document has a START, the states begin as it says,
and otherwise in whatever way the others choose. An amount that START doesn't give is chosen by whoever causes the event, and by the
others for a thing (for one that events change, at the start); it is never below 0, unless the word list says it can be. Scene numbers and dates aren't supported here."""
import functools, itertools, math, re, time, z3
from fractions import Fraction
from .words import Problem, exact
from .model import Event, INF
from .meaning import TRUE, KNOWING
from .resolve import sub
from .say import Say

def known(x): return x if isinstance(x, bool) else {1: True, -1: False}.get(z3.Z3_get_bool_value(x.ctx_ref(), x.as_ast()))
def join(xs, stop, f):          # leaves out what is settled, so that a story with everything given stays small
    out = []
    for x in xs[0] if len(xs) == 1 and not isinstance(xs[0], (bool, z3.ExprRef)) else xs:
        k = known(x)
        if k is stop: return z3.BoolVal(stop)
        if k is None: out.append(x)
    return z3.BoolVal(not stop) if not out else out[0] if len(out) == 1 else f(out)
def pick(xs):                   # the number whose condition holds, or 0
    out = z3.RealVal(0)
    for c, n in xs: out = z3.If(c, n, out) if known(c) is None else n if known(c) else out
    return out
def And(*xs): return join(xs, False, z3.And)
def Or(*xs): return join(xs, True, z3.Or)
def Not(x): return z3.Not(x) if known(x) is None else z3.BoolVal(not known(x))
def Implies(x, y): return Or(Not(x), y)
OPS = {'=': lambda x, y: x == y, '<=': lambda x, y: x <= y, '>=': lambda x, y: x >= y, '>': lambda x, y: x > y, '<': lambda x, y: x < y}       # not the evaluator's table: the tests compare the two
def walk(f):
    yield f
    for c in f:
        if sub(c): yield from walk(c)
def of_kinds(words, f):
    """kind -> how many of it the formula talks about"""
    out = {}; many = lambda q: 2 if q[0] == 'share' else q[1] + 1 if isinstance(q, tuple) else 1
    def go(x, over):        # over: the quantifiers around x
        if x[0] == 'q' and x[3] != 'moment':
            over = [*over, (x[3], many(x[1]))]
            for k in {j for j, _ in over} | {k for k in words.kinds if words.is_a(k, x[3]) and x[3] not in ('thing', 'event', 'lasting event')}: out[k] = max(out.get(k, 1), sum(n for j, n in over if words.is_a(j, k) or words.is_a(k, j)))         # "every 2 songs", "must not sing after a song": there have to be two different ones
            named = {y[2 - i][1] for y in walk(x) if y[0] == 'is' for i in (0, 1) if y[1 + i] == ('v', x[2]) and y[2 - i][0] == 'name'}         # "every guard that is not Ana": there has to be one
            if named: out[x[3]] = max(out[x[3]], sum(n for j, n in over if words.is_a(j, x[3]) or words.is_a(x[3], j)) + sum(words.fits(ks, (x[3],)) for ks in words.names.values()))
        if x[0] == 'agg' and x[4] != 'moment': out[x[4]] = max(out.get(x[4], 1), 2)
        if x[0] == 'cmp': # "at most 2 doors" needs 3 to go wrong
            num = lambda t: num(t[1]) + num(t[2]) if t[0] == 'plus' else num(t[1]) + [abs(t[2])] if t[0] == 'times' else [abs(t[1])] if t[0] == 'num' else []; most = 1 + max(map(math.ceil, num(x[2]) + num(x[3])), default=1); deep = {}
            for y in walk(x):
                if y[0] != 'agg' or y[2] != 'count': continue
                out[y[4]] = max(out.get(y[4], 1), most)
                for z in walk(y[5]):
                    if z[0] == 'q' and z[3] != 'moment': deep[z[3]] = deep.get(z[3], 0) + most         # an opening for each door, on both sides
            for k, n in deep.items(): out[k] = max(out.get(k, 1), n)
        if x[0] == 'isa': out.setdefault(x[2], 1)
        for c in x: sub(c) and go(c, over)
    go(f, []); return out

class World:
    def __init__(self, doc, formulas, size=1, controls=(), tag='w', ours=0):
        # ours: how many extra events of each kind 'we' can use, so that a clash isn't just a lack of room
        self.doc, self.w, self.tag, self.controls = doc, doc.words, tag, controls; w = self.w; self.effects = doc.effects
        self.vars = {'they': [], 'we': []}; self.wf = {'they': [], 'we': []}; self.bools = {}; self.obj = {}
        need = {}; facts = set(); sizes = {x[1] for f in formulas for x in walk(f) if x[0] in ('amount', 'agg') and x[1] in w.amounts}        # sizes: the amounts that matter
        for f in formulas:
            for k, n in of_kinds(w, f).items(): need[k] = max(need.get(k, 0), n)
            facts |= {x[1] for x in walk(f) if x[0] in ('holds', 'that')}
        # events that change a state in question, and whatever fills a role
        while True:
            more = dict(need); known = len(facts) + len(sizes)
            for k, fx in self.effects.items():
                if any(f[1] in facts and what != 'needs' for what, f in fx) or any(a in sizes for _, a, _, _ in doc.changes[k]): more.setdefault(k, 1)
            for k in list(more):
                for sk in w.kinds:
                    if w.is_a(sk, k) and sk in w.event_roles:
                        for ks in w.event_roles[sk].values():
                            for r in ks: more.setdefault(r, 1)
                        facts |= {x[1] for _, f in self.effects.get(sk, ()) if not f[0] for x in (f, *(y for y in walk(f[3] or ()) if y[:1] == ('that',)))}; sizes |= {b for _, a, _, n in doc.changes.get(sk, ()) for b in ((a, n[0]) if isinstance(n, tuple) else (a,))}
            if more == need and len(facts) + len(sizes) == known: break
            need = more
        self.sizes = {}
        for k in w.kinds:
            if k in ('event', 'lasting event', 'thing') or not any(w.is_a(k, n) and n not in ('thing', 'event', 'lasting event') for n in need): continue
            self.sizes[k] = max([size] + [c for n, c in need.items() if w.is_a(k, n)])
        self.things = [dict(id=n, kinds=ks, p=z3.BoolVal(True)) for n, ks in w.names.items()]; self.events = []
        for k, n in self.sizes.items():
            if not w.is_a(k, 'event'):
                named = sum(k in ks for ks in w.names.values())         # the names count too
                for i in range(n):
                    if i < n - named: id = '%s %d' % (k, i + 1); self.things.append(dict(id=id, kinds=(k,), p=self.new('they', z3.Bool, id)))
        mine = lambda o: o['id'] in controls or any(w.is_a(x, c) for x in o['kinds'] for c in controls)
        more = []
        def event(name, side, by): return dict(id=name, kinds=(k,), side=side, by={does: by} if by else {})
        for k, n in self.sizes.items():
            if not w.is_a(k, 'event'): continue
            does = w.verb_of[k].subject if k in w.verb_of else 'by'; by = [o for o in self.things if w.fits(o['kinds'], w.event_roles.get(k, {}).get(does, ()))]; us = [o for o in by if mine(o)]; them = [o for o in by if not mine(o)]
            for i in range(n):          # 'we' are the ones that have to keep the rules. What both can do gets events of each
                if us: self.events.append(event('%s %d' % (k, i + 1), 'we', us))
                if them or not us: self.events.append(event('%s %d%s' % (k, i + 1, ' (other)' if us else ''), 'they', them))
            if us: more += [event('%s %d' % (k, i + 1), 'we', us) for i in range(n, n + (ours if isinstance(ours, int) else max(ours.get(k, 0) - n, 0)))]
        self.events += more
        for e in self.events:
            e['cand'] = {r: (e['by'].get(r) or [o for o in self.things if w.fits(o['kinds'], ks)]) + [o for o in self.events if o is not e and w.fits(o['kinds'], ks) and not (r in e['by'] and e['side'] == 'we')] for r, ks in w.event_roles.get(e['kinds'][0], {}).items()}
        for e in self.events:
            s = e['side']; k = e['kinds'][0]; e['p'] = self.new(s, z3.Bool, e['id']); e['t'] = e['end'] = self.new(s, z3.Int, e['id'] + ' t'); self.wf[s].append(e['t'] >= 0)
            if w.is_a(k, 'lasting event'): e['end'] = self.new(s, z3.Int, e['id'] + ' end'); self.wf[s].append(e['end'] > e['t'])
        self.needy = []         # (event of theirs, what has to be so for it to happen, and can be up to us)
        for e in self.events:
            s = e['side']; e['roles'] = {}
            for r, os in e['cand'].items():
                v = self.new(s, z3.Int, e['id'] + ' ' + r); e['roles'][r] = (os, v); self.wf[s].append(And(v >= 0, v < max(len(os), 1)))
                z = Implies(e['p'], Or([And(v == j, o['p'], *([o['t'] <= e['t']] if 't' in o else [])) for j, o in enumerate(os)])); (self.needy.append((e, z)) if s == 'they' and any(o.get('side') == 'we' for o in os) else None); self.wf[s].append(z)
        self.loose = [*self.wf['we']]          # what is so of ours in any case, without what they need
        self.amounts = {}
        for a in [w.amounts[a] for a in w.amounts if a in sizes]:
            for o in self.things + self.events:
                if not w.fits(o['kinds'], a.kinds): continue
                told = next((n for _, name, x, n in doc.sizes if name == a.name and (x[1] == o['id'] if x[0] == 'name' else w.fits(o['kinds'], (x[1],)))), None); s = o.get('side', 'they')
                self.amounts[a.name, o['id']] = v = self.new(s, z3.Real, '%s %s' % (a.name, o['id'])) if told is None else z3.RealVal(told)
                if told is None and not a.negative: self.wf[s].append(v >= 0)
        self.link()
        for (what, p), es in self.src.items():      # no start and end of one state at the same moment
            if what == 'ends':
                for (a, f), (b, g) in itertools.product(es, self.src.get(('starts', p), ())):
                    same = [And(gx, gy, gu, gv) for x, gx in self.choices(f[2], a) for y, gy in self.choices(f[3], a) for u, gu in self.choices(g[2], b) if self.same(x, u) for v, gv in self.choices(g[3], b) if self.same(y, v)]
                    if a is not b and same: self.wf['we' if 'we' in (a['side'], b['side']) else 'they'].append(Implies(And(a['p'], b['p'], Or(same)), a['end'] != b['end']))
        for (a, x), es in self.moves.items():       # setting an amount and changing it don't fall on the same moment, and it doesn't get below 0
            for (e, how, g, _), (o, _, h, _) in itertools.product(es, es):
                if how == 'sets' and e is not o: self.wf['we' if 'we' in (e['side'], o['side']) else 'they'].append(Implies(And(g, h), e['end'] != o['end']))
        needs = [(e, z) for e in self.events for _, z in self.needs(e)]; self.needy += [(e, z) for e, z in needs if e['side'] == 'they']
        for e, z in needs: self.wf[e['side']].append(z)
    def needs(self, e):         # [(a fact that e needs, or an amount that it may not take below 0; is that all right?)]
        return [(fact, Implies(e['p'], z)) for what, f in self.effects.get(e['kinds'][0], ()) if what == 'needs' for fact, z in self.facts(f, e, (e['t'], 0))] + [(x, Implies(g, self.enough(*x, e))) for x in self.moves for o, g in self.lowered(*x) if o is e]
    def alone(self, kinds=()):  # what the others do has to be possible if we do nothing, or only something of these kinds
        idle = [(e['p'], z3.BoolVal(False)) for e in self.events if e['side'] == 'we' and e['kinds'][0] not in kinds]; return [z3.substitute(z, idle) for _, z in self.needy] if idle else []
    def waited(self, good):     # good: we keep the rules. Is that so without counting on something of theirs that we made impossible? They can wait until we have done what it takes
        them = [e for e in self.events if e['side'] == 'they']; gone = [(e['p'], z3.BoolVal(False)) for e in them]
        def off(e):             # it can't happen, and neither can the same with another event of ours in its place: they see which one we make
            no = Or(Not(z) for x, z in self.needy if x is e); out = [no]
            for os, v in e['roles'].values():
                us = [j for j, o in enumerate(os) if o.get('side') == 'we']; out += [Implies(Or(v == j for j in us), z3.substitute(no, (v, z3.IntVal(i)))) for i in us]
            return And(out)
        return Or(And(good, *[z for _, z in self.needy]), And(z3.substitute(good, gone), *[Implies(e['p'], And(off(e), *[Implies(o['p'], o['end'] < e['t']) for o in self.events if o['side'] == 'we'])) for e in them]))
    def facts(self, f, e, m):   # what an event needs, or what a scene says: [(the fact, does it hold at m?)]
        past = lambda y: self.past(y['end'], m) if f[4] and f[3][0] == 'every' and 'end' in y and f[1].split()[0] in KNOWING else True         # "knows every opening": every one so far
        return [((f[1], self.key(x), self.key(y)), Implies(And(gx, gy, y is None or past(y)), h if f[4] else Not(h))) for x, gx in self.choices(f[2], e) for y, gy in self.choices(f[3], e) for h in [self.fixed(f[1], x, y) if f[0] else self.holds(f[1], x, y, m)]]
    def link(self):             # what the events do
        self.points = [(e['p'], x) for e in self.events for x in ([e['t'], e['end']] if e['end'] is not e['t'] else [e['t']])]; self.src = {}; self.found = {}; self.levels = {}; self.sos = {}; self.all_points = self.points
        for e in self.events:
            for what, f in self.effects.get(e['kinds'][0], ()): self.src.setdefault((what, f[1]), []).append((e, f))
        self.moves = {}         # (amount, thing) -> [(event, how, when it happens to this thing, by how much or to what)]
        for e in self.events:
            for how, a, who, n in self.doc.changes.get(e['kinds'][0], ()):
                for x, g in self.choices(who, e):
                    if (a, x['id']) not in self.amounts: continue
                    by = z3.RealVal(n) if not isinstance(n, tuple) else pick([(c, self.amounts[n[0], y['id']]) for y, c in self.choices(n[1], e) if (n[0], y['id']) in self.amounts])
                    self.moves.setdefault((a, x['id']), []).append((e, how, And(e['p'], g), by))
    def level(self, *at):
        if at not in self.levels: self.levels[at] = self.level_(*at)
        return self.levels[at]
    def level_(self, a, x, m):      # the amount at the moment m: [(number, when it is that)]. Since the last time it was set, everything that raised or lowered it counts
        es = [(e, how, And(g, self.past(e['end'], m)), n) for e, how, g, n in self.moves.get((a, x), ())]; sets = [(e, g, n) for e, how, g, n in es if how == 'sets']; out = []
        for e0, g0, n0 in [(None, z3.BoolVal(True), self.amounts[a, x]), *sets]:
            later = lambda e: True if e0 is None else e['end'] > e0['end']
            guard = And(g0, *[Not(And(g, later(e))) for e, g, _ in sets if e is not e0])
            if known(guard) is not False: out.append((z3.Sum([n0] + [pick([(c, n if how == 'raises' else -n)]) for e, how, g, n in es if how != 'sets' for c in [And(g, later(e))] if known(c) is not False]), guard))
        return out
    def lowered(self, a, x): return [] if self.w.amounts[a].negative else [(e, g) for e, how, g, _ in self.moves.get((a, x), ())]
    def enough(self, a, x, e): return And(Implies(g, n >= 0) for n, g in self.level(a, x, (e['end'], 1)))
    first = z3.IntVal(-1)       # before every event
    def at_first(self, p, x, y):
        if self.doc.start is not None: return z3.BoolVal(self.given(p, x, y))
        if y and 'end' in y and p.split()[0] in KNOWING: return z3.BoolVal(False)          # nothing has happened yet
        b = self.bool('first', p, self.key(x), self.key(y)); return Or(b, self.at_first(p[:-3], x, y)) if p.endswith(' of') and p[:-3] in KNOWING and p[:-3] in self.w.states else b         # who knows it knows of it
    def new(self, side, sort, name): v = sort('%s:%s' % (self.tag, name)); self.vars[side].append(v); return v
    def bool(self, *key):           # a fact nothing decides: the others choose it
        if key not in self.bools: self.bools[key] = self.new('they', z3.Bool, repr(key))
        return self.bools[key]
    def in_order(self):             # call it once every formula is built
        """Events of ours that nothing the others choose can name are interchangeable: only one order of them has to be tried"""
        said = ' '.join(repr(k) for k in self.bools); named = {o['id'] for e in self.events if e['side'] == 'they' for os in e['cand'].values() for o in os}
        free = [e for e in self.events if e['side'] == 'we' and e['id'] not in named and repr(e['id']) not in said]; out = []
        for k in {e['kinds'] for e in free}:
            es = [e for e in free if e['kinds'] == k]; out += [And(Implies(b['p'], a['p']), a['t'] <= b['t']) for a, b in zip(es, es[1:])]
        return out
    # ---- facts
    def key(self, x): return x['id'] if isinstance(x, dict) else None if x is None else ('that', x[1], self.key(x[2]), self.key(x[3]), x[4])
    def same(self, x, y): return self.key(x) == self.key(y)
    def those(self, kind): return [o for o in self.things + self.events if self.w.fits(o['kinds'], (kind,))]
    def choices(self, a, e):        # what an argument of an effect can be: [(thing, when)]
        if a is None: return [(None, True)]
        if a[0] == 'name': return [(o, o['p']) for o in self.things + self.events if o['id'] == a[1]]
        if a[0] == 'self': return [(e, True)]
        if a[0] == 'role': os, v = e['roles'][a[1]]; return [(o, v == j) for j, o in enumerate(os)]
        if a[0] == 'that': return [(('that', a[1], x, y, a[-1]), And(gx, gy)) for x, gx in self.choices(a[2], e) for y, gy in self.choices(a[3], e)]
        return [(o, o['p']) for o in self.those(a[1])]
    def fixed(self, p, x, y):
        k = (p, self.key(x), self.key(y)); return z3.BoolVal(True) if self.given(p, x, y) else self.bool('fixed', *k)
    def given(self, p, x, y):       # does START say so?
        return any(f[1] == p and all(any(self.same(a, z) for a, _ in self.choices(b, None)) for b, z in ((f[2], x), (f[3], y))) for f in self.doc.start or ())
    def hits(self, what, p, x, y):  # events that start or end this very fact
        k = what, p, self.key(x), self.key(y)
        if k not in self.found:
            es = [(e, [And(gx, gy) for a, gx in self.choices(f[2], e) if self.same(a, x) for b, gy in self.choices(f[3], e) if self.same(b, y)]) for e, f in self.src.get((what, p), ())]
            known = lambda e: y['t'] <= e['end'] if y and 'end' in y and p.split()[0] in KNOWING else True         # who learns of every opening doesn't learn of the next one
            self.found[k] = [(e, And(e['p'], Or(g), known(e))) for e, g in es if g]
        return self.found[k]
    def holds(self, p, x, y, m):
        if y and 'end' in y and p.endswith(' of') and p[:-3] in KNOWING and not self.w.takes(self.w.states[p], x['kinds'], y['kinds'], self.w.fits): return z3.BoolVal(False)         # the word list has no such line
        ends = self.hits('ends', p, x, y)
        def lasts(t, e0): return And([Not(And(g, self.past(e['end'], m), e['end'] > t)) for e, g in ends if e is not e0])
        known = self.past(y['end'], m) if y and 'end' in y and p.split()[0] in KNOWING else True         # what is still to come isn't known
        if p in KNOWING and isinstance(y, tuple):           # nobody knows what isn't so: it has to be so from the learning on
            def so(at):
                k = self.key(y), at
                if k not in self.sos: z = self.fixed(*y[1:4]) if y[1] in self.w.fixed else self.holds(*y[1:4], at); self.sos[k] = z if y[4] else Not(z)
                return self.sos[k]
            since = lambda t: And(so(m), *[Implies(And(q, t <= a, self.past(a, m)), so((a, 1))) for q, a in self.all_points])
            return Or(And(self.at_first(p, x, y), lasts(self.first, None), so((self.first, 1)), since(self.first)), *[And(g, self.past(e['end'], m), lasts(e['end'], e), since(e['end'])) for e, g in self.hits('starts', p, x, y)])
        return And(known, Or(And(self.at_first(p, x, y), lasts(self.first, None)), *[And(g, self.past(e['end'], m), lasts(e['end'], e)) for e, g in self.hits('starts', p, x, y)]))
    # ---- moments: (point, 0 just before or 1 just after), or 'now'
    def past(self, t, m): return z3.BoolVal(True) if m == 'now' else t < m[0] if m[1] == 0 else t <= m[0]
    def moment(self, t, g):
        return 'now' if t[0] == 'now' else g[t[1]]
    def reaches(self, t, lo): return t >= lo          # does the moment after the point t last beyond lo? Here lo is always a point itself
    def near(self, m, e): return {'prior': (e['t'], 0), 'post': (e['end'], 1), 'at': (e['t'], 1) if m[1][1] == 'start' else (e['end'], 0)}[m[0]]
    def times(self, m, g): return [(self.moment(m, g), True)] if m[0] in ('v', 'now') else [(self.near(m, e), c) for e, c in self.term(m[1], g)]
    # ---- terms. Roles are settled by cases: k is called for every choice
    def terms(self, ts, g, k):
        def go(i, got, guard):
            if i == len(ts): return [And(*guard, k(*got))]
            return [r for x, c in self.term(ts[i], g) for r in go(i + 1, got + [x], guard + [c])]
        return Or(go(0, [], []))
    def term(self, t, g):
        if t is None: return [(None, True)]
        if t[0] == 'v': return [(g[t[1]], True)]
        if t[0] == 'name': return [(o, True) for o in self.things if o['id'] == t[1]]
        if t[0] == 'role': return [(o, And(c, e['roles'][t[1]][1] == j)) for e, c in self.term(t[2], g) if t[1] in e['roles'] for j, o in enumerate(e['roles'][t[1]][0])]
        if t[0] == 'that': return [(('that', t[1], x, y, t[4]), And(c, d)) for x, c in self.term(t[2], g) for y, d in self.term(t[3], g)]
        if t[0] == 'num': return [(z3.RealVal(t[1]), True)]
        if t[0] == 'agg':
            if t[4] == 'moment': return self.spell(t, g)
            if t[6:]: return [(n, And(c, d)) for m, c in self.times(t[6], g) for n, d in self.pool(t, g, m)]
            return self.pool(t, g)
        if t[0] == 'plus': return [(n + m, And(c, d)) for n, c in self.term(t[1], g) for m, d in self.term(t[2], g)]
        if t[0] == 'times': return [(n * z3.RealVal(t[2]), c) for n, c in self.term(t[1], g)]
        if t[0] == 'amount' and t[3:]: return [(n, And(c, d, h)) for x, c in self.term(t[2], g) if (t[1], x['id']) in self.amounts for m, d in self.times(t[3], g) for n, h in self.level(t[1], x['id'], m)]
        if t[0] == 'amount': return [(x['end'] - x['t'] if t[1] == 'lasts' else self.amounts[t[1], x['id']], c) for x, c in self.term(t[2], g) if t[1] == 'lasts' or (t[1], x['id']) in self.amounts]
        if t[0] == 'edge': return [({'id': (t[1], e['id']), 't': e['t' if t[1] == 'start' else 'end'], 'end': e['t' if t[1] == 'start' else 'end']}, c) for e, c in self.term(t[2], g)]
        raise Problem("the solver doesn't know scene numbers, dates and times of day")
    def inside(self, g, v, o, a): return {**g, v: o}            # a: when this o counts
    def spell(self, t, g):          # how long it was so within a period. What is so can only change at the points
        per = next(c[2] for c in (t[5][1:] if t[5][0] == 'and' else (t[5],)) if c[0] == 'inside' and c[1] == ('v', t[3])); least = lambda a, b: z3.If(a < b, a, b); out = []
        for es, c in [((e,), c) for e, c in self.term(per[2 if per[0] == 'next' else 1], g)] if per[0] != 'from' else [((x, y), And(c, d)) for x, c in self.term(per[1], g) for y, d in self.term(per[2], g)]:
            end = es[0]['end'] if per[0] == 'period' else es[0]['end'] + per[1] if per[0] == 'next' else es[1]['t']; ps = self.points
            if not self.controls: now = functools.reduce(lambda x, y: z3.If(And(y[0], y[1] > x), y[1], x), ps, es[0]['t']); end = least(end, now)          # up to now. For clash it goes on: nobody has to do anything more
            good = [And(p, a >= es[0]['t' if per[0] == 'period' else 'end'], a < end, self.true(t[5], {**g, t[3]: (a, 1)})) for p, a in ps]
            size = []
            for i, (p, a) in enumerate(ps):         # until the next point, or the end. Of points that fall together, the first one counts
                until = end
                for q, b in ps: until = z3.If(And(q, b > a), least(b, until), until)
                size.append(z3.If(And(good[i], *[Not(And(q, b == a)) for q, b in ps[:i]]), until - a, z3.IntVal(0)))
            if t[2] == 'total': out.append((z3.ToReal(z3.Sum(size + [z3.IntVal(0)])), c)); continue
            most = z3.IntVal(0)
            for i, (p, a) in enumerate(ps):         # the stretch that starts here
                stop = end
                for k, (r, d) in enumerate(ps): stop = z3.If(And(r, d > a, d < stop, Not(good[k])), d, stop)
                most = z3.If(And(good[i], stop - a > most), stop - a, most)
            out.append((z3.ToReal(most), c))
        return out
    def pool(self, t, g, m=None):   # an average or a total: [(number, when it is that)]
        if t[2] == 'count': return [(z3.ToReal(z3.Sum([z3.If(And(o['p'], self.true(t[5], self.inside(g, t[3], o, o['p']))), 1, 0) for o in self.those(t[4])] + [z3.IntVal(0)])), True)]
        xs = [(pick([(d, n) for n, d in self.level(t[1], o['id'], m)]) if m else self.amounts[t[1], o['id']], And(o['p'], self.true(t[5], {**g, t[3]: o}))) for o in self.those(t[4])]
        total = z3.Sum([z3.If(c, a, z3.RealVal(0)) for a, c in xs] + [z3.RealVal(0)]); n = z3.Sum([z3.If(c, 1, 0) for _, c in xs] + [z3.IntVal(0)])
        return [(total, True)] if t[2] == 'total' else [(total / i, n == i) for i in range(1, len(xs) + 1)]        # by cases, so that nothing is divided by an unknown
    # ---- formulas
    def true(self, f, g={}):
        k = f[0]; T = lambda c: self.true(c, g)
        if k == 'true': return z3.BoolVal(True)
        if k == 'and': return And(T(c) for c in f[1:])
        if k == 'or': return Or(T(c) for c in f[1:])
        if k == 'not': return Not(T(f[1]))
        if k == 'q':
            _, q, v, kind, r, b = f
            dom = [(True, (self.first, 1))] + [(p, (t, 1)) for p, t in self.points] if kind == 'moment' else [(o['p'], o) for o in self.those(kind)]
            xs = ((And(p, self.true(r, self.inside(g, v, o, p))), o) for p, o in dom); xs = ((a, self.true(b, self.inside(g, v, o, a))) for a, o in xs if known(a) is not False)
            if q == 'all': return And(Implies(a, c) for a, c in xs)
            if q == 'ex': return Or(And(a, c) for a, c in xs)
            xs = list(xs)
            if q[0] == 'share': n, all_ = (z3.Sum([z3.If(x, 1, 0) for x in ys] + [z3.IntVal(0)]) for ys in ([And(a, c) for a, c in xs], [a for a, _ in xs])); p = Fraction(q[2]); return Or(all_ == 0, OPS[q[1]](n * p.denominator, p.numerator * all_))
            n = z3.Sum([z3.If(And(a, c), 1, 0) for a, c in xs] + [z3.IntVal(0)]); return OPS[q[0]](n, q[1])
        if k == 'cmp': return self.terms(f[2:4], g, OPS[f[1]])
        if k == 'is': return self.terms(f[1:3], g, lambda x, y: z3.BoolVal(self.same(x, y)))
        if k == 'fills': return self.terms([('role', f[1], f[2]), f[3]], g, lambda x, y: z3.BoolVal(self.same(x, y)))
        if k == 'isa': return self.terms([f[1]], g, lambda x: z3.BoolVal(self.w.fits(x['kinds'], (f[2],))))
        if k == 'fixed': return self.terms([f[2], f[3]], g, lambda x, y: self.fixed(f[1], x, y))
        if k == 'holds':
            m = f[4]
            if m[0] in ('v', 'now'): return self.terms([f[2], f[3]], g, lambda x, y: self.holds(f[1], x, y, self.moment(m, g)))
            return self.terms([f[2], f[3], m[1]], g, lambda x, y, e: self.holds(f[1], x, y, self.near(m, e)))
        if k == 'over':
            m = f[2]
            if m[0] in ('v', 'now'): return self.terms([f[1]], g, lambda e: self.past(e['end'], self.moment(m, g)))
            return self.terms([f[1], m[1]], g, lambda e, x: self.past(e['end'], self.near(m, x)))
        if k == 'inside':
            t = self.moment(f[1], g)[0]; per = f[2]; kind = per[0]
            if kind == 'period': return self.terms([per[1]], g, lambda e: And(self.reaches(t, e['t']), t < e['end']))
            if kind == 'next': return self.terms([per[2]], g, lambda e: And(self.reaches(t, e['end']), t <= e['end'] + per[1]))
            return self.terms(per[1:], g, lambda x, y: And(self.reaches(t, x['end']), t < y['t']))
        def two(x, y):
            a, b, c, d = x['t'], x['end'], y['t'], y['end']
            if k == 'during': return And(c <= a, b <= d)
            if k == 'overlap': return And(a <= d, c <= b)
            if k == 'after': return a > d
            if k == 'before': return b < c
            if k == 'apart': pick = lambda t, x, y: (x if t else y) if isinstance(t, bool) else z3.If(t, x, y); return pick(a > c, a, c) - pick(b < d, b, d) >= f[3]
            lo, hi, way = f[3:]; near, far = (a, b) if way == 'after' else (b, a); gap = lambda p: p - d if way == 'after' else c - p
            return And(near >= c if way == 'after' else near <= d, gap(near) >= lo, z3.BoolVal(True) if hi is None else gap(far) <= hi)
        return self.terms(f[1:3], g, two)

    # ---- a model as a history
    def history(self, m, sides=('they', 'we')):
        val = lambda x: m.eval(x, model_completion=True); on = lambda x: z3.is_true(val(x)); num = lambda x: val(x).as_long()
        things = {o['id']: o['kinds'] for o in self.things if on(o['p'])}
        events = [Event(e['id'], e['kinds'][0], (num(e['t']), 0), (num(e['end']), 0), None, **{r: os[num(v)]['id'] for r, (os, v) in e['roles'].items() if os}) for e in self.events if on(e['p']) and e['side'] in sides]
        exists = set(things) | {e.id for e in events}
        known = lambda k: k is None or (known(k[2]) and known(k[3]) if isinstance(k, tuple) else k in exists)
        got = {s: [k[1:] for k, v in self.bools.items() if k[0] == s and on(v) and known(k[2]) and known(k[3])] for s in ('fixed', 'first')}
        amounts = {k: exact(val(v).as_fraction()) for k, v in self.amounts.items() if k[1] in exists}
        d = self.doc; old = d.begin
        try: d.begin = got['first']; return d.run(events, things, got['fixed'], amounts)
        finally: d.begin = old
class Point(tuple):             # a time in a story: (scene, place in the list), which is known. Differences count in scenes
    def __sub__(self, o): return self[0] - o[0]
    def __add__(self, n): return Point((self[0] + n, INF))
class Paths(World):
    """A story in which some scenes can be skipped, or are picked: everything is given but that"""
    first = Point((-INF, 0))
    def __init__(self, doc):
        w = self.w = doc.words; self.doc, self.tag, self.effects = doc, 'path', doc.effects; self.vars = {'they': [], 'we': []}; self.wf = {'they': [], 'we': []}
        self.skip = {k: z3.Bool('skip %s' % (k,)) for k in dict.fromkeys([m for i in sorted(doc.marks) for m in sorted(doc.marks[i], key=str)] + [('if', x) for c in doc.choices for x in c])}; self.play = lambda i: And(True, *[Not(self.skip[m]) for m in doc.marks.get(i, ())], *map(self.play, doc.about(i)))
        self.wf['they'] += [z3.PbEq([(Not(self.skip['if', x]), 1) for x in c], 1) for c in doc.choices]; whole = doc.play(())        # whole: both sides of every choice
        self.things = [dict(id=n, kinds=ks, p=True) for n, ks in w.names.items()]; self.events = []; by_id = {o['id']: o for o in self.things}
        for h in whole.events:
            t, end = Point(h.start), Point(h.end); e = by_id[h.id] = dict(id=h.id, kinds=(h.kind,), p=self.play(h.line), t=t, end=t if t == end else end, line=h.line); self.events.append(e)
            e['roles'] = {r: ([by_id[x]], z3.IntVal(0)) for r, x in h.roles.items()}
        self.amounts = {(a, o['id']): z3.RealVal(n) if (n := whole.amounts.get((a, o['id']))) is not None else self.new('they', z3.Real, '%s %s' % (a, o['id'])) for a in w.amounts for o in self.things + self.events if w.fits(o['kinds'], w.amounts[a].kinds)}         # one that isn't given can be anything here. The evaluator says that it's missing
        self.link()
    def at_first(self, p, x, y): return z3.BoolVal(self.given(p, x, y))
    def fixed(self, p, x, y): return z3.BoolVal(self.given(p, x, y))
    def term(self, t, g): return [(dict(id=t, t=Point((t[1], -INF)), end=Point((t[1], INF))), True)] if t is not None and t[0] == 'unit' else World.term(self, t, g)
    def reaches(self, t, lo): return Or(t >= lo, And(Not(p) for p, x in self.points if t < x <= lo))        # nothing may happen in a scene, so its start needn't be a point
    def checks(self):           # (what can fail, as in the reports; when it is all right)
        for e in self.events:
            for fact, z in self.needs(e): yield (e['line'], 'need', fact), z
        for i, (_, t, _, l) in enumerate(self.doc.scenes):
            if l[0] == 'fact':
                for fact, z in self.facts(l[1], None, (Point((t, i)), 0)): yield (i, 'claim', fact), Implies(self.play(i), z)
        for n, (_, _, f) in enumerate(self.doc.rules, 1): yield (None, n), self.true(f)
def skips(doc, seen, limit=20, most=12):
    """For everything that can fail, and that 'seen' doesn't have yet: [(what, (the labels to skip, {number of a choice: what can be picked}))], or (what, None) if the solver gave up.
    As few skipped as possible, and one for each way to pick. The caller says with the evaluator what goes wrong"""
    w = Paths(doc); todo = [(k, z) for k, z in w.checks() if k not in seen and known(z) is not True]; out = []; labels = {k: v for k, v in w.skip.items() if k[0] != 'if'}; picks = [[(x, w.skip['if', x]) for x in c] for c in doc.choices]
    among = lambda way: [Or([Not(v) for x, v in c if x in way[i]]) for i, c in enumerate(picks)]
    for k, z in todo:
        s = solver(limit); s.add(w.wf['they'] + [Not(z)]); n = 0; found = []
        while True:
            best = None; s.push()
            while (r := s.check()) == z3.sat:
                m = s.model(); on = lambda v: z3.is_true(m.eval(v)); best = [g for g, v in labels.items() if on(v)], {i: {next(x for x, v in c if not on(v))} for i, c in enumerate(picks)}
                if not best[0]: break
                s.add(z3.PbLe([(v, 1) for v in labels.values()], len(best[0]) - 1))
            s.pop(); n += 1
            if r == z3.unknown and not best or n > most: out.append((k, None))
            if not best or n > most: break
            for i, c in enumerate(picks):           # does it fail just as well with something else picked?
                for x, _ in c:
                    if x in best[1][i] or any(x in e[i] and all(best[1][j] <= e[j] for j in e if j != i) for e in found): continue         # said already
                    t = solver(limit); t.add(w.wf['they'] + [v if g in best[0] else Not(v) for g, v in labels.items()] + among({**best[1], i: {x}}) + [z])
                    if t.check() == z3.unsat: best[1][i].add(x)
            out.append((k, best)); found.append(best[1])
            if all(len(best[1][i]) == len(c) for i, c in enumerate(picks)): break
            s.add(Not(And(among(best[1]))))
    return out
def tell(doc, h):
    """A history in a few lines"""
    say = Say(doc.words); out = []
    for f in sorted(h.fixed - h.given, key=repr): out.append(say.fact(f[0], doc.words_of(f[1]), doc.words_of(f[2])))
    for f, spans in h.spans.items():
        if spans and spans[0][0][0] < 0 and f not in h.given: out.append('at the start, ' + say.fact(f[0], doc.words_of(f[1]), doc.words_of(f[2])))
    size = doc.words.size
    for (a, x), n in h.amounts.items():
        if x not in h.by_id and (a, x) not in h.told: out.append('%sthe %s of %s is %s' % ('at the start, ' * doc.words.amounts[a].changes, a, x, size(a, n)))
    for e in h.events: out.append('%d ms%s  %s%s' % (e.start[0], ' to %d ms' % e.end[0] if e.end != e.start else '', doc.words_of(e.id), ''.join(' %s %s' % (r, doc.words_of(x)) for r, x in e.roles.items()) + ''.join(' %s %s' % (a, size(a, n)) for (a, x), n in h.amounts.items() if x == e.id)))
    more = [y for x in h.things if x not in doc.words.names for y in [doc.words_of(x)] if not any(re.search(r'\b%s\b' % re.escape(y), l) for l in out)]; return out + ['also there: ' + ', '.join(more)] * bool(more)
def solver(limit): s = z3.Solver(); s.set('timeout', int(limit * 1000)); return s
def follows(doc, rules, claim, size=1, limit=20):
    """Is there a history that keeps the rules but not the claim? -> ('no', history) or ('yes', None), or ('unknown', None)"""
    w = World(doc, [*rules, claim], size); s = solver(limit); fs = [w.true(f) for f in rules]; c = w.true(claim); s.add(w.wf['they'] + w.wf['we'] + fs + [Not(c)]); r = s.check()
    return ('no', w.history(s.model())) if r == z3.sat else ('yes' if r == z3.unsat else 'unknown', None)
def signed(t, d): return signed(t[1], d) + signed(t[2], d) if t[0] == 'plus' else signed(t[1], d if t[2] > 0 else -d) if t[0] == 'times' else [(t, d)]         # the amounts in it, and whether more of each makes it larger
def wanted(world, fs, most=24):
    """-> ({kind of event: how many of ours the rules can ask for in this world}, whether that is all of them, the kinds that they can ask for in any way, also to reach an amount)"""
    w = world.w; ours_ = {e['kinds'][0] for e in world.events if e['side'] == 'we'}; got = dict.fromkeys(ours_, 0); others = world.things + [e for e in world.events if e['side'] == 'they']
    who = {k: v.subject for k, v in w.verb_of.items()}; changes = lambda p: {k for k in ours_ if any(what != 'needs' and g[1] == p for what, g in world.effects.get(k, ()))}
    mixed = lambda kind: any(w.is_a(k, kind) for k in ours_); moves = [m for k in ours_ for m in world.doc.changes.get(k, ())]; aims = {(a, 1) for how, a, _, _ in moves if how == 'lowers' and not w.amounts[a].negative}         # aims: the amounts that it can help to raise (1) or lower (-1)
    said = set(); toward = lambda how, n, d: (d, how) in ((1, 'raises'), (-1, 'lowers')) or how == 'sets' or isinstance(n, tuple) and w.amounts[n[0]].negative         # said: those of them that a rule is about
    def asked():
        ks = {k for k, n in got.items() if n} | {k for k in ours_ for how, a, _, n in world.doc.changes.get(k, ()) for b, d in said if a == b and toward(how, n, d)}
        takes = lambda k: {a for how, a, _, n in world.doc.changes.get(k, ()) if not w.amounts[a].negative and toward(how, n, -1)}         # what it can take from, so there has to be enough
        while more := ({x for k in ks for what, g in world.effects.get(k, ()) if what == 'needs' for x in changes(g[1])} | {x for k in ks for a in takes(k) for x in ours_ for how, b, _, n in world.doc.changes.get(x, ()) if a == b and toward(how, n, 1)}) - ks: ks |= more
        return ks
    while True:
        new = dict.fromkeys(ours_, 0)
        def ask(ks, n, before=()):      # and what has to happen first, but not round in circles
            for k in ks:
                if k in ours_ and k not in before:
                    new[k] += n
                    for what, g in world.effects.get(k, ()):
                        if what == 'needs': ask(changes(g[1]), n, (*before, k))
        def go(f, n, good):             # good: does it help to make f true (1), false (-1), or can it be either (0)?
            if f[0] in ('holds', 'that'): ask(changes(f[1]), n)
            if f[0] == 'holds' and f[3] and f[3][0] == 'that': go(f[3], n, good)
            if f[0] == 'cmp':
                for x, d in signed(f[2], 1) + signed(f[3], -1):
                    if x[0] in ('amount', 'agg'): said.update((x[1], s) for s in (1, -1) if f[1] == '=' or x[0] == 'agg' and x[2] == 'average' and x[5] != TRUE or not good or s == d * good * (1 if f[1][0] == '>' else -1))
            if f[0] == 'not': return go(f[1], n, -good)
            if f[0] != 'q' or f[3] == 'moment':
                for c in f:
                    if sub(c): go(c, n, good)
                return
            kinds = [k for k in ours_ if w.is_a(k, f[3])]; number = f[1][1] if isinstance(f[1], tuple) and f[1][0] != 'share' else 1; way = 0 if isinstance(f[1], tuple) else good if f[1] == 'ex' else -good
            if way >= 0: ask(kinds, n * number)
            if way <= 0:
                can = {o['id'] for e in world.events if e['side'] == 'we' for os in e['by'].values() for o in os}
                mine = 0 if any(who[f[3]] == x[1] and x[3][1] not in can for x in walk(f[4]) if f[3] in who and x[0] == 'fills' and x[2] == ('v', f[2]) and x[3][0] == 'name') else sum(got[k] for k in kinds)        # "every opening by the thief" is never one of ours
                n *= max(sum(w.fits(o['kinds'], (f[3],)) for o in others) + mine, 1)
            go(f[4], n, way); go(f[5], n, good if not isinstance(f[1], tuple) else 0)
        for f in fs: go(f, 1, 1)
        aims |= said
        if max(new.values(), default=0) > most: return {k: min(n, most) for k, n in new.items()}, False, {*ours_}
        if new == got: return got, not any(toward(how, n, d) for how, a, _, n in moves for b, d in aims if a == b) and not any(x[0] == 'agg' and (x[5] != TRUE or mixed(x[4])) or x[0] == 'q' and x[1][0] == 'share' and mixed(x[3]) for f in fs for x in walk(f)), asked()         # how many of our own it takes to reach a share, a total or a balance isn't worked out
        got = new
class Whose(World):
    """Whose rule is it? Can anything 'we' do change whether it's kept?"""
    def __init__(self, *a):
        World.__init__(self, *a, ours=2); we = {e['p'].get_id() for e in self.events if e['side'] == 'we'}        # some rules only matter to us once we do a thing twice
        self.points = [(p, t) for p, t in self.points if p.get_id() not in we] + [(z3.BoolVal(True), self.new('they', z3.Int, 'some time'))]         # our events don't make a rule ours just because they divide the time into moments
        new = [(v, z3.FreshConst(v.sort())) for v in self.vars['we']]; self.two = lambda xs: z3.substitute(z3.And(xs), *new).children()         # the same with a second copy of what is ours. All in one go: each call hands over the whole list
        wf = self.wf['they'] + self.loose; self.s = solver(5); self.s.add(wf + self.two(wf))
    def true(self, f, g={}):
        z = World.true(self, f, g); self.parts += [(g.get('if', z3.BoolVal(True)), z)] * (f[0] in ('q', 'holds')); return z
    def inside(self, g, v, o, a): return {**g, v: o, 'if': And(g.get('if', True), a)}
    def ours(self, f):          # None: it can't tell
        self.parts = []; z = z3.simplify(self.true(f)); n = len(self.parts); xs = [z, *(x for _, x in self.parts)]; new = self.two([*xs, *(a for a, _ in self.parts)])
        if z.eq(new[0]): return False           # nothing of ours is in it
        if any(x[0] in ('amount', 'agg') for x in walk(f)): return True
        # "The thief must not judge any preparation" is only about the thief, also when the preparation is ours: with what they do given, nothing of ours changes it, or a part of it where that part counts
        r = self.s.check(Or(z != new[0], *[And(a, b, x != y) for (a, x), y, b in zip(self.parts, new[1:], new[n + 1:])])); return None if r == z3.unknown else r == z3.sat
def trap(doc, rules, controls, size=1, limit=60):
    """Something the others can do, keeping the rules that are only about them, that leaves 'us' no way to keep all rules.
    -> ('clash', history, the rules that clash) or ('none', 'unknown' or 'stuck', None, None). Stuck: the rules about the others can't all be kept, so there is nothing to look at"""
    for c in controls:
        if c not in doc.words.names and c not in doc.words.kinds: raise Problem("'%s' is not a name or a kind in the word list" % c)
    w = Whose(doc, rules, size, controls); whose = [w.ours(f) for f in rules]; mine = [i for i, x in enumerate(whose) if x is not False]; given = [i for i, x in enumerate(whose) if x is False]
    def go(core, why=True):     # core: which of our rules. When a clash is found, see whether it goes away with more room for our own events
        room = 0; fs = [rules[i] for i in core + given]
        while True:
            r, h, theirs = attempt(core, fs, room, why)
            if r == 'clash':
                w, out = way_out(fs, 2 * room + 4, theirs, len(core))
                if out == z3.unsat:     # with room for everything the rules can ask for?
                    want, all_, _ = wanted(w, fs)
                    if any(n > size + 2 * room + 4 for n in want.values()): _, out = way_out(fs, want, theirs, len(core))
                    if out == z3.unsat: return ('clash', h) if all_ else ('unknown', None)
                if out != z3.sat: return 'unknown', None
            elif r != 'more': return r, None
            room = 2 * room + 2
            if room > 8: return 'unknown', None
    def way_out(fs, room, theirs, n):      # can we keep all rules after all, against this very history?
        w = World(doc, fs, size, controls, ours=room); s = solver(limit); values = dict(theirs); s.add(w.wf['we'] + [w.true(f) for f in fs][:n])         # as in good below: if what we have to do stops them, that is a way out. The first n rules are ours
        s.add(w.in_order() + [v == values[str(v)] for v in w.vars['they'] if str(v) in values]); return w, s.check()
    def attempt(core, fs, room, why):   # why: not only whether they clash, but why not
        w = World(doc, fs, size, controls, ours=room)
        if not why and not wanted(w, fs)[1]: return 'unknown', None, None         # go wouldn't call it a clash
        zs = [w.true(f) for f in fs]; a = zs[len(core):]
        good = And(w.wf['we'] + zs[:len(core)] + w.in_order()); never = lambda x: z3.ForAll(w.vars['we'], Not(x)) if w.vars['we'] else Not(x); stuck = never(good); can = w.wf['they'] + w.wf['we'] + a
        s = solver(limit); s.add(can + w.alone() + [stuck]); r = s.check()
        if r == z3.unsat and why:
            s = solver(limit); s.add(can)
            if a and s.check() != z3.sat: return 'stuck', None, None         # nothing at all keeps the rules that aren't up to us
            if w.needy and (asked := wanted(w, fs)[2]): s.add(w.alone(asked) + [never(w.waited(good))]); r = s.check()
            return 'none' if r == z3.unsat else 'more' if r == z3.sat else 'unknown', None, None         # what they do can need something that the rules ask of us, and then we may have a way out, if there is room for it
        if r != z3.sat: return 'unknown', None, None
        m = s.model(); h = w.history(m, ('they',)); return 'clash', h, [(str(v), m.eval(v, model_completion=True)) for v in w.vars['they']]
    core = mine; r, h = go(core); most = limit
    if r == 'unknown':          # fewer rules can be easier to tell: each one alone, two of them, or all but one. That takes no longer than one try can
        end = time.time() + most
        for c in sorted({c for n in (1, 2, len(mine) - 1) if 0 < n < len(mine) for c in itertools.combinations(mine, n)}, key=lambda c: (len(c), c)):
            limit = end - time.time()
            if limit <= 0: break
            r2, h2 = go([*c], False)
            if r2 == 'clash': core, r, h = [*c], r2, h2; break
        limit = most
    if r == 'clash' and None in whose: r = 'unknown'          # a rule that may be theirs: what they do has to keep it
    if r != 'clash': return r, None, None
    for i in list(core):        # the history that is shown keeps the rules that aren't up to us, so those stay in
        c = [j for j in core if j != i]; r2, h2 = go(c, False) if c else (None, None)
        if r2 == 'clash': core, h = c, h2
    return 'clash', h, core
