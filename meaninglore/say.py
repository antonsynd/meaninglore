"""Say a formula back in plain words, with the scope and the time spelled out, so an author can check what a sentence means."""
import datetime
from .meaning import AND, CLOCKS, TRUE, leaves, moments, values
from .words import WEEK, an, number, plural
OPS = {'=': 'exactly', '<=': 'at most', '>=': 'at least', '>': 'more than', '<': 'less than'}

class Say:
    def __init__(self, words): self.w = words
    def of(self, f): self.names = {}; self.used = {}; self.bound = {}; self.own = False; return self.f(f)
    def new(self, v, kind):
        n = self.used[kind] = self.used.get(kind, any(x.lower() == 'the ' + kind for x in self.w.names)) + 1; self.names[v] = '%s%s' % (kind, '' if n == 1 else ' %d' % n); return self.names[v]        # with a name such as 'the gate', the first other gate is 'gate 2'
    def t(self, t):
        k = t[0]
        if k == 'v': return 'the ' + self.names.get(t[1], '?')
        if k == 'name': return t[1]
        if k == 'role': return 'the %s of %s' % (self.role(t), self.t(t[2]))
        if k == 'edge': return 'the %s of %s' % (t[1], self.t(t[2]))
        if k == 'unit': return '%s %d' % (self.w.unit or 'scene', t[1])
        if k == 'hours': return 'between %s and %s' % tuple('%d:%02d' % divmod(n // 60000, 60) + ':%02d' % (n // 1000 % 60) * (n % 60000 > 0) for n in t[1:])
        if k == 'days': return 'on a weekday' if t[1] < t[2] else 'on a ' + WEEK[t[1]]
        if k == 'date': d = datetime.datetime.fromtimestamp(t[1] / 1000, self.w.zone or datetime.timezone.utc); return d.isoformat()[:10 if t[1] != t[2] else None if d.replace(fold=not d.fold).utcoffset() != d.utcoffset() else 19]         # with +01:00 when that time comes twice
        if k == 'that': return 'that ' + self.fact(t[1], self.t(t[2]), t[3] and self.t(t[3]), t[4])
        if k == 'agg':
            if t[4] == 'moment': self.names[t[3]] = 'moment'; per, so = ([c for c in t[5][1:] if (c[:2] == ('inside', ('v', t[3]))) == w] for w in (True, False)); return 'the %s time in %s when %s' % ('total' if t[2] == 'total' else 'longest unbroken', self.per(per[0][2]), self.f(AND(*so)).replace(' at that moment', ''))
            if t[2] == 'count': self.new(t[3], t[4]); self.bound[t[3]] = t[4]; n = self.names[t[3]]; return 'the number of ' + self.noun(plural(t[4]) + n[len(t[4]):], t[3], t[5], ' for which ')
            self.new(t[3], t[4]); self.bound[t[3]] = t[4]; own = self.own; s = self.noun(plural(t[4]), t[3], t[5], ' for which '); self.own = own; return 'the %s %s of all %s' % (t[2], t[1], s) + self.time_of(t) * own         # what is compared in there says its own times
        if k == 'num': return self.w.quantity(t[1], t[2])
        if k == 'amount': return 'the %s of %s' % ('length' if t[1] == 'lasts' else t[1], self.t(t[2])) + self.time_of(t) * self.own
        if k == 'plus': d = t[2]; less = d[0] in ('num', 'times') and d[1 if d[0] == 'num' else 2] < 0; d = d if not less else ('num', -d[1], d[2]) if d[0] == 'num' else d[1] if d[2] == -1 else ('times', d[1], -d[2]); return '%s %s %s' % (self.t(t[1]), 'minus' if less else 'plus', '(%s)' % self.t(d) if less and d[0] == 'plus' else self.t(d))
        if k == 'times': return '%s times %s' % (number(t[2]), '(%s)' % self.t(t[1]) if t[1][0] == 'plus' else self.t(t[1]))
        return str(t)
    def role(self, t):
        kind = self.bound.get(t[2][1]) if t[2][0] == 'v' else None
        for n, m in self.w.role_names.items():
            if kind and m.get(kind) == t[1]: return n
        return ' or '.join(self.w.event_roles.get(kind, {}).get(t[1], (t[1],)))
    def d(self, ms):
        if self.w.unit: return '%d %s%s' % (ms, self.w.unit, '' if ms == 1 else 's')
        return self.w.quantity(ms, 'time')
    def fact(self, p, x, y, yes=True):
        s = self.w.shape.get(p)
        if s is None: return '%s %s %s%s' % (x, 'is' if yes else 'is not', p, ' ' + y if y else '')
        return '%s %s%s' % (x, s['s'] if yes else 'does not ' + s['base'], ' ' + y if y else '')
    def both(self, *ts):            # (the moment that all of these amounts are at, or nothing if each says its own)
        xs = [x for x in (self.time_of(y) for t in ts for y in leaves(t)) if x]; self.own = len({*xs}) > 1; return '' if self.own or not xs else (', both' if len(xs) == 2 else ', all' if xs[2:] else '') + xs[0]
    def time_of(self, t): return ''.join(' ' + self.moment(m) for m in moments(t))         # for an amount that can change
    def moment(self, m):
        k = m[0]
        return {'v': 'at that moment', 'now': 'now', 'open': 'at some unstated time'}.get(k) or ('just before ' if k == 'prior' else 'just after ') + self.t(m[1]) if k != 'at' else 'at ' + self.t(m[1])
    def per(self, p):
        return self.t(p[1]) if p[0] == 'period' else 'the %s after %s' % (self.d(p[1]), self.t(p[2])) if p[0] == 'next' else 'the time from %s until %s' % (self.t(p[1]), self.t(p[2]))
    def event(self, kind): return kind[:-6] + ' action' if kind.endswith('-event') else kind
    def join(self, word, fs):       # whatever could run on into the next part goes in parentheses
        fs = [g for f in fs for g in (f[1:] if f[0] == 'and' and word == ', and ' else (f,))]; out = [self.f(f) for f in fs]
        return word.join(['(%s)' % x if self.runs_on(f) else x for f, x in zip(fs[:-1], out)] + out[-1:])
    def runs_on(self, f): return f[0] in ('q', 'and', 'or') or f[0] == 'not' and f[1][0] == 'q'
    def lasts(self, t): return t[0] == 'v' and self.w.is_a(self.bound.get(t[1], ''), 'lasting event')
    def prep(self, v, r):           # "a log of the request by the server"
        verb = self.w.verb_of.get(self.bound.get(v)); return 'by' if verb and verb.subject == r != 'of' else r if verb else None
    def short(self, f, v):          # what can stand right after the noun: (its place there, the words), or None
        if f[0] == 'not' and f[1][0] != 'window': s = self.short(f[1], v); return s and (s[0], 'not ' + s[1])
        if f[0] == 'fills' and f[2] == ('v', v) and self.prep(v, f[1]): r = self.prep(v, f[1]); return {'of': 0, 'by': 1}.get(r, 2), '%s %s' % (r, self.t(f[3]))
        if f[0] in ('during', 'after', 'before', 'window', 'over') and f[1] == ('v', v): return 3, self.when(f)
    def split(self, f, v):          # -> (the words after the noun, what is left to say)
        ps = [(self.short(p, v), p) for p in (f[1:] if f[0] == 'and' else (f,))]; return ''.join(' ' + s for _, s in sorted((s for s, _ in ps if s), key=lambda s: s[0])), AND(*[p for s, p in ps if not s])
    def noun(self, n, v, f, where=' where '): s, rest = self.split(f, v); return n + s + ('' if rest == TRUE else where + self.f(rest))
    def when(self, f):
        k = f[0]
        if k == 'over': m = f[2]; return ('before ' if m[0] == 'prior' or m[0] == 'at' and m[1][1] == 'end' and m[1][2][0] != 'unit' else 'up to ') + self.t(m[1]) if m[0] in ('prior', 'post', 'at') else {'v': 'up to that moment', 'now': 'up to now'}.get(m[0], 'by then')
        y = self.t(f[2])
        if f[2][0] in CLOCKS: return y
        if k != 'window': return '%s %s' % (k, y)
        lo, hi, way = f[3:]
        if lo == 0 and hi is None: return '%s %s or at the same time' % (way, y)
        return '%s %s %s' % ('at least ' + self.d(lo) if hi is None else 'exactly ' + self.d(lo) if lo == hi else 'at most ' + self.d(hi), way, y)
    def f(self, f, yes=True):
        k = f[0]; no = '' if yes else 'not '
        if k == 'true': return 'nothing more' if yes else 'never'
        if k == 'and' and yes: return self.join(', and ', f[1:])
        if k == 'or' and yes: return 'either ' + self.join(', or ', f[1:])
        if k == 'not': return self.f(f[1], not yes)
        if k in ('and', 'or'): return 'it is not so that (%s)' % self.f(f)
        if k == 'q':
            _, q, v, kind, r, b = f; self.bound[v] = kind; kind = self.event(kind)
            if kind == 'moment':
                self.names[v] = 'moment'; w = '' if r == ('true',) else ' when ' + self.f(r)
                return {'all': 'at every moment%s: ', 'ex': 'at some moment%s: '}[q] % w + self.f(b) if yes else {'all': 'not at every moment%s: ', 'ex': 'at no moment%s: '}[q] % w + self.f(b)
            n = self.new(v, kind); two = n.split(' ')[-1].isdigit() and n != kind; one = an(kind) + (' (%s)' % n if two else '')
            if b[0] == 'value' or q == 'ex' and b[0] == 'q' and values(b): q = 'all'         # what is asked is the amount of each one that fits
            if q == 'all': return ('for every ' if yes else 'not for every ') + self.noun(n, v, r) + ': ' + self.f(b)
            if q == 'ex': return self.noun('there is ' + one if yes else 'there is no ' + n, v, AND(r, b))
            if q[0] == 'share': s = 'for %s of all %s: ' % ('what part' if q[2] is None else '%s %s%%' % (OPS[q[1]], number(q[2] * 100)), self.noun(plural(kind), v, r, ' for which ')) + self.f(b)
            else:
                op, m = q; w, rest = self.split(AND(r, b), v); s = '%s %d %s' % ({**OPS, '<': 'fewer than'}[op], m, n if m == 1 else plural(kind) + n[len(kind):]) + w
                s = 'there %s %s' % ('is' if m == 1 else 'are', s) if rest == TRUE else 'for %s: %s' % (s, self.f(rest))         # "for at least 2 admins: ... by the admin" is about each of them
            return s if yes else 'it is not so that (%s)' % s
        a = lambda i: self.t(f[i]); be = 'is ' if yes else 'is not '
        if k == 'is': return a(1) + ' ' + be + a(2)
        if k == 'fills':
            kind = self.bound.get(f[2][1]) if f[2][0] == 'v' else None
            v = self.w.verb_of.get(kind)
            if v and v.subject == f[1] != 'by' and f[3][0] in ('v', 'name'): return '%s %s%s%s' % (self.t(f[2]), be, a(3), "'s")
            r = 'by' if v and v.subject == f[1] else f[1]
            if v is None: return '%s %s%s' % (self.names[f[2][1]] and 'its ' + f[1], be, a(3))
            return '%s %s%s %s' % (self.t(f[2]), be, r, a(3))
        if k == 'isa': return a(1) + ' ' + be + an(f[2])
        if k in ('fixed', 'holds'): return self.fact(f[1], a(2), f[3] and a(3), yes) + ('' if k == 'fixed' else ' ' + self.moment(f[4]))
        if k == 'inside': return 'it is %s%s%s' % (no, '' if f[2][0] == 'period' and f[2][1][0] in CLOCKS else 'in ', self.per(f[2]))
        if k == 'overlap' and self.lasts(f[1]): return '%s %s %s' % (a(1), 'overlaps' if yes else 'does not overlap', a(2))
        if k == 'overlap': return '%s %sduring %s' % (a(1), be, a(2))
        if k in ('during', 'after', 'before', 'window', 'over'): return a(1) + ' ' + be + self.when(f)
        if k == 'apart': return '%s and %s are %sat least %s apart' % (a(1), a(2), no, self.d(f[3]))
        if k == 'cmp':
            op = OPS[f[1]]; when = self.both(f[2], f[3]); first = a(2)
            if f[3][0] == 'plus' and f[3][2][0] == 'num' and (f[1] == '=' or (f[3][2][1] > 0) == (f[1][0] == '>')): d = f[3][2]; b = '%s %s %s than %s' % (OPS[f[1].replace('<', '>')], self.w.quantity(abs(d[1]), d[2]), 'more' if d[1] > 0 else 'less', self.t(f[3][1]))
            else: b = '%s %s' % (op, a(3))
            if f[2][:2] == ('amount', 'lasts'): return '%s %s %s' % (self.t(f[2][2]), 'lasts' if yes else 'does not last', b)
            return '%s %s%s%s' % (first, be, b, when)
        if k == 'value': when = self.both(f[1]); return a(1) + when
        if k == 'open': return '(open: %s)' % f[1]
        raise ValueError(f)
