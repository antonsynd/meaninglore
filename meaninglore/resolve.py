"""After the meaning rules: what 'the N', labels, 'it' and 'the same N' refer to, and whether everything has the right type."""
import itertools
from .meaning import base, moments, Drop, Unclear
from .words import an

def sub(f): return isinstance(f, tuple) and f and isinstance(f[0], str)
class Resolver:
    def __init__(self, words, meaning, tokens): self.w, self.vars, self.names = words, meaning.vars, tokens; self.its = {}
    def say(self, x): return x[1] if x[0] == 'name' else self.vars[x[1]].label or 'the ' + self.vars[x[1]].noun if x[0] == 'v' else str(x)
    def person(self, kinds): return self.w.fits(kinds, ('person',))

    # env: ((variable, inside its own description), ...)
    def run(self, f, env=(), pick=None):
        k = f[0]; go = lambda x: self.run(x, env, pick)
        if k == 'q': return ('q', f[1], f[2], f[3], self.run(f[4], env + ((f[2], True),), pick), self.run(f[5], env + ((f[2], False),), pick))
        if k == 'ref':
            hits = [(v, own) for v, own in env if self.vars[v].noun == f[1] and not self.vars[v].hidden and self.vars[v].pos <= f[2]]
            if any(own for _, own in hits): raise Drop("'the %s' can't be part of its own description" % f[1])
            if len(hits) > 1: raise Unclear("'the %s' could be %d things here. Give them labels: 'a %s X ... a %s Y'" % (f[1], len(hits), f[1], f[1]))
            if not hits: raise Drop(self.out_of_reach(f[2], f[1]) or "no %s has been mentioned that 'the %s' could mean" % (f[1], f[1]))
            return ('v', hits[0][0])
        if k == 'lab':
            hits = [v for v, _ in env if self.vars[v].label == f[1]]
            if len(hits) != 1: raise Drop("nothing here is called %s" % f[1])
            return ('v', hits[0])
        if k == 'it':
            c = [('v', v) for v, own in env if not own and not self.vars[v].hidden and self.vars[v].pos < f[1] and not self.person((self.vars[v].noun,))]
            c += [('name', n) for i, n in self.names if i < f[1] and not self.person(self.w.kinds_of(n))]
            self.its.setdefault(f[1], [])
            for x in c:
                if x not in self.its[f[1]]: self.its[f[1]].append(x)
            if not c: raise Drop(self.out_of_reach(f[1]) or "'it' has nothing to refer to. For a person, repeat 'the ...'")
            return pick[f[1]] if pick and f[1] in pick and pick[f[1]] in c else f if not pick else self.lost(f)
        if k == 'agg': return (*f[:5], self.run(f[5], env + ((f[3], True),), pick), *map(go, f[6:]))
        if k == 'name': return ('name', f[1])
        if k == 'of': return self.of(f[1], go(f[2]))
        if k == 'fills' and sub(f[3]) and f[3][0] == 'sameas':
            e, noun = go(f[2]), f[3][1]; hits = []
            for v, own in env:
                if own or ('v', v) == e: continue
                hits += [(v, r) for r, ks in self.w.event_roles.get(self.vars[v].noun, {}).items() if self.w.might((noun,), ks)]
            if len(hits) != 1: raise (Unclear if hits else Drop)("'the same %s' as what?" % noun)
            if not self.w.might((noun,), self.w.event_roles[self.vars[e[1]].noun].get(f[1], ())): raise Drop("%s is not %s %s" % (an(self.vars[e[1]].noun), f[1], an(noun)), True)
            x = ('role', hits[0][1], ('v', hits[0][0])); out = ('fills', f[1], e, x); return out if self.w.always(self.vars[hits[0][0]].noun, hits[0][1], noun) else ('and', out, ('isa', x, noun))         # "of the same guard": someone else can be there too
        return tuple(go(c) if sub(c) else c for c in f)
    def out_of_reach(self, pos, noun=None):     # "opened a door and locked it": the door belongs to the first half
        v = next((v for v in reversed(self.vars.values()) if not v.hidden and v.pos is not None and v.pos < pos and (v.noun == noun if noun else not self.person((v.noun,)))), None)
        return v and "'%s' can't be reached from here: it belongs to another part of the sentence. Name it, or start with 'For every %s X, ...' or 'There is %s X such that ...'" % (v.noun, v.noun, an(v.noun))
    def lost(self, f): raise Drop("'it' has nothing to refer to")
    def of(self, r, e):
        if e[0] == 'it': return ('of', r, e)
        kind = self.kind(e)
        rs = [ro for k in kind for n, ro in self.w.role_names.get(r, {}).items() if self.w.is_a(k, n)]
        if not rs: rs = [ro for k in kind for ro, ks in self.w.event_roles.get(k, {}).items() if ks == (r,)]
        if len(set(rs)) != 1: raise Drop("the word list doesn't say that %s has one %s" % (self.w.kinds_text(kind), r), True)
        return ('role', rs[0], e)

    # ---- types
    def kind(self, t):
        k = t[0]
        if k == 'v': return (self.vars[t[1]].noun,)
        if k == 'name': return self.w.kinds_of(t[1])
        if k == 'role': return next((self.w.event_roles[n].get(t[1], ()) for n in self.kind(t[2]) if n in self.w.event_roles), ())
        if k == 'unit': return ('lasting event',)
        if k == 'that': return ('claim',)
        if k in ('amount', 'agg', 'plus'): return ('amount',)
        return ()
    def instant(self, t):       # something to measure from
        if t[0] == 'date' and t[1] != t[2]: raise Unclear('a date is a whole day. Give the time too: 2026-01-31T14:00')
        if t[0] in ('date', 'unit') or t[0] == 'edge' and t[2][0] == 'unit': return
        ks = self.kind(t[2] if t[0] == 'edge' else t); an = self.w.kinds_text(ks)
        if not self.w.fits(ks, ('event',)): raise Drop('%s has no time' % an, vague=True)
        lasts = self.w.fits(ks, ('lasting event',))
        if t[0] == 'edge' and not lasts: raise Drop('%s has no start and end: it happens at one moment' % an)
        if t[0] != 'edge' and lasts: raise Unclear("%s lasts, so say 'the end of' or 'the start of' it" % an)
    def check(self, f):
        k = f[0]; w = self.w
        if k == 'fills':
            ev = self.kind(f[2]); ks = next((w.event_roles[e] for e in ev if e in w.event_roles), {}).get(f[1])
            if ks is None: raise Drop("%s has no '%s ...'" % (w.kinds_text(ev), f[1]), True)
            x = self.kind(f[3])
            if x and not w.might(x, ks): self.misfit(ev[0], f[1], ks, x)
        if k == 'isa' and not (w.might(self.kind(f[1]), (f[2],))): raise Drop('%s is never %s' % (w.kinds_text(self.kind(f[1])), an(f[2])), True)
        if k == 'cmp': self.like(f[2], base(f[3]))
        if k == 'plus' and self.dim(f[1]) != f[2][2]: self.like(f[1], f[2])
        if k in ('amount', 'agg') and f[1] != 'lasts' and w.amounts[f[1]].changes and not moments(f): raise Unclear("the %s can change, so say when" % f[1])
        if k == 'value': self.dim(f[1])
        if k == 'is' and f[1][0] != 'role' != f[2][0]:
            if f[1] == f[2]: raise Drop("that is always so, so it says nothing")
            if f[1][0] == f[2][0] == 'name': raise Drop("%s and %s are two names, so they are never the same" % (f[1][1], f[2][1]), True)
            a, b = self.kind(f[1]), self.kind(f[2])
            if not any(w.fits((n,), a) and w.fits((n,), b) for n in (*w.kinds, *a)) and not (w.fits(a, b) or w.fits(b, a)): raise Drop('%s is never %s' % (w.kinds_text(a), w.kinds_text(b)), True)
        if k in ('fixed', 'holds', 'that'):
            p, x, y = f[1:4]; sigs = (w.fixed if k == 'fixed' or k == 'that' and f[5] else w.states)[p]
            kx, ky = self.kind(x), self.kind(y) if y else None
            if not w.takes(sigs, kx, ky, w.might):
                raise Drop("the word list doesn't let %s %s%s" % (w.kinds_text(kx), "be '%s'" % p if ky is None or p in ('in', 'at', 'on') else "'%s'" % p, ' ' + (w.kinds_text(ky) if ky != ('claim',) else 'that') if ky else ''), True)
        if k in ('prior', 'post') and sub(f[1]) and f[1][0] == 'edge': self.instant(f[1])
        if k in ('during', 'overlap', 'window', 'after', 'before', 'apart'):
            if f[1][0] in ('edge', 'date'): self.instant(f[1])
            elif not w.fits(self.kind(f[1]), ('event',)): raise Drop('%s has no time' % w.kinds_text(self.kind(f[1])), vague=True)
            if f[1] == f[2]: raise Drop("a time can't be measured from itself")
            if k == 'window' or k in ('after', 'before') and f[2][0] != 'date': self.instant(f[2])
        if k in ('during', 'overlap') and f[2][0] != 'date' or k == 'inside' and f[2][0] == 'period' and f[2][1][0] != 'date':
            y = f[2] if k != 'inside' else f[2][1]
            if not w.fits(self.kind(y), ('lasting event',)): raise Drop("nothing can happen during %s: it has no start and end" % w.kinds_text(self.kind(y)))
        if k == 'inside' and f[2][0] != 'period':
            for t in f[2][1:]:
                if sub(t): self.instant(t)
        if k == 'at' and sub(f[1]): self.instant(f[1])
        for c in f:
            if sub(c): self.check(c)
    def dim(self, t):               # what an amount is measured in
        if t[0] == 'num': return t[2]
        if t[0] == 'plus': return self.dim(t[1])
        name, ks = t[1], (t[4],) if t[0] == 'agg' else self.kind(t[2])
        if name == 'lasts':
            if not self.w.fits(ks, ('lasting event',)): raise Drop("%s doesn't last. In the word list, 'lasting event' does" % self.w.kinds_text(ks), True)
            return 'time'
        a = self.w.amounts[name]
        if not (all(self.w.fits((k,), a.kinds) for k in ks) if t[0] == 'amount' and t[2][0] == 'role' else self.w.fits(ks, a.kinds)): raise Drop("the word list doesn't give %s a %s: %s has one" % (self.w.kinds_text(ks), name, self.w.kinds_text(a.kinds)), True)
        return a.dim
    def like(self, x, y):           # only like is compared with like
        a, b = self.dim(x), self.dim(y); w = self.w; n, o = (x, y) if x[0] == 'num' else (y, x); name = o[1]
        if n[0] == 'num' and name != 'lasts':
            if a != b: raise Drop("the word list gives '%s' %s, so say %s" % (name, w.measured_in(w.amounts[name]), "'... %s'" % w.amounts[name].unit if w.amounts[name].unit else 'only the number'), True)
            if low := w.amounts[name].too_low(n[1]): raise Drop(low, True)
        elif a != b: raise Drop("a %s and a %s aren't measured in the same unit, so they can't be compared" % (x[1], y[1]), True)
        if x == y: raise Drop('nothing can be compared with itself')
    def misfit(self, ev, role, ks, x):
        v = self.w.verb_of.get(ev); a = self.w.kinds_text(x)
        if v and role == v.subject: raise Drop("%s can't %s: the word list says %s does" % (a, v.base, self.w.kinds_text(ks)), True)
        if v and role == 'of': raise Drop("the word list says you %s %s, not %s" % (v.base, self.w.kinds_text(ks), a), True)
        raise Drop("the word list wants %s after '%s', not %s" % (self.w.kinds_text(ks), role, a), True)
    def coargs(self, f, picks):     # "the robot repairs it": 'it' isn't the robot
        if f[0] == 'and' or f[0] == 'q':
            got = {}
            for c in ([f] if f[0] == 'and' else f[4:]):
                for a in (c[1:] if c[0] == 'and' else (c,)):
                    if a[0] == 'fills': got.setdefault((a[2], a[3]), []).append(a[1])
            if any(len(r) > 1 and x in picks for (_, x), r in got.items()): raise Drop("'it' can't be the one that does it")
        for c in f:
            if sub(c): self.coargs(c, picks)
    def results(self, f):
        """-> [(formula, {position of 'it': what it means})], and the readings of 'it' that were ruled out"""
        g = self.run(f)
        if not self.its: self.check(g); return [(g, {})], []
        out, no = [], []; ps = sorted(self.its)
        for xs in itertools.product(*[self.its[p] for p in ps]):
            pick = dict(zip(ps, xs))
            try: g = self.run(f, (), pick); self.check(g); self.coargs(g, xs); out.append((g, {p: self.say(x) for p, x in pick.items()}))
            except Drop as e: no.append(e)
        if not out: raise no[0]
        return out, no

def opens(f): return ([f[1]] if f[0] == 'open' and len(f) > 1 else []) + [r for c in f if sub(c) for r in opens(c)]
def canon(f, env=None, d=0):
    """The same formula gives the same tuple: variables numbered, 'and' and 'or' sorted"""
    env = env or {}; k = f[0]
    if k == 'q':
        e = {**env, f[2]: d}
        if f[1] != 'all' and f[1][0] != 'share': return ('q', f[1], d, f[3], canon(('and', f[4], f[5]), e, d + 1))         # "there is a door that ..." and "a door ..." are the same
        return ('q', f[1], d, f[3], canon(f[4], e, d + 1), canon(f[5], e, d + 1))
    if k == 'agg': return (*f[:3], d, f[4], canon(f[5], {**env, f[3]: d}, d + 1), *[canon(m, env, d) for m in f[6:]])
    if k == 'v': return ('v', env.get(f[1], f[1]))
    if k == 'cmp':                  # larger than Y is the same as Y smaller than
        op, x, y = f[1], canon(f[2], env, d), canon(f[3], env, d); x, y, n = (x, y[1], y[2]) if y[0] == 'plus' else (x, y, None)
        if op[0] == '>' or op == '=' and repr(x) > repr(y): op, x, y, n = op.replace('>', '<'), y, x, n and (n[0], -n[1], n[2])
        return ('cmp', op, x, ('plus', y, n) if n else y)
    if k == 'is': return ('is', *sorted((canon(c, env, d) for c in f[1:]), key=repr))
    if k in ('and', 'or'):
        cs = {x for c in f[1:] for y in [canon(c, env, d)] for x in (y[1:] if y[0] == k else (y,)) if k == 'or' or x != ('true',)}; return (k, *sorted(cs, key=repr)) if len(cs) != 1 else cs.pop()
    return tuple(canon(c, env, d) if sub(c) else c for c in f)
