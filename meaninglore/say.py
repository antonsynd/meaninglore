"""Say a formula back in plain words, with the scope and the time spelled out, so an author can check what a sentence means."""
class Say:
    def __init__(self, words): self.w = words
    def of(self, f): self.names = {}; self.used = {}; self.bound = {}; return self.f(f)
    def new(self, v, kind):
        n = self.used[kind] = self.used.get(kind, 0) + 1; self.names[v] = '%s%s' % (kind, '' if n == 1 else ' %d' % n); self.bound[v] = kind; return self.names[v]
    def t(self, t):
        k = t[0]
        if k == 'v': return 'the ' + self.names.get(t[1], '?')
        if k == 'name': return t[1]
        if k == 'role': return 'the %s of %s' % (self.role(t), self.t(t[2]))
        if k == 'edge': return 'the %s of %s' % (t[1], self.t(t[2]))
        if k == 'unit': return '%s %d' % (self.w.unit or 'scene', t[1])
        if k == 'date': import datetime; return datetime.datetime.fromtimestamp(t[1] / 1000, datetime.timezone.utc).isoformat()[:19]
        if k == 'that': return 'that ' + self.fact(t[1], self.t(t[2]), t[3] and self.t(t[3]), t[4])
        return str(t)
    def role(self, t):
        kind = self.bound.get(t[2][1]) if t[2][0] == 'v' else None
        for n, m in self.w.role_names.items():
            if kind and m.get(kind) == t[1]: return n
        return ' or '.join(self.w.event_roles.get(kind, {}).get(t[1], (t[1],)))
    def d(self, ms):
        for u, n in (('day', 86400000), ('h', 3600000), ('min', 60000), ('s', 1000)):
            if ms and ms % n == 0: return '%d %s%s' % (ms // n, u, 's' if u == 'day' and ms != n else '')
        return '%d ms' % ms if not self.w.unit else '%d %s%s' % (ms, self.w.unit, '' if ms == 1 else 's')
    def fact(self, p, x, y, yes=True):
        s = self.w.shape.get(p)
        if s is None: return '%s %s %s%s' % (x, 'is' if yes else 'is not', p, ' ' + y if y else '')
        return '%s %s%s' % (x, s['s'] if yes else 'does not ' + s['base'], ' ' + y if y else '')
    def moment(self, m):
        k = m[0]
        return {'v': 'at that moment', 'now': 'now', 'open': 'at some unstated time'}.get(k) or ('just before ' if k == 'prior' else 'just after ') + self.t(m[1]) if k != 'at' else 'at ' + self.t(m[1])
    def per(self, p):
        return self.t(p[1]) if p[0] == 'period' else 'the %s after %s' % (self.d(p[1]), self.t(p[2])) if p[0] == 'next' else 'the time from %s until %s' % (self.t(p[1]), self.t(p[2]))
    def event(self, kind): return kind[:-6] + ' action' if kind.endswith('-event') else kind
    def f(self, f, yes=True):
        k = f[0]; no = '' if yes else 'not '
        if k == 'true': return 'nothing more' if yes else 'never'
        if k == 'and' and yes: return ', and '.join(self.f(c) for c in f[1:])
        if k == 'or' and yes: return 'either ' + ', or '.join(self.f(c) for c in f[1:])
        if k == 'not': return self.f(f[1], not yes)
        if k in ('and', 'or'): return 'it is not so that (%s)' % self.f(f)
        if k == 'q':
            _, q, v, kind, r, b = f; kind = self.event(kind)
            if kind == 'moment':
                self.names[v] = 'moment'; w = '' if r == ('true',) else ' when ' + self.f(r)
                return {'all': 'at every moment%s: ', 'ex': 'at some moment%s: '}[q] % w + self.f(b) if yes else {'all': 'not at every moment%s: ', 'ex': 'at no moment%s: '}[q] % w + self.f(b)
            old = dict(self.used); n = self.new(v, kind); two = n.split(' ')[-1].isdigit() and n != kind; an = 'another ' + kind + ' (%s)' % n if two else self.w.an(kind)
            r1 = [] if r == ('true',) else [self.f(r)]
            if q == 'all': return ('for every %s%s: ' if yes else 'not for every %s%s: ') % (n, ' where ' + r1[0] if r1 else '') + self.f(b)
            parts = r1 + ([] if b == ('true',) else [self.f(b)]); w = ' where ' + ', and '.join(parts) if parts else ''
            if q == 'ex': return ('there is ' + an if yes else 'there is no ' + n) + w
            op, m = q; return ('there %s %s %d %s%s' if yes else 'there are not %s%s %d %s%s'[0:0] + 'it is not so that there %s %s %d %s%s') % ('is' if m == 1 else 'are', {'=': 'exactly', '<=': 'at most', '>=': 'at least', '>': 'more than', '<': 'fewer than'}[op], m, n if m == 1 else plural_(kind) + n[len(kind):], w)
        a = lambda i: self.t(f[i]); be = 'is ' if yes else 'is not '
        if k == '=': return a(1) + ' ' + be + a(2)
        if k == 'fills':
            kind = self.bound.get(f[2][1]) if f[2][0] == 'v' else None
            v = next((v for v in self.w.verbs.values() if self.event(v.kind) == kind), None)
            if v and v.subject == f[1] != 'by' and f[3][0] in ('v', 'name'): return '%s %s%s%s' % (self.t(f[2]), be, a(3), "'s")
            r = 'by' if f[1] == 'by' or v and v.subject == f[1] else f[1]
            if v is None: return '%s %s%s' % (self.names[f[2][1]] and 'its ' + f[1], be, a(3))
            return '%s %s%s %s' % (self.t(f[2]), be, r, a(3))
        if k == 'isa': return a(1) + ' ' + be + self.w.an(f[2])
        if k in ('fixed', 'holds'): return self.fact(f[1], a(2), f[3] and a(3), yes) + ('' if k == 'fixed' else ' ' + self.moment(f[4]))
        if k == 'inside': return 'it is %sin %s' % (no, self.per(f[2]))
        if k in ('during', 'overlap'): return '%s %s%s %s' % (a(1), be, 'during' if yes or k == 'during' else 'during', a(2))
        if k in ('after', 'before'): return '%s %s%s %s' % (a(1), be, k, a(2))
        if k == 'window':
            lo, hi, way = f[3:]
            if lo == 0 and hi is None: return '%s %s%s %s or at the same time' % (a(1), be, way, a(2))
            return '%s %s%s %s %s' % (a(1), be, 'at least ' + self.d(lo) if hi is None else 'exactly ' + self.d(lo) if lo == hi else 'at most ' + self.d(hi), way, a(2))
        if k == 'apart': return '%s and %s are %sat least %s apart' % (a(1), a(2), no, self.d(f[3]))
        if k == 'open': return '(open: %s)' % f[1]
        raise ValueError(f)
from .words import plural as plural_
