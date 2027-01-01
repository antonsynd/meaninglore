"""A history: things, events in time, fixed facts and states. And the truth of a formula in it.

Time is a line of points (time, place in the list). States change at events, so between two neighbouring points nothing changes:
a "moment" is one of those gaps. Gap 0 is before everything; the last gap is "now"."""
import bisect, datetime, operator
from fractions import Fraction
from .meaning import CLOCKS, contains, KNOWING
from .words import Problem, UNITS, exact

INF = float('inf')
OPS = {'=': operator.eq, '<=': operator.le, '>=': operator.ge, '>': operator.gt, '<': operator.lt}
def parts(f): return f[1:] if f[0] == 'and' else (f,)
def free(f):                    # the variables that something outside f stands for, and 'amount' if it needs one
    if f[0] == 'v': return {f[1]}
    return set().union(*[free(x) for x in f if isinstance(x, tuple) and x], ['amount'] * (f[0] in ('amount', 'agg'))) - {f[2] if f[0] == 'q' else f[3] if f[0] == 'agg' else None}
def learnt(fact): return fact[0] in KNOWING and isinstance(fact[2], tuple)          # does someone know that something is so?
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
        if s and s[-1][1] > p and learnt(fact): s[-1][1] = p         # what stopped being so has to be learnt again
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
    def values(self, f, g, of=()):  # [(the thing a question is about, its amount)]: of two at the same moment, both are the first
        return [(of, self.term(f[1], g))] if f[0] == 'value' else [y for x in self.those(f[3], f[2], f[4], g) for y in self.values(f[5], {**g, f[2]: x}, of + (x,))]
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
        s = self.spans.get(fact, ())
        if s and learnt(fact):          # nor what isn't so: it ends when that ends, and doesn't come back by itself
            if fact not in self.same: self.same[fact] = self.known_spans(s, *fact[2][1:])
            return self.same[fact]
        e = self.by_id.get(fact[2]) if s and fact[0].split()[0] in KNOWING else None
        if e and fact[0].endswith(' of') and not self.words.takes(self.words.states[fact[0]], self.things.get(fact[1], ()), (e.kind,), self.words.fits): return ()         # knowing it doesn't lead to 'knows of', if the word list has no such line
        return [[max(a, e.end), b] for a, b in s if b > e.end] if e else s
    def known_spans(self, s, p, x, y, yes):
        if p in self.words.fixed: return s if ((p, x, y) in self.fixed) == yes else []
        so = self.spans_of((p, x, y)); out = []; i = 0
        if not yes: edges = [(-INF, 0), *[t for c in so for t in c], (INF, 0)]; so = [*zip(edges[::2], edges[1::2])]
        for a, b in s:          # both are in order
            end = a
            while i < len(so) and so[i][1] <= a: i += 1
            j = i
            while j < len(so) and so[j][0] <= end: end = max(end, so[j][1]); j += 1
            if min(end, b) > a: out.append([a, min(end, b)])
        return out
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
        if k == 'plus': n, m = self.term(t[1], g), self.term(t[2], g); return None if n is None or m is None else exact(n + m)
        if k == 'times': n = self.term(t[1], g); return None if n is None else exact(n * t[2])
        if k == 'agg':
            m = [self.moment(m, g) for m in t[6:]]
            if t[4] == 'moment': return self.spell(t, g)
            def work():
                if t[2] == 'count': return sum(1 for _ in self.those(t[4], t[3], t[5], g))
                xs = [self.amount(t[1], x, *m) for x in self.those(t[4], t[3], t[5], g)]; return sum(xs) if t[2] == 'total' else exact(Fraction(sum(xs), len(xs))) if xs else None
            return self.once(self.same, t, work, *m, *[g[v] for v in sorted(self.free(t[5]) - {t[3], 'amount'})])       # the same for everyone at that moment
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
    def windows(self, t, a, b):     # every stretch from Monday to Friday, or from 9:00 to 17:00, around the points a to b, on the clocks of the word list: [(first point, last point)]
        z = self.words.zone; _, lo, hi = t; ms = datetime.timedelta(milliseconds=1); D = UNITS['day']; ahead = lambda p: (datetime.datetime(1970, 1, 1, tzinfo=datetime.timezone.utc) + p * ms).astimezone(z).utcoffset() // ms; out = []
        def stretch(x, y):          # what the clocks say at its ends. When they go back in it, a time can come twice, and when they go forward, never
            u, v = x - D, y + D; p, q = ahead(u), ahead(v)
            if p == q: return [(x - p, y - p)]
            while v - u > 1: m = (u + v) // 2; u, v = (m, v) if ahead(m) == p else (u, m)
            one, two = (x - p, min(y - p, v - 1)), (max(x - q, v), y - q); return [(one[0], two[1])] if one[0] <= one[1] == v - 1 and two[0] == v <= two[1] else [s for s in (one, two) if s[0] <= s[1]]
        try:
            for d in range((a[0] + ahead(a[0])) // D - 7, (b[0] + ahead(b[0])) // D + 2):           # days since Thursday, 1 January 1970
                if t[0] == 'hours': out += stretch(d * D + lo, (d + (lo > hi)) * D + hi)
                elif (d + 3) % 7 == lo: out += stretch(d * D, (d + hi - lo + 1) * D - 1)
        except OverflowError: raise Problem('%d ms is not in any year that has a calendar' % b[0]) from None
        return [((x, -INF), (y, INF)) for x, y in out]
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
    def bounds(self, per, g):       # where a period starts and ends
        if per[0] == 'period': return self.span(per[1], g)
        lo = self.span(per[2 if per[0] == 'next' else 1], g)[1]; return lo, (lo[0] + per[1], INF) if per[0] == 'next' else self.span(per[2], g)[0]
    def inside(self, m, per, g):
        a, b = self.gap(m)
        if per[0] == 'period' and per[1][0] in CLOCKS: return self.once(self.same, per, lambda: self.meets(per[1], a, b), m)
        lo, hi = self.bounds(per, g); return a < hi and b > lo

    def meets(self, t, a, b):       # before the log and after it, nobody knows how long things stay as they are: only the moment next to it counts
        a, b = a if a[0] != -INF else (b[0] - 1, 0), b if b[0] != INF else (a[0] + 1, 0)
        return abs(a[0]) != INF and (b[0] - a[0] > 8 * UNITS['day'] or any(a[0] < hi[0] + (t[0] == 'days') and b[0] > lo[0] for lo, hi in self.windows(t, a, b)))
    def top(self, f, g):            # (the largest or smallest amount,), or () if one isn't given: then the order decides whether that matters
        try: return (max if f[5][1] == '>' else min)((n for x in self.those(f[3], f[2], f[4], g) if (n := self.term(f[5][2], {**g, f[2]: x})) is not None), default=None),
        except Problem: return ()
    def share(self, f, g):          # (how many, of how many)
        def work(): xs = [*self.those(f[3], f[2], f[4], g)]; return sum(self.true(f[5], {**g, f[2]: x}) for x in xs), len(xs)
        return work() if self.free(f) - {'amount'} else self.once(self.same, f, work)
    def spell(self, t, g):          # how long something was so within a period: all stretches together, or the longest
        per, f = next(c[2] for c in parts(t[5]) if c[0] == 'inside' and c[1] == ('v', t[3])), t[5]; lo, hi = self.bounds(per, g); sums = [0]; end = min(hi[0] + (per[0] == 'period' and per[1][0] == 'date'), self.points[-1][0] if self.points else -INF)          # up to now. A date ends with its last ms
        for m in range(self.after(lo), min(self.before(hi), self.now()) + 1):
            if not self.true(f, {**g, t[3]: m}): sums.append(0); continue
            a, b = self.gap(m); sums[-1] += max(min(b[0], end) - max(a[0], lo[0]), 0)
        return sum(sums) if t[2] == 'total' else max(sums)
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
            if q == 'ex' and b[0] == 'cmp' and b[1] in '<>' and b[2][0] == 'amount' and b[2][2] == ('v', v) and v not in self.free(b[3]) and not (self.free(r) | set().union(*[self.free(x) for x in b[2][3:]])) - {v, 'amount'} and (top := self.once(self.same, b, lambda: self.top(f, g), *[self.moment(x, g) for x in b[2][3:]])):
                return top[0] is not None and (y := self.term(b[3], g)) is not None and OPS[b[1]](top[0], y)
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
        if k == 'during' and f[2][0] in CLOCKS: a, b = self.span(f[1], g); return any(lo <= a and b <= hi for lo, hi in self.windows(f[2], a, a))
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
