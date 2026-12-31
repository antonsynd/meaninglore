"""A history: things, events in time, fixed facts and states. And the truth of a formula in it.

Time is a line of points (time, place in the list). States change at events, so between two neighbouring points nothing changes:
a "moment" is one of those gaps. Gap 0 is before everything; the last gap is "now"."""
import bisect, operator
from fractions import Fraction
from .meaning import contains, KNOWING
from .words import Problem, exact

INF = float('inf')
OPS = {'=': operator.eq, '<=': operator.le, '>=': operator.ge, '>': operator.gt, '<': operator.lt}
def parts(f): return f[1:] if f[0] == 'and' else (f,)
def free(f):                    # the variables that something outside f stands for, and 'amount' if it needs one
    if f[0] == 'v': return {f[1]}
    return set().union(*[free(x) for x in f if isinstance(x, tuple) and x], ['amount'] * (f[0] in ('amount', 'agg'))) - {f[2] if f[0] == 'q' else f[3] if f[0] == 'agg' else None}
class Event:
    def __init__(self, id, kind, start, end=None, line=None, **roles): self.id, self.kind, self.start, self.end, self.roles, self.line = id, kind, start, end or start, roles, line

class History:
    def __init__(self, words, things=None, events=(), fixed=(), start=(), amounts=()):
        self.amounts = dict(amounts)       # (name, thing or event) -> number. At the start, for one that changes
        self.levels = {}        # (name, thing) -> [(point, the number from then on, or why it isn't known, the event, can it have taken something?)]
        self.words = words; self.things = {**words.names, **(things or {})}
        self.events = sorted(events, key=lambda e: e.start); self.fixed = set(fixed); self.by_id = {e.id: e for e in self.events}
        self.points = sorted({p for e in self.events for p in (e.start, e.end)}); self.domains = {}; self.filled = {}; self.starts = {}; self.same = {}; self.frees = {}
        self.spans = {}         # fact -> [[from, to], ...]: true after the point 'from' until the point 'to'
        for f in start: self.assume(f)
    def called(self, x):        # how to speak of a thing or an event. In a story that is by its scene
        e = self.by_id.get(x) if self.words.unit else None
        if not e: return x
        same = [o.id for o in self.events if o.kind == e.kind and o.start[0] == e.start[0]]; nth = '' if len(same) == 1 else ('first second third fourth fifth sixth'.split() + ['number %d' % i for i in range(7, len(same) + 1)])[same.index(x)] + ' '
        return 'the %s%s in %s %d' % (nth, e.kind.replace('-event', ' action'), self.words.unit, e.start[0])
    def assume(self, fact, fixed=False):        # it holds from the start
        self.same.clear()
        if fixed: self.fixed.add(fact)
        else: self.spans[fact] = [[(-INF, 0), (INF, 0)]]
    def begin(self, fact, p):
        s = self.spans.setdefault(fact, []); self.same.clear()
        if not s or s[-1][1] <= p: s.append([p, (INF, 0)])
    def finish(self, fact, p):
        self.same.clear()
        s = self.spans.get(fact)
        if s and s[-1][1] > p: s[-1][1] = p
    def change(self, how, name, x, n, e, signed=False):       # n: a number, or why there is none. signed: can it be negative?
        self.same.clear(); ls = self.levels.setdefault((name, x), [])
        def new():
            if isinstance(n, Problem): raise n
            if how == 'sets': return n
            old = ls[-1][1] if ls else self.amount(name, x)
            if isinstance(old, Problem): raise old
            return old + n if how == 'raises' else old - n
        took = how == 'lowers' or signed if isinstance(n, Problem) else n < 0 if how != 'lowers' else n > 0
        try: n = exact(new())
        except Problem as why: n = why          # said only if a rule or a question needs it
        ls.append((e.end, n, e, took))
    def domain(self, kind):
        if kind not in self.domains:
            is_a = self.words.is_a
            self.domains[kind] = [e.id for e in self.events if is_a(e.kind, kind)] + [i for i, ks in self.things.items() if any(is_a(k, kind) for k in ks)]
        return self.domains[kind]
    def among(self, kind, v, f, g):
        """what v can be if f holds. Where f says which thing is in a role of v, or what v comes after, only those events, so a rule over a long log doesn't compare every event with every other"""
        best = self.domain(kind)
        for c in parts(f):
            no = c[0] == 'not'; d = c[1] if no else c
            if d[0] in ('after', 'before') and d[1] in (('v', v), ('edge', 'start', ('v', v))) and not contains(d[2], ('v', v)) and self.words.is_a(kind, 'event') and (d[0] == 'after' or not no):
                a, b = self.span(d[2], g)
                if kind not in self.starts: self.starts[kind] = [self.by_id[x].start for x in self.domain(kind)]
                i = bisect.bisect_right(self.starts[kind], b) if d[0] == 'after' else bisect.bisect_left(self.starts[kind], a); best = min(best, self.domain(kind)[i:] if d[0] == 'after' and not no else self.domain(kind)[:i], key=len)
            if c[0] == 'fills':
                x = ('role', c[1], c[2])
                for a, b in ((x, c[3]), (c[3], x)):
                    if a[0] == 'role' and a[2] == ('v', v) and not contains(b, a[2]): best = min(best, self.with_role(kind, a[1]).get(self.term(b, g), ()), key=len)
        return best
    def those(self, kind, v, f, g):     # what v can be so that f holds. Worked out once if that is the same for everyone, like "the last request"
        dom = self.among(kind, v, f, g)
        if f == ('true',): return dom
        if len(dom) < 3 or self.free(f) - {v, 'amount'}: return (x for x in dom if self.true(f, {**g, v: x}))
        return self.once(self.same, f, lambda: [x for x in dom if self.true(f, {v: x})])
    def once(self, memo, f, work, *at):     # at: the moments it is for
        k = (id(f), *at)
        if k not in memo: memo[k] = f, work()         # f is kept, so that nothing else gets its id
        return memo[k][1]
    def free(self, f): return self.once(self.frees, f, lambda: free(f))
    def with_role(self, kind, role):
        if (kind, role) not in self.filled:
            by = self.filled[kind, role] = {}
            for x in self.domain(kind): by.setdefault(self.by_id[x].roles.get(role), []).append(x)
        return self.filled[kind, role]
    # moments are numbers of gaps
    def before(self, p): return bisect.bisect_left(self.points, p)
    def after(self, p): return bisect.bisect_right(self.points, p)
    def gap(self, m): return (self.points[m - 1] if m else (-INF, 0)), (self.points[m] if m < len(self.points) else (INF, 0))
    def holds(self, fact, m):
        a, b = self.gap(m); s = self.spans_of(fact); i = bisect.bisect_right(s, a, key=lambda x: x[0]) - 1; return i >= 0 and b <= s[i][1]        # the spans are in order
    def spans_of(self, fact):   # nobody knows what is still to come
        s = self.spans.get(fact, ()); e = self.by_id.get(fact[2]) if s and fact[0].split()[0] in KNOWING else None
        if e and fact[0].endswith(' of') and not self.words.takes(self.words.states[fact[0]], self.things.get(fact[1], ()), (e.kind,), self.words.fits): return ()         # knowing it doesn't lead to 'knows of', if the word list has no such line
        return [[max(a, e.end), b] for a, b in s if b > e.end] if e else s
    def now(self): return len(self.points)

    # ---- terms
    def term(self, t, g):
        k = t[0]
        if k == 'v': return g[t[1]]
        if k == 'name': return t[1]
        if k == 'role': return self.by_id[self.term(t[2], g)].roles.get(t[1])
        if k == 'that': return ('that', t[1], self.term(t[2], g), t[3] and self.term(t[3], g), t[4])
        if k == 'num': return t[1]
        if k == 'amount':
            if t[1] == 'lasts': a, b = self.span(t[2], g); return b[0] - a[0]
            return self.amount(t[1], self.term(t[2], g), *[self.moment(m, g) for m in t[3:]])
        if k == 'plus': n = self.term(t[1], g); return None if n is None else n + t[2][1]
        if k == 'agg':
            m = [self.moment(m, g) for m in t[6:]]
            def work(): xs = [self.amount(t[1], x, *m) for x in self.those(t[4], t[3], t[5], g)]; return sum(xs) if t[2] == 'total' else exact(Fraction(sum(xs), len(xs))) if xs else None
            return work() if self.free(t[5]) - {t[3], 'amount'} else self.once(self.same, t, work, *m)       # the same for everyone at that moment
        raise ValueError(t)
    def amount(self, name, x, m=None):          # one that isn't given is never guessed
        ls = self.levels.get((name, x), ()) if m is not None else (); i = ls and bisect.bisect_right(ls, self.gap(m)[0], key=lambda l: l[0])
        if i:
            if isinstance(ls[i - 1][1], Problem): raise ls[i - 1][1]
            return ls[i - 1][1]
        if (name, x) in self.amounts: return self.amounts[name, x]
        w = self.words; unit = w.amounts[name].unit
        if not w.fits((self.by_id[x].kind,) if x in self.by_id else self.things.get(x, ()), w.amounts[name].kinds): return None         # an owner has no height at all
        n = '...' + (' ' + unit if unit else '')
        raise Problem("%s has no %s, and a rule or a question needs it. %s" % (self.called(x), name, "Say it under START: 'the %s of %s is %s'" % (name, x, n) if x in w.names else "Say it in the scene: '... with a %s of %s'" % (name, n) if w.unit else 'Give "%s" on its line in the log' % name))
    def span(self, t, g):           # (first point, last point)
        k = t[0]
        if k == 'edge': p = self.span(t[2], g)[0 if t[1] == 'start' else 1]; return p, p
        if k in ('date', 'unit'): return (t[1], -INF), (t[-1], INF)         # scene 6: everything numbered 6. A date: the whole day
        e = self.by_id[self.term(t, g)]; return e.start, e.end
    def moment(self, t, g):
        k = t[0]
        if k == 'v': return g[t[1]]
        if k == 'now': return self.now()
        a, b = self.span(t[1], g)
        if k == 'prior': return self.before(a)
        if k == 'post': return self.after(b)
        if k == 'at':                                             # at the start or end of something: just inside it. A scene ends after its last event
            inner = t[1][2][0] != 'unit'
            return (self.after(a) if inner else self.before(a)) if t[1][1] == 'start' else (self.before(b) if inner else self.after(b))
        raise ValueError(t)
    def inside(self, m, per, g):
        a, b = self.gap(m); k = per[0]
        if k == 'period': lo, hi = self.span(per[1], g)
        elif k == 'next': lo = self.span(per[2], g)[1]; hi = (lo[0] + per[1], INF)
        elif k == 'from': lo, hi = self.span(per[1], g)[1], self.span(per[2], g)[0]
        return a < hi and b > lo

    def share(self, f, g):          # (how many, of how many)
        def work(): xs = [*self.those(f[3], f[2], f[4], g)]; return sum(self.true(f[5], {**g, f[2]: x}) for x in xs), len(xs)
        return work() if self.free(f) - {'amount'} else self.once(self.same, f, work)
    def runs(self, f, v):           # when f holds: [(first point or None, last point or None)], None where that isn't known
        out = []; last = self.now()
        for m in range(last + 1):
            if not self.true(f, {v: m}): continue
            a, b = self.points[m - 1] if m else None, self.points[m] if m < last else None
            if out and out[-1][1] == a and m: out[-1][1] = b
            else: out.append([a, b])
        return out
    # ---- formulas
    def true(self, f, g={}):
        k = f[0]
        if k == 'true': return True
        if k == 'and': return all(self.true(c, g) for c in f[1:])
        if k == 'or': return any(self.true(c, g) for c in f[1:])
        if k == 'not': return not self.true(f[1], g)
        if k == 'q':
            if f[1][0] == 'share': n, all_ = self.share(f, g); return not all_ or OPS[f[1][1]](n, f[1][2] * all_)       # a share of nothing is kept
            _, q, v, kind, r, b = f; dom = range(len(self.points) + 1)
            if q == 'all': return all(self.true(b, {**g, v: x}) for x in ((x for x in dom if self.true(r, {**g, v: x})) if kind == 'moment' else self.those(kind, v, r, g)))
            if kind != 'moment': dom = self.among(kind, v, ('and', *parts(r), *parts(b)), g)
            if r != ('true',) and len(dom) > 2 and kind != 'moment' and not self.free(r) - {v}: dom = min(dom, self.those(kind, v, r, g), key=len)       # an amount that isn't given is only missed when it's needed
            hits = (1 for h in ({**g, v: x} for x in dom) if self.true(r, h) and self.true(b, h))
            if q == 'ex': return next(hits, 0) == 1
            n = sum(hits); return OPS[q[0]](n, q[1])
        if k == 'cmp': x, y = self.term(f[2], g), self.term(f[3], g); return x is not None and y is not None and OPS[f[1]](x, y)
        if k == 'is': return self.term(f[1], g) == self.term(f[2], g)
        if k == 'fills': return self.by_id[self.term(f[2], g)].roles.get(f[1]) == self.term(f[3], g)
        if k == 'fixed': return (f[1], self.term(f[2], g), f[3] and self.term(f[3], g)) in self.fixed
        if k == 'isa': return self.term(f[1], g) in self.domain(f[2])
        if k == 'holds': return self.holds((f[1], self.term(f[2], g), f[3] and self.term(f[3], g)), self.moment(f[4], g))
        if k == 'over': return self.span(f[1], g)[1] <= self.gap(self.moment(f[2], g))[0]
        if k == 'inside': return self.inside(self.moment(f[1], g), f[2], g)
        a, b = self.span(f[1], g); c, d = self.span(f[2], g)
        if k == 'during': return c <= a and b <= d
        if k == 'overlap': return a <= d and c <= b
        if k == 'after': return a > d
        if k == 'before': return b < c
        if k == 'window':                                         # lo <= distance <= hi, after or before the point
            lo, hi, way = f[3:]
            near, far = ((a, b) if way == 'after' else (b, a)); gap = near[0] - d[0] if way == 'after' else c[0] - near[0]; wide = far[0] - d[0] if way == 'after' else c[0] - far[0]
            order = near >= c if way == 'after' else near <= d    # equal times: the order in the list decides
            return order and gap >= lo and (hi is None or wide <= hi)
        if k == 'apart': return max(a, c)[0] - min(b, d)[0] >= f[3]
        raise ValueError(f)
