"""A history: things, events in time, fixed facts and states. And the truth of a formula in it.

Time is a line of points (time, place in the list). States change at events, so between two neighbouring points nothing changes:
a "moment" is one of those gaps. Gap 0 is before everything; the last gap is "now"."""
import bisect
from .meaning import contains

INF = float('inf')
def parts(f): return f[1:] if f[0] == 'and' else (f,)
class Event:
    def __init__(self, id, kind, start, end=None, line=None, **roles): self.id, self.kind, self.start, self.end, self.roles, self.line = id, kind, start, end or start, roles, line

class History:
    def __init__(self, words, things=None, events=(), fixed=(), start=()):
        self.words = words; self.things = {**words.names, **(things or {})}
        self.events = sorted(events, key=lambda e: e.start); self.fixed = set(fixed); self.by_id = {e.id: e for e in self.events}
        self.points = sorted({p for e in self.events for p in (e.start, e.end)}); self.domains = {}; self.filled = {}
        self.spans = {}         # fact -> [[from, to], ...]: true after the point 'from' until the point 'to'
        for f in start: self.assume(f)
    def assume(self, fact, fixed=False):        # it holds from the start
        if fixed: self.fixed.add(fact)
        else: self.spans[fact] = [[(-INF, 0), (INF, 0)]]
    def begin(self, fact, p):
        s = self.spans.setdefault(fact, [])
        if not s or s[-1][1] <= p: s.append([p, (INF, 0)])
    def finish(self, fact, p):
        s = self.spans.get(fact)
        if s and s[-1][1] > p: s[-1][1] = p
    def domain(self, kind):
        if kind not in self.domains:
            is_a = self.words.is_a
            self.domains[kind] = [e.id for e in self.events if is_a(e.kind, kind)] + [i for i, ks in self.things.items() if any(is_a(k, kind) for k in ks)]
        return self.domains[kind]
    def among(self, kind, v, f, g):
        """what v can be if f holds. Where f says which thing is in a role of v, only the events with that thing there, so a rule over a long log doesn't compare every event with every other"""
        best = self.domain(kind)
        for c in parts(f):
            if c[0] == 'fills':
                x = ('role', c[1], c[2])
                for a, b in ((x, c[3]), (c[3], x)):
                    if a[0] == 'role' and a[2] == ('v', v) and not contains(b, a[2]): best = min(best, self.with_role(kind, a[1]).get(self.term(b, g), ()), key=len)
        return best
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
        a, b = self.gap(m); s = self.spans.get(fact, ()); i = bisect.bisect_right(s, a, key=lambda x: x[0]) - 1; return i >= 0 and b <= s[i][1]        # the spans are in order
    def now(self): return len(self.points)

    # ---- terms
    def term(self, t, g):
        k = t[0]
        if k == 'v': return g[t[1]]
        if k == 'name': return t[1]
        if k == 'role': return self.by_id[self.term(t[2], g)].roles.get(t[1])
        if k == 'that': return ('that', t[1], self.term(t[2], g), t[3] and self.term(t[3], g), t[4])
        raise ValueError(t)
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

    # ---- formulas
    def true(self, f, g={}):
        k = f[0]
        if k == 'true': return True
        if k == 'and': return all(self.true(c, g) for c in f[1:])
        if k == 'or': return any(self.true(c, g) for c in f[1:])
        if k == 'not': return not self.true(f[1], g)
        if k == 'q':
            _, q, v, kind, r, b = f; must = r if q == 'all' else ('and', *parts(r), *parts(b)); dom = range(len(self.points) + 1) if kind == 'moment' else self.among(kind, v, must, g)
            if q == 'all': return all(self.true(b, h) for h in ({**g, v: x} for x in dom) if self.true(r, h))
            hits = (1 for h in ({**g, v: x} for x in dom) if self.true(r, h) and self.true(b, h))
            if q == 'ex': return next(hits, 0) == 1
            n = sum(hits); op, m = q; return {'=': n == m, '<=': n <= m, '>=': n >= m, '>': n > m, '<': n < m}[op]
        if k == '=': return self.term(f[1], g) == self.term(f[2], g)
        if k == 'fills': return self.by_id[self.term(f[2], g)].roles.get(f[1]) == self.term(f[3], g)
        if k == 'fixed': return (f[1], self.term(f[2], g), f[3] and self.term(f[3], g)) in self.fixed
        if k == 'isa': return self.term(f[1], g) in self.domain(f[2])
        if k == 'holds': return self.holds((f[1], self.term(f[2], g), f[3] and self.term(f[3], g)), self.moment(f[4], g))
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
