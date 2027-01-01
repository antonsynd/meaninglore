"""From a syntax tree to a formula.

Formulas: ('and', ...) ('or', ...) ('not', f) ('true',) ('q', kind-of-quantifier, variable, noun, which, body)
  ('fills', role, event, x) ('fixed', pred, x, y) ('holds', pred, x, y, moment) ('inside', moment, period) ('is', x, y)
  ('over', event, moment): it has ended by then
  ('during'|'overlap'|'after'|'before', x, y) ('window', x, y, lo, hi, 'after'|'before') ('apart', x, y, d)
  ('cmp', '='|'<'|'<='|'>'|'>=', x, y), x and y amounts or numbers
  A quantifier is 'all', 'ex', (comparison, n) or ('share', comparison, part): at least 9/10 of those that 'which' describes
  ('open', reason): something the sentence leaves out. A reader still sees the reading, so it counts, but it can't be accepted.
Terms: ('v', variable) ('name', n) ('role', r, event) ('edge', 'start'|'end', x) ('unit', n) ('date', first ms, last ms) ('that', pred, x, y, yes)
  ('amount', name, x), where the name 'lasts' is how long x lasts, ('num', n, what it is measured in), ('plus', amount, amount or number), ('times', amount, number)
  and ('agg', amount, 'average'|'total', variable, noun, which): over everything that 'which' describes
  An amount that events change has a moment at the end: ('amount', name, x, moment), ('agg', ..., moment)
Moments: ('prior', event) ('post', event) ('at', edge) ('now',) or a variable of kind 'moment'."""
import itertools
from .words import Refused, an, number, plural

class Drop(Exception):
    """An impossible reading. from_words: only the word list rules it out, so the author is told. vague: show a better reason if there is one."""
    def __init__(self, why, from_words=False, vague=False): Exception.__init__(self, why); self.why, self.from_words, self.vague = why, from_words, vague
class Unclear(Refused):
    """The words themselves leave something open that brackets can't settle: refuse the sentence whatever else it could mean."""

TRUE = ('true',); _n = itertools.count(1)
KNOWING = {'know', 'remember', 'recall'}
def AND(*fs):
    out = []
    for f in fs: out += f[1:] if f[0] == 'and' else () if f == TRUE else (f,)
    return TRUE if not out else out[0] if len(out) == 1 else ('and', *out)
def settle(m, f):
    """What a formula needs once it is known what every word refers to: whose first one it is, a rule about the first one is kept when there is none, and nothing comes after itself"""
    w = m.w; kind = lambda x: m.vars[x].noun
    def whose(f, env, pos):     # "every request ... the first failure": of all, or its own?
        if f[0] == 'q':
            v = f[2]
            if v in m.firsts:
                for r, ks in w.event_roles.get(f[3], {}).items():
                    o = next((o for o in env if w.might((kind(o),), ks)), None)
                    if o and not linked(f[4], v, env): raise Unclear("that can be the first, second or last %s of all, or the one of each %s. %s for the one of all" % (f[3], kind(o), "Say '... %s %s the %s', or start the sentence with 'After the first %s, ...'" % (f[3], r, kind(o), f[3]) if r in ('of', 'by') else "Start the sentence with 'The first %s ...'" % f[3]))
            elif not m.vars[v].hidden and (f[1] != 'ex' or not pos): env = env + (v,)
            whose(f[4], env, pos != (f[1] == 'all')); whose(f[5], env, pos)
        else:
            for x in f:
                if isinstance(x, tuple) and x: whose(x, env, pos != (f[0] == 'not'))
    def linked(f, v, env): return isinstance(f, tuple) and (f[:1] == ('fills',) and f[2] == ('v', v) and any(contains(f[3], ('v', o)) for o in env) or any(linked(x, v, env) for x in f))
    def pull(f, inside, out):   # takes "the first X" and "or there is nothing to take the average of" out of a count or an 'a', where having none would break the rule or fill the count
        free = lambda g: not any(contains(g, ('v', x)) for x in inside)
        if f[0] == 'or' and f[1][0] == 'not' and f[1][1][0] == 'q' and f[1][1][2] in m.none and free(f[1]): out.append(lambda g: ('or', f[1], g)); return pull(f[2], inside, out)
        if f[0] == 'q':
            v = f[2]
            if m.firsts.get(v) is False and free(f[4]): out.append(lambda g: ('q', 'all', *f[2:5], g)); return pull(f[5], inside, out)
            inner = inside + (v,); return (*f[:4], f[4] if f[1] == 'all' else pull(f[4], inner, out), pull(f[5], inner, out))
        return (f[0], *[pull(x, inside, out) for x in f[1:]]) if f[0] in ('and', 'or') else f
    def first(f):
        if f[0] in ('and', 'or'): return (f[0], *map(first, f[1:]))
        if f[0] == 'q' and f[1] == 'all': return (*f[:5], first(f[5]))
        out = []; f = pull(f, (), out)
        for around in reversed(out): f = around(f)
        return f
    def so_far(f, vs=()):       # "knows every opening": every one that is over by then. vs: the variables of 'every ...' around it, if nothing between turns the sentence round
        if f[0] == 'holds': return ('or', NOT(('over', f[3], f[4])), f) if f[3] in vs and f[1].split()[0] in KNOWING and not contains(f[4], f[3]) else f
        if f[0] == 'q':
            v = f[2]; every = v in m.known_each and not dated(f[4], ('v', v))         # with a time of its own it's about those and no others
            return (*f[:4], so_far(f[4]), so_far(f[5], (*vs, ('v', v)) if f[1] == 'all' and every else vs if f[1] in ('all', 'ex') else ()))
        return tuple(so_far(x, vs if f[0] in ('and', 'or') else ()) if isinstance(x, tuple) and x and isinstance(x[0], str) else x for x in f)
    def apart(f):               # an answer isn't within 5 s after itself
        f = tuple(apart(x) if isinstance(x, tuple) and x else x for x in f)
        if f[0] != 'window': return f
        x, y = [t[2] if t[0] == 'edge' else t for t in f[1:3]]
        return AND(NOT(('is', x, y)), f) if x[0] == y[0] == 'v' and x != y and w.might((kind(x[1]),), (kind(y[1]),)) else f
    def others(f, bound=(), known=(), alls=()):     # "Ana must be taller than every guard": than every other one
        if f[0] == 'q': return (*f[:4], others(f[4], (*bound, f[2]), known, alls), others(f[5], (*bound, f[2]), (*known, *(f[4][1:] if f[4][0] == 'and' else (f[4],))), alls + (f[2],) * (f[1] == 'all')))
        if f[0] == 'agg': bound = (*bound, f[3])
        far = f[0] == 'cmp' and f[3][0] in ('plus', 'times'); b = base(f[3]) if f[0] == 'cmp' else None
        if f[0] == 'cmp' and (far or f[1] in '<>') and f[2][0] == b[0] == 'amount' and f[2][1] == b[1]:
            x, y = f[2][2], b[2]; ks = [*map(m.kinds, (x, y))]; last = max((t[1] for t in (x, y) if t[0] == 'v'), key=bound.index, default=None)
            if last in m.each and last in alls and all(ks) and w.might(*ks) and not {NOT(('is', x, y)), NOT(('is', y, x))} & {*known}: return ('or', ('is', x, y), f)
        return tuple(others(x, bound, known, alls) if isinstance(x, tuple) and x else x for x in f)
    whose(f, (), True); return apart(others(so_far(first(f))))
CLOCKS = ('hours', 'days')      # times that come back: between 9:00 and 17:00, on a Friday
PENDING = ('pending',)          # stands for the moment of an amount that can change, until the verb says which
def at(t, m): return m if t == PENDING else tuple(at(x, m) if isinstance(x, tuple) else x for x in t)
def leaves(t): return leaves(t[1]) + leaves(t[2]) if t[0] == 'plus' else leaves(t[1]) if t[0] == 'times' else [t] if t[0] != 'num' else []          # the amounts in it
def base(t): xs = leaves(t); return xs[0] if len(xs) == 1 else t         # "5 cm more than her height", "twice her height": her height
def untimed(t): return (*t[:{'amount': 3, 'agg': 6}[t[0]]], PENDING) if t[0] in ('amount', 'agg') and moments(t) else tuple(untimed(x) if isinstance(x, tuple) else x for x in t) if t[0] in ('plus', 'times') else t
COUNT = ('agg', None, 'count')
NUMBERS = ('amount', 'agg', 'plus', 'times')
def moments(t): return tuple(m for m in t[{'amount': 3, 'agg': 6}.get(t[0], len(t)):] if m != PENDING)         # the moment of an amount that events change, if it has one
def dated(f, x): return isinstance(f, tuple) and (len(f) > 1 and f[0] in ('after', 'before', 'during', 'overlap', 'window', 'inside') and contains(f[1], x) or any(dated(c, x) for c in f))         # does it say when x is?
def contains(f, x): return f == x or isinstance(f, tuple) and any(contains(c, x) for c in f)
def NOT(f): return ('not', f)
class Var:
    """Everything a binder has to remember about its variable."""
    def __init__(self, noun, pos=0, label=None, hidden=False): self.id = 'v%d' % next(_n); self.noun, self.pos, self.label, self.hidden = noun, pos, label, hidden; self.split = False         # split: it belongs to one of two parts joined with 'and' or 'or'
class Ctx:
    """What a phrase can see around it."""
    def __init__(self, **k): self.__dict__.update(dict(lift=None, anchor=None, implicit=False, moment=None, need=False, front=(), whiles=(), ante=False, event=None, never=False, deep=False, unless=None, so=False, outside=None, later=None, refer=None, present=False, same=None)); self.__dict__.update(k)
    def but(self, **k): return Ctx(**{**self.__dict__, **k})
TOP = Ctx(); ASK = Ctx(so=True, present=True)      # later: what is said of someone just before the action, and waits for it. refer: that moment. present: "has opened" is about now. so: this says what is so, it doesn't ask for it. "The first request" or "an average" then needs one to be there

def hoist(p, front=False, every=None):     # the 'every ...' or "the first ..." in a time phrase, and the phrase with something else there
    every = p[0] in ('during', 'between', 'from') if every is None else every        # "every" only where the phrase opens with it
    for i, x in enumerate(p):
        if not isinstance(x, tuple) or not x: continue
        if x[:2] == ('clause', 'every') or every and p[0] in ('period', 'edge') and x[:2] == ('np', 'every'): return x, lambda y: (*p[:i], y, *p[i + 1:])
        if x[0] == 'np' and x[1][0] == 'nth' and (front or x[1][2] == 'all'): return ('np', (*x[1][:2], 'all', *x[1][3:]), *x[2:]), lambda y: (*p[:i], y, *p[i + 1:])
        if x[0] in ('pt', 'edge', 'period', 'next', 'from'):
            n, fill = hoist(x, front, every and i == 1)
            if n: return n, lambda y: (*p[:i], fill(y), *p[i + 1:])
    return None, None
def plug(p, bound):             # put what was hoisted back in its place
    return bound[p[1]] if p[:1] == ('hole',) else tuple(plug(x, bound) if isinstance(x, tuple) else x for x in p)
def clause(p):                  # the '(before) the thief enters the vault' in a time phrase, and whether it can happen more than once
    n = p[3 if p[0] == 'window' else 1] if p[0] in ('window', 'after', 'before') else None
    return (n[1], not any(i[0] == 'nth' for i in unwrap(n[1][3])[1])) if n and n[0] == 'pt' and n[1][0] == 'clause' else (None, False)
AROUND = ('goes on', 'tp', 'count', 'nth', 'frame', 'total', 'period', 'each', 'pp', 'adv', 'size')
def unwrap(v):                  # what a verb phrase is about, and what was attached around it, innermost first
    items = ()
    while v[0] in AROUND: items = ((v[0], *v[2:]), *items); v = v[1]
    return v, items
class Meaning:
    def __init__(self, words): self.lifts = 0; self.w = words; self.vars = {}; self.none = set(); self.each = set(); self.known_each = set(); self.firsts = {}      # firsts: {the variable of "the first X": does the sentence say what is so?}
    def var(self, *a, **k): v = Var(*a, **k); self.vars[v.id] = v; return v.id
    def part(self, make):
        had = {*self.vars}; f = make()
        for i in self.vars.keys() - had: self.vars[i].split = not self.vars[i].hidden and self.vars[i].pos is not None
        return f
    def q(self, kind, v, which, body): return ('q', kind, v, self.vars[v].noun, which, body)

    # ================= things
    def thing(self, n, k, c):
        """n: a noun phrase; k: what is said of it. First in the sentence means widest scope."""
        t = n[0]
        if t == 'np':
            if len(n) > 3 and not c.ante:       # a wording that is refused, but it counts as a reading
                m = n[2][1]; why = {'a': "after 'not', 'no' or 'never', say 'any %s': '%s' can mean none, or not one of them" % (m, an(m)), 'every': "'not ... every %s' can mean none, or not all. Say 'any %s' for none" % (m, m),
                    'any': "'any %s' here can mean some or every. Say '%s' or 'every %s'" % (m, an(m), m)}.get(n[1], "'not' with a number can be read in two ways. Say 'any ...' or 'more than ...'")
                return AND(self.thing(n[:3], k, c), ('open', why))
            det, noun = n[1], n[2]; _, kind, mods, label, pos = noun; how = det[0] == 'nth' and isinstance(det[1], tuple) and det[1][0]         # what it is that only this one does. 'bestof': the tallest
            if c.ante and det not in ('a', 'any'): raise Unclear("in a 'When', 'If' or 'While' clause use 'a' or 'the': it already covers every case" if det[0] != 'nth' else "'the %s that ... the most ...' can't go in a 'When', 'If' or 'While' clause. Put it in the rule" % kind if how and how != 'bestof' else "'the %s %s' can't go in a 'When', 'If' or 'While' clause. Say '%s that is the %s %s'" % (self.most(det[1]), kind, an(kind), self.most(det[1]), kind) if how else "'the first ...' and 'the last ...' can't go in a 'When', 'If' or 'While' clause. Put them in the rule, as in '... within 5 s after the first %s'" % kind)
            v = self.var(kind, pos, label); x = ('v', v); inner = c.but(lift=None, ante=False)
            if c.later is not None:
                if det in ('every', 'no') or det[0] == 'share':
                    for w in c.later: w[1] = False          # "a guard that has entered the vault" and then "every door": just before which opening?
                if not (c.moment or c.anchor) and det != 'every' and det[0] not in ('share', 'nth') and (late := [m for m in mods if waits(m)]):
                    noun = (*noun[:2], tuple(m for m in mods if m not in late), label, pos)
                    def k(y, k=k, w=[lambda e: AND(*[self.describe(m, x, self.within(c).but(refer=e), kind) for m in late]), None]):
                        c.later.append(w); f = k(y); c.later.pop(); return f if w[1] else AND(f, ('open', WHEN))
            if det in ('a', 'any'):
                if c.lift is not None: c.lift.append(v); return AND(self.which(noun, x, c.but(ante=False)), k(x))
                return self.q('ex', v, self.which(noun, x, inner), k(x))
            which = self.which(noun, x, inner)
            if det[0] == 'share':
                if c.front and self.w.is_a(kind, 'event'): raise Unclear("that can be a share of all of them, or only of those in that time. Say 'at least 90% of requests during ... must ...', or 'For every ... X, at least 90% of requests during X must ...'")
                f = self.q(det, v, which, k(x)); return AND(self.fresh(self.q('ex', v, TRUE, which)), f) if c.so else f
            if det[0] == 'nth':
                if c.front and self.w.is_a(kind, 'event'): raise Unclear("that can be the %s %s of all, or of those in that time. Say 'For every ... X, ... the %s %s during X ...', or leave the other time out" % ((self.most(det[1]), kind) * 2 if how else ('first, second or last', kind, 'first', kind)))
                if how == 'mostof' and (c.front or c.whiles) and not timed(det[1]): raise Drop("that can be the most in that time, or the most of all. Say '... the most %s during the ...'" % plural(det[1][2][1]))
                it = self.top(det[1][1], noun, x, inner) if how == 'bestof' else self.vp(given(det[1], noun), x, self.within(inner)) if how else self.nth(det[1], v, which)
                self.firsts[v] = c.so; how or self.each.add(v); return self.q('ex' if c.so else det[2], v, AND(which, it), k(x))          # settle() has the rest
            if det == 'every': self.each.add(v)
            if det == 'every': return self.q('all', v, which, k(x))
            if det == 'no': return NOT(self.q('ex', v, which, k(x)))
            return self.q(det, v, which, k(x))
        if t in ('both', 'either'):
            if t == 'both' and c.ante: raise Unclear("'and' between two things in a 'When' clause can mean together or each. Write one sentence for each")
            c = c.but(lift=None); return (AND if t == 'both' else lambda *a: ('or', *a))(self.thing(n[1], k, c), self.thing(n[2], k, c))
        if t == 'described':    # "the request during a maintenance": which request is already settled, so this can be seen but not accepted
            if not self.w.is_a(n[1][0], 'event'): raise Drop('%s has no time' % an(n[1][0]), vague=True)
            return AND(k(('ref', *n[1])), ('open', "'the %s' already says which one, so it takes no description" % n[1][0]))
        if t == 'clause': return self.happens(n, k)
        if t == 'that': return self.belief(n, k, c)
        if t == 'agg' and len(n) == 5:          # with 6 it is already worked out: "the average ... must ... and must not ..."
            _, fn, name, noun, pol = n; v = self.var(noun[1], noun[4], noun[3]); which = self.which(noun, ('v', v), c.but(lift=None)); a = ('agg', name, fn, v, noun[1], which, *self.pending(name))
            if fn == 'total' or pol == 'ask': return k(a)
            some = self.fresh(self.q('ex', v, TRUE, which))
            if c.outside is not None: c.outside.append(some); return k(a)          # "not larger than the average": there is one
            if pol != 'pos' or c.ante or c.so: return AND(some, k(a))
            self.none.add(some[2]); return ('or', NOT(some), k(a))         # nothing has no average: a rule about it is kept
        if t == 'howmany': return k(self.number(n[1], c.but(moment=c.moment or PENDING) if self.moving(n[1]) else c))
        if t == 'amt': return self.thing(n[2], lambda y: k(self.amount(n[1], y)), c)
        if t == 'times': return self.thing(n[1], lambda a: k(('times', a, n[2])), c)
        if t == 'sum': return self.thing(n[1], lambda a: self.thing(n[2], lambda b: k(('plus', a, b if n[3] > 0 else ('num', -b[1], b[2]) if b[0] == 'num' else ('times', b, -1))), c), c)
        if t == 'was': raise Drop("say 'than it was ...', or 'than the ... of ...'", vague=True)
        if t in ('amtat', 'then'):      # an amount with a moment of its own. 'then': the same amount as the one it's compared with
            way, p = n[2 if t == 'amtat' else 1]; x = p[2] if way == 'at' else p
            if t == 'then' and (not c.same or n[2] and c.same[1] and self.w.might(self.kinds(c.same[0][2]), ('person',))): raise Drop("say whose: '... than Ana was at ...', or 'than the ... of Ana was at ...'" if c.same else "say what of it: 'the ... of ...'", vague=True)
            def fixed(a, e):
                if not any(x[0] != 'num' and self.changing(x) for x in leaves(untimed(a))): raise Drop("that never changes, so it takes no time", True)
                return k(at(a, ('at', ('edge', p[1], e)) if way == 'at' else ({'before': 'prior', 'after': 'post'}[way], e)))
            whose = n[1][3] if t == 'amtat' and n[1][0] == 'agg' else n[1][2][2] if t == 'amtat' and n[1][0] == 'amt' and n[1][2][0] == 'np' else None
            if whose and c.moment and self.moving(whose): raise Unclear("it isn't clear whether that time is when the amount was that, or when those %s were so. Say which ones in another way, such as 'all %s that opened ...'" % ((plural(whose[1]),) * 2))
            return self.thing(self.edge(p) if way == 'at' else p, lambda e: fixed(untimed(c.same[0]), e) if t == 'then' else self.thing(n[1], lambda a: fixed(a, e), c), c)
        if t == 'plus':
            _, y, d, why = n; many = self.w.quantity(abs(d[1]), d[2])
            if why == 'low': raise Unclear('a difference is more than 0')
            self.sure(why, many)
            return self.thing(y, lambda b: k(('plus', b, d)), c)
        return k(self.term(n))
    def kinds(self, x): return self.w.kinds_of(x[1]) if x[0] == 'name' else (self.vars[x[1]].noun,) if x[0] == 'v' else (x[1],) if x[0] == 'ref' else ()          # of a term, as far as it is known here
    def most(self, v): return 'first, second or last' if v[0] != 'bestof' else next(w for o, w in self.w.amounts[v[1][0]].most if o == v[1][1])
    def top(self, k, noun, x, c):   # nobody that the words describe has more. When several have the most, each of them is "the tallest"
        name, op = k; word = self.most(('bestof', k))
        if self.w.amounts[name].changes and not c.moment: raise Unclear("who is the %s can change, so put a time in front: 'At the end of ..., the %s %s ...'" % (word, word, noun[1]))
        w = self.var(noun[1], hidden=True); of = lambda y: at(self.amount(name, y), c.moment); return NOT(self.q('ex', w, self.which(noun, ('v', w), c), ('cmp', op, of(('v', w)), of(x))))
    def best(self, v, x, c, items):
        _, k, noun = v
        said = lambda m: AND(TRUE if (ks := self.kinds(x)) and all(self.w.is_a(k, noun[1]) for k in ks) else ('isa', x, noun[1]), self.which(noun, x, i := self.within(c).but(moment=m, lift=None)), self.top(k, noun, x, i))
        if self.constant(v, x):
            if items or c.front or c.whiles: raise Drop('that never changes, so it takes no time and no count', True)
            return said(c.moment)
        self.lasting_items(items, 'being the most of them', None); return self.when(said, 'being the most of them', c, items)
    def number(self, noun, c, said=None):       # how many there are of them, or how many of them have said() said of them
        v = self.var(noun[1], noun[4], noun[3]); x = ('v', v); c = c.but(lift=None); return (*COUNT, v, noun[1], AND(self.which(noun, x, c), said(x) if said else TRUE))
    def compared(self, v, x, c, items):         # "opens more doors than the thief"
        _, act, (op, extra), noun, other, does = v
        if does and any(i[0] == 'tp' for i in items): raise Unclear("it isn't clear whether that time is for both. Put it in front: 'During ..., ...'")
        if extra and not extra[2][1]: raise Unclear('a difference is more than 0')
        if extra and extra[3]: self.sure(extra[3], number(abs(extra[2][1])))
        if not does and any(self.w.might(self.whom(o), (noun[1],)) for o in parts(other)): raise Unclear("that can mean more than someone else does, or more than only that one. Say '... than ... %s'" % ('did' if 'past' in repr(act) else 'does'))
        ks = self.kinds(x); alone = ks and self.w.might(ks, self.whom(other)) and (other[0] == 'np' and other[1] == 'every' or x[0] == 'v' and x[1] in self.each and not c.ante and not c.so)        # than every other one
        def say(c, items=()):
            n = lambda s: self.number(noun, c, lambda y: self.vp(act, s, c, y, items))
            beats = lambda y: ('cmp', op, n(x), ('plus', n(y), extra[2]) if extra else n(y))
            return self.thing(other, lambda y: ('or', ('is', x, y), beats(y)) if alone else beats(y), c)
        return self.each_time(act, x, c, items, say)
    def pending(self, name): return (PENDING,) if name in self.w.amounts and self.w.amounts[name].changes else ()
    def amount(self, name, x): return ('amount', name, x, *self.pending(name))
    def sure(self, why, many):
            if why == 'bare': raise Unclear("'%s more' can mean exactly that much, or at least that much. Say which" % many)
            if why in ('more than', 'at least'): raise Unclear("it isn't clear whether that rules out the other way round too. Say '... must not be %s %s ... than ...'" % (why, many))
    def whom(self, n): return self.kinds(n) if n[0] != 'np' else (n[2][1],)
    def each_time(self, act, x, c, items, say):         # how many at a moment, or how many in the time that the sentence gives
        if any(q != 'nth' for i in items if i[0] == 'tp' for q, _ in in_time(i[1])): raise Unclear("it isn't clear whether that counts for each one or for all of them together. Put the time in front: 'During every ..., ...'")
        if any(i[0] in ('count', 'nth', 'frame', 'total', 'period') for i in items): raise Unclear('count one thing at a time')
        if self.constant(act, x):
            if items or c.front or c.whiles: raise Drop('that never changes, so it takes no time and no count', True)
            return say(c)
        if self.lasts(act, x): self.lasting_items(items, 'this', None); return self.when(lambda m: say(c.but(moment=m, front=(), whiles=())), 'this', c, items)
        if c.moment not in (None, ('now',)) and not any(i[0] == 'tp' for i in items): raise Drop("it isn't clear in which time that counts. Say 'during ...' right after it")
        return say(c.but(moment=None), items)
    def most_of(self, v, x, c, items):          # "opened the most doors": at least one, and nobody else opened more
        _, act, noun, among = v
        if not among: raise Unclear("say among whom: 'the guard that ... the most ...', or compare: 'more ... than every guard'")
        def say(c, items=()):
            n = lambda s: self.number(noun, c, lambda y: self.vp(act, s, c, y, items)); w = self.var(among[1], hidden=True); mine = n(x)
            return AND(('cmp', '>=', mine, ('num', 1, None)), NOT(self.q('ex', w, self.which(among, ('v', w), c), ('cmp', '>', n(('v', w)), n(x)))))
        return self.each_time(act, x, c, items, say)
    def moving(self, noun):         # can something in this description change?
        for m in noun[2]:
            if m[0] == 'is' and not self.is_fixed(m[1]) or m[0] == 'pp' and m[1] in self.w.states and not self.w.is_a(noun[1], 'event') or m[0] in ('rel', 'relobj', 'suchthat') and not timed(v := m[1] if m[0] == 'rel' else m[2]) and any(self.lasts(x, ('v', None)) and not self.constant(x, ('v', None)) for x in self.cores(v)): return True
    def nth(self, k, v, core):      # it is the k-th that core describes. Of two at the same time, either can be the first
        kind = self.vars[v].noun
        if not self.w.is_a(kind, 'event'): raise Unclear("'the first ...' and 'the last ...' go with things that happen, and %s doesn't. Say '... for the first time'" % an(kind))
        at = lambda x: ('edge', 'start', ('v', x)) if self.w.is_a(kind, 'lasting event') else ('v', x)
        def others(q, rel): w = self.var(kind, hidden=True); return ('q', q, w, kind, TRUE, AND(self.fresh(core, {v: w}), rel(at(w), at(v))))
        if k == -1: return NOT(others('ex', lambda x, y: ('after', x, y)))
        if k == 1: return NOT(others('ex', lambda x, y: ('before', x, y)))
        return AND(others(('<=', k - 1), lambda x, y: ('before', x, y)), others(('>=', k), lambda x, y: NOT(('after', x, y))))
    def happens(self, n, k):        # "before the thief enters the vault": k is said of every entry, or of any
        _, q, s, v = n; cores = self.cores(v)
        if len(cores) != 1 or cores[0][0] not in ('event', 'passive') or negated(v): raise Unclear("after 'before' or 'after', say one thing that happens")
        verb = self.w.verbs[cores[0][1]]
        if self.w.is_a(verb.kind, 'lasting event'): raise Unclear("%s lasts, so that can count from its start or its end. Start with 'When ...', and say 'the start of the %s' or 'the end of the %s'" % (an(verb.kind), verb.kind, verb.kind))
        return self.occasion(s, v, k, 'all' if q == 'every' else 'ex')
    def occasion(self, n, v, k, q='all'):
        verb = self.w.verbs[self.cores(v)[0][1]]; ev = ('v', self.var(verb.kind, hidden=not verb.noun)); lift = []; c = Ctx(lift=lift, anchor=ev, implicit=True, ante=True)
        f = self.q(q, ev[1], self.thing(n, lambda x: self.vp(v, x, c.but(event=ev)), c), k(ev))
        for x in reversed(lift): f = self.q(q, x, TRUE, f)
        return f
    def belief(self, n, k, c):      # someone believes plain facts, so 'every door' is each of them and 'a door' is a particular one
        _, x, p, y, yes = n; qs = [q for d in (x, y) if d and d[0] != 'that' for q in ([('either', '')] if d[0] == 'either' else in_thing(d))]
        if any(q not in ('every', 'a', 'any', 'both') for q, _ in qs): raise Unclear("what someone believes or knows takes 'every ...', 'a ...' or a name. Write one sentence for each thing")
        if qs and not yes: raise Unclear("'not' inside what someone believes or knows goes with names only. Write one sentence for each")
        end = lambda a, b: k(('that', p, a, b, yes, self.is_fixed(p))); return self.thing(x, lambda a: self.thing(y, lambda b: end(a, b), c) if y else end(a, None), c)
    def term(self, n):
        t = n[0]
        if t == 'of': return ('of', n[1], self.term(n[2]))
        return n                # ref, name, lab, it, described: settled by resolve()
    def is_fixed(self, p): return isinstance(p, tuple) or p in self.w.fixed
    def within(self, c): return c.but(front=(), whiles=(), need=c.deep and c.need, deep=False, event=None, ante=False, never=False, unless=None, outside=None, later=None)       # what a description sees of the sentence
    def which(self, noun, x, c):
        c = self.within(c); return AND(*[self.describe(m, x, c, noun[1]) for m in noun[2]])
    def describe(self, m, x, c, kind):
        t = m[0]; event = self.w.is_a(kind, 'event')
        if t == 'is': return self.vp(('state', m[1], None), x, c)
        if t == 'rel':
            if m[2] == 'who' and not self.w.is_a(kind, 'person'): raise Drop("'who' is for people: write 'that'")
            return self.vp(m[1], x, c)
        if t == 'relobj': return self.thing(m[1], lambda s: self.vp(m[2], s, c, x), c.but(ante=False))
        if t == 'suchthat': return self.thing(m[1], lambda s: self.vp(m[2], s, c), c)
        if t == 'without': return NOT(self.having(m[1], x, c.but(lift=None)))
        if t == 'tp':
            if not event: raise Drop('%s has no time' % an(kind), vague=True)
            return self.time(m[1], x, c)
        if t == 'same': return self.related(kind, m[1], x, ('sameas', m[2]))
        if t == 'pp':
            if event and self.role(kind, m[1]): return self.thing(m[2], lambda y: ('fills', self.role(kind, m[1]), x, y), c)
            if m[1] in self.w.states: return self.vp(('state', m[1], m[2]), x, c)
            if m[1] == 'with': return self.having(m[2], x, c)
            if event: return self.related(kind, m[1], x, None)
            raise Drop("%s can't be described with '%s ...'" % (an(kind), m[1]), True)
        raise ValueError(m)
    def having(self, n, x, c):
        if 'have' not in self.w.fixed: raise Drop("the word list doesn't say what can have what", True)
        return self.thing(n, lambda y: ('fixed', 'have', x, y), c)
    def role(self, kind, prep):
        rs = self.w.event_roles.get(kind, {})
        return prep if prep in rs else 'of' if prep == 'by' and set(rs) == {'of'} else None
    def related(self, kind, prep, x, y):
        r = self.role(kind, prep)
        if not r: raise Drop("the word list doesn't give %s a '%s ...'" % (an(kind), prep), True)
        return ('fills', r, x, y)

    # ================= what happens or holds
    def vp(self, v, x, c, gap=None, items=()):
        """x: the subject. items: what was attached around the verb, innermost first"""
        v, new = unwrap(v); items = (*new, *items); t = v[0]
        if any(i[0] == 'goes on' for i in items): return self.goes_on(v, x, c, gap, items)
        if t == 'not':
            for w in c.later or (): w[1] = False
            out = []; f = NOT(self.vp(v[1], x, c.but(lift=None, outside=out if all(x[0] == 'measure' for x in self.cores(v)) else None), gap, items)); return AND(*out, f)
        if t in ('and', 'or', 'shared'):
            if any(i[0] in ('count', 'frame', 'total', 'period', 'nth') for i in items): raise Unclear('a count after two actions can count each or both together. Count them one at a time')
            if c.event: raise Unclear("a 'When' clause takes one action. Write one sentence for each")
            c2 = c.but(lift=None) if t == 'or' else c
            if t == 'shared': return self.thing(v[4], lambda y: self.vp((v[1], v[2], v[3]), x, c, y, items), c)       # "answer or log every request": one object for both
            def part(p):        # what waits for the action goes with each of them
                old = [w[1] for w in c.later or ()]; f = self.part(lambda: self.vp(p, x, c2, gap, items))
                for w, o in zip(c.later or (), old): w[1] = w[1] is True and o is not False and (p is v[-1] or None)
                return f
            return (AND if t == 'and' else lambda *a: ('or', *a))(*[part(p) for p in v[1:]])
        if t in ('event', 'passive'): return self.event(v, x, c, gap, items)
        if c.unless:
            always = self.lasts(v, x) and not c.moment and not any(i[0] == 'tp' for i in items) and not c.front and ('all' if ('adv', 'always') in items else 'ex' if c.never else None)
            if always and not timed_or_fixed(self, v, x): m = self.var('moment', hidden=True); return self.q(always, m, TRUE, self.vp(v, x, c.but(moment=('v', m)), gap, tuple(i for i in items if i != ('adv', 'always'))))         # at each moment, unless it is so then
            return self.lifted(lambda c: self.vp(v, x, c, gap, items), c)
        if t in ('state', 'statepsv'): return self.state(v, x, c, gap, items)
        if x[0] == 'only' and t in ('perf', 'measure', 'best', 'compared'): raise Unclear("'only ... may' is for actions")
        if t == 'perf': return self.perfect(v, x, c, gap, items)
        if t == 'measure': return self.measure(v, x, c, items)
        if t == 'best': return self.best(v, x, c, items)
        if t == 'compared': return self.compared(v, x, c, items)
        if t == 'mostof': return self.most_of(v, x, c, items)
        if t == 'bestof': raise Drop("say of whom or of what: 'the %s ...'" % self.most(v), vague=True)
        if t == 'occurs':
            if any(i[0] != 'tp' for i in items): raise Drop("only a time phrase can follow '%s'" % v[2])
            if c.event: raise Unclear("name what happens in a 'When' clause")
            if any(clause(i[1])[1] and i[1][0] != 'before' for i in (*items, ('tp', v[1]))): raise Unclear("that can mean after each time, or after any of them. Say 'after an entry', with the noun for what happens")
            return AND(*[self.time(p, x, c, word=v[2]) for p in (v[1], *[i[1] for i in items], *c.front)], *[w(x) for w in c.whiles])
        raise ValueError(v)
    def spell(self, v, x, way, per, c, gap=None):       # how long something was so in a period, in total or without a break
        m = self.var('moment', hidden=True); return ('agg', 'lasts', way, m, 'moment', AND(('inside', ('v', m), per), self.vp(v, x, Ctx(moment=('v', m), so=True), gap)))
    def goes_on(self, v, x, c, gap, items):     # "must be awake for at least 2 h in total during every story night"
        (_, way, op, d), *more = [i for i in items if i[0] == 'goes on']; ts = [i[1] for i in items if i[0] == 'tp'] + list(c.front); cores = self.cores(v)
        if not all(self.lasts(y, x) and not self.constant(y, x) and y[0] != 'perf' for y in cores): raise Drop("'for 2 h' goes with something that can change, such as being in a place", vague=True)
        if more or len(ts) > 1 or any(i[0] not in ('tp', 'goes on') for i in items): raise Drop('say how long once, and in which time', vague=True)
        if x[0] == 'only': raise Unclear("'for 2 h' can't go in a 'When' clause or with 'only'")
        if self.w.unit: raise Unclear("a story counts in %ss, so nothing in it lasts for a time. Say 'throughout ...' or 'from ... until ...'" % self.w.unit)
        if not way: raise Unclear("that can be one stretch, or all of them together. Say '... without a break' or '... in total'")
        if not op: raise Unclear("say 'at least', 'at most' or 'exactly'")
        if ts and by_clock(ts[0]): raise Unclear("it isn't clear whether that is for each day, or for all of them together")
        if c.moment or not ts or ts[0][0] != 'during': raise Unclear("say in which time: '... in total during every ...'" if way == 'total' else "say in which time: '... without a break during every ...'")
        if any(q != 'nth' for q, _ in quantifiers(v)): raise Unclear("it isn't clear whether that is for each one, or for all together. Name one, or start with 'For every ..., ...'")
        return self.period(ts[0][1], lambda per: ('cmp', op, self.spell(v, x, way, per, c, gap), ('num', d, 'time')), c)
    def perfect(self, v, x, c, gap, items):     # "has opened the door": it happened, and was over by that moment
        self.lasting_items(items, 'what has happened', v[1][1:] if v[1][0] in ('event', 'passive') else None)
        if any(i[0] == 'tp' and i[1][0] not in ('at', 'some', 'throughout', 'now') for i in items): raise Drop('that time says when it happened', vague=True)
        core, own = unwrap(v[1])
        if only_timed(items) and (qs := quantifiers(v[1])) and any(in_time(i[1]) for i in items):        # what comes before the time is wider
            if gap is not None or core[0] not in ('event', 'passive') or len(qs) > len(in_thing(core[2])): raise Unclear("it isn't clear which comes first here. Put the time in front: 'At the end of ..., ...'")
            act = (core[0], core[1], 'gap')
            for i in own: act = (i[0], act, *i[1:])
            return self.thing(core[2], lambda y: self.perfect(('perf', act, v[2]), x, c, y, items), c)
        inner = Ctx(lift=c.lift, ante=c.ante, so=c.so)
        said = lambda m: self.vp(v[1], x, inner.but(whiles=(lambda e: ('over', e, m),)), gap); plain = not (items or c.front or c.moment or c.anchor)
        if plain and (c.refer or c.present and v[2] == 'now'): return said(c.refer or ('now',))
        if plain and not c.never: return AND(said(('open',)), ('open', WHEN))
        if not (c.anchor or c.refer) and any(i == ('adv', 'already') for i in items): raise Unclear("'already' is by then, and it isn't clear by when. For up to now, say '... has ...'")
        return self.when(said, 'what has happened', c, items)
    # ---- "unless": the rule is lifted when this is so. c.unless: (the condition, whether the rule forbids something)
    def condition(self, c, e=None):
        self.lifts += 1
        if c.unless[0][0] != 'cond': op, a, b = c.unless[0]; f = [self.condition(c.but(unless=(y, c.unless[1])), e) for y in (a, b)]; return AND(*f) if op == 'and' else ('or', *f)
        _, n, v = c.unless[0]
        if any(x[0] == 'occurs' for x in self.cores(v)): raise Drop("after 'unless', say something that is so", vague=True)
        if any(x[0] in ('event', 'passive') for x in self.cores(v)): raise Unclear("after 'unless', say something that is so, or that 'has' happened by then: 'unless Ana has opened the door'")
        now = None if timed_or_fixed(self, v, n) else c.moment or e and ('prior', e); cc = Ctx(anchor=c.anchor, moment=now, so=True); return self.thing(n, lambda x: self.vp(v, x, cc), cc)
    def lifted(self, k, c, e=None): f = k(c.but(unless=None)); g = self.condition(c, e); return AND(NOT(g), f) if c.unless[1] else ('or', g, f)
    def measure(self, v, x, c, items):
        name, op, y = v[1:]; what = "how long something lasts" if name == 'lasts' else "'%s'" % (name or (leaves(x)[0][1] if x[0] in NUMBERS else 'an amount'))
        if c.event: raise Unclear("a 'When' clause needs something that happens. Say 'If ...' for an amount")
        if not name and x[0] not in NUMBERS: raise Drop(self.of_what(y), vague=True)
        c = c.but(same=(self.amount(name, x), True) if name else (x, False))
        if (holding(y, 'amtat') or x[0] in NUMBERS and any(map(moments, leaves(x)))) and (self.changing(c.same[0]) or self.changing(y)) and not (items or c.moment or c.front or c.anchor and c.implicit): raise Drop("the other amount needs a time too", vague=True)
        if any(q not in ('nth', 'moment') for q, _ in at_own_time(y)): raise Unclear("it isn't clear whether that is one time for all. Start with 'For every ... X, ...'")
        if not self.constant(v, x):
            self.lasting_items(items, what, y); atom = lambda b, m: ('cmp', op, at(c.same[0], m), at(b, m)); c = c.but(outside=None)
            if only_timed(items): return self.thing(y, lambda b: self.when(lambda m: atom(b, m), what, c, items), c)         # what comes before the time is wider
            return self.when(lambda m: self.thing(y, lambda b: atom(b, m), c), what, c, items)
        if items or c.front or c.whiles: raise Drop('%s never changes, so it takes no time and no count' % what, True)
        if name == 'lasts' and self.w.unit: raise Unclear("a story counts in %ss, so nothing in it lasts for a time" % self.w.unit)
        return self.thing(y, lambda b: ('cmp', op, c.same[0], b), c)
    def of_what(self, y):           # "every request must be at most 5 MB"
        good = [a.name for a in self.w.amounts.values() if y[0] == 'num' and a.dim == y[2]]; return "say what of it: 'the %s of ...'" % (good[0] if len(good) == 1 else '...')
    def event(self, v, x, c, gap, items):
        if c.moment: raise Unclear("'%s' happens; it doesn't hold at a moment. Say 'during ...', or 'within ... after ...'" % v[1])
        verb = self.w.verbs[v[1]]; conds = []; order = []; passive = v[0] == 'passive'
        mine, other = ('of', 'by') if passive else (verb.subject, 'of')
        if passive and verb.subject == 'of': raise Drop("'%s' has no passive" % verb.base)
        e = c.event or ('v', self.var(verb.kind, hidden=True))
        def fill(r, y): return NOT(self.thing(y[1], lambda z: ('fills', r, e, z), c.but(later=None, refer=None if c.anchor else ('prior', e)))) if y[0] == 'only' else ('fills', r, e, y)
        def place(r, n):        # a thing in a role. Quantifiers keep the order of the sentence, outside the event
            if n == 'gap': conds.append(fill(r, gap))
            else: order.append((n, r))
        conds.append(fill(mine, x))
        if v[2] is not None: place('by' if passive else other, v[2])
        open_ = []; inner = list(c.front); outer = []; count = None; given = list(c.front); bound = {}
        def when(p):            # "during every maintenance" ranges outside the event, like any other 'every', in its own place in the sentence
            n, fill = hoist(p)
            if clause(p)[1] and p[0] == 'after' and n: open_.append(self.once(p))          # after the first time, or after each?
            if n: order.append((n, len(order))); return when(fill(('hole', len(order) - 1)))
            return p
        sizes = []; nth = None
        for it in items:
            t = it[0]
            if t == 'nth':
                if nth: raise Drop('it says twice which time')
                nth = it[1]; continue
            if t == 'size':         # "answered the request with a size of ...": the answer has it
                _, name, op, y = it[1]; sizes.append((op, name, y, len(order)))
                if y[0] != 'num': order.append((y, len(order)))
                continue
            if t == 'pp':
                r = it[1] if it[1] in verb.roles and it[1] not in ('by', 'of') else None
                if not r: raise Drop("the word list doesn't give '%s' a '%s ...'" % (verb.base, it[1]), True)
                place(r, it[2]); continue
            if t == 'adv': raise Drop("'%s' goes with something that lasts, not with '%s'" % (it[1], verb.base))
            if t in ('count', 'frame', 'total', 'period'):
                if count: raise Drop('there are two counts')
                if c.event: raise Unclear("a number here can mean the last of them, or each one. Say 'When' about one time, and count in the rule itself")
                count = it[1]
                if t == 'frame': inner.append(when(it[2]))
                if t == 'total':
                    if it[2] is not None and count[0] in ('>=', '>'): raise Drop('the same as counting inside the limit')
                    if it[2] is not None: outer.append(when(it[2]))
                if t == 'period' and not (inner and inner[-1][0] == 'window'): raise Drop("'in that period' needs a time limit just before it")
            if t == 'each' and it[1] != verb.noun: raise Drop("the action here is not called '%s'" % it[1])
            if t in ('tp', 'each'): (outer if count and count[0] not in ('>=', '>') else inner).append(when(it[-1]))
            if t in ('tp', 'each', 'frame', 'total') and it[-1] is not None: given.append(it[-1])
        need = 'when' if c.need and count and count[0] in ('<', '<=') else c.need; timed = c.whiles or in_time_for(need, given)      # 'at most twice' rules something out: no last moment
        def body():
            put = lambda p: self.time(plug(p, bound), e, c)
            ins = AND(*conds, *[('fills', r, e, y) for r, y in filled], *[('cmp', op, ('amount', a, e), y if y[0] == 'num' else at(bound[i], ('prior', e))) for op, a, y, i in sizes], *[put(p) for p in inner], *[w(e) for w in c.whiles])
            ins = AND(ins, *[('open', w) for w in open_])
            if nth and conds[0][0] == 'not': raise Unclear("'only' with 'for the first time' can mean that no one else may be the first, or that no one else may ever do it. Say 'No ... may ... for the first time' about the others")
            if nth: ins = AND(ins, self.nth(nth, e[1], ins), *[('open', "it isn't clear whether that is the first, second or last time ever, or only in that time. Say 'When ... for the ... time, ...', and put the time in the other half")] * bool(c.front or c.whiles or any(i[0] in ('tp', 'count', 'frame', 'total', 'period', 'each') for i in items)))
            if off: ins = AND(ins, NOT(self.condition(c, e)))
            if c.need and not timed: ins = AND(ins, ('open', "say %s to %s, for example 'within 10 s after ...'" % (need, verb.base)))
            for w in c.later or ():
                ins = AND(ins, w[0](('prior', e))); w[1] = w[1] is not False and not count
            if c.event: return AND(ins, *[put(p) for p in outer])
            out = AND(*[put(p) for p in outer]); one = lambda k, b: ('q', k, e[1], verb.kind, TRUE, b)
            if not count: return one('ex', AND(ins, out))
            f = one(count, ins)
            return f if out == TRUE else AND(f, NOT(self.fresh(one('ex', AND(ins, NOT(out))))))
        filled = []; off = False; free = -1
        if c.unless:
            off = c.unless[1] and any(not timed_or_fixed(self, x[2], x[1]) for x in conds_of(c.unless[0]))       # it can change, so it counts at each action
            if off and (count or any(n[0] == 'np' and isinstance(n[1], tuple) and n[1][0] != 'nth' for n, _ in order)): raise Unclear("it isn't clear whether what is done while that is so counts too. Use 'unless' without a number")
            free = len(order) if c.unless[1] else 1 + max([i for i, (n, r) in enumerate(order) if any(q in ('every', 'nth') for q, _ in in_thing(n)) or n[0] == 'clause'], default=-1)         # what is said there can refer to everything before it
        def quantify(i, on=False):
            if i == free and not on and not off: return self.lifted(lambda _: quantify(i, True), c)
            if i == len(order): return body()
            n, r = order[i]
            def k(y):
                if isinstance(r, str): filled.append((r, y))
                else: bound[r] = y
                f = quantify(i + 1)
                if isinstance(r, str): filled.pop()
                return f
            return self.thing(n, k, c)
        return quantify(0)
    def fresh(self, f, m=None):  # a second copy of a formula needs its own variables
        m = m or {}
        if f[0] == 'q':
            o = self.vars[f[2]]; v = self.var(o.noun, o.pos, o.label, o.hidden); m = {**m, f[2]: v}
            for vs in (self.each, self.known_each):
                if f[2] in vs: vs.add(v)
            if f[2] in self.firsts: self.firsts[v] = self.firsts[f[2]]
            return ('q', f[1], v, f[3], self.fresh(f[4], m), self.fresh(f[5], m))
        if f[0] == 'v': return ('v', m.get(f[1], f[1]))
        return tuple(self.fresh(c, m) if isinstance(c, tuple) and c and isinstance(c[0], str) else c for c in f)

    def state(self, v, x, c, gap, items):
        p = v[1]; passive = v[0] == 'statepsv'; obj = v[2]; fixed = self.is_fixed(p); name = p if isinstance(p, str) else 'being ' + an(p[1]) if p[1:] else 'who or what it is'
        if x[0] == 'only': raise Unclear("'only ... may' is for actions")
        if c.event: raise Unclear("a 'When' clause needs something that happens. Say 'While ...' for something that lasts%s" % (", or 'If ...' for what never changes" if fixed else ''))
        self.lasting_items(items, "'%s'" % name, obj)
        known = isinstance(obj, tuple) and obj[0] in ('knownwho', 'knownthat')
        co = c.but(ante=False, lift=None) if obj and obj[:2] == ('np', 'no') else c          # "if a request has no token"
        def said(m):
            def atom(y):
                a, b = (y, x) if passive else (x, y)
                if b and b[0] == 'v' and b[1] in self.each and b[1] not in self.firsts and p in (KNOWING | {k + ' of' for k in KNOWING}) and self.w.is_a(self.vars[b[1]].noun, 'event'): self.known_each.add(b[1])         # "knows every opening", but not "for every opening X, ... knows X"
                if isinstance(p, tuple): return ('isa', x, p[1]) if p[1:] else ('is', x, y)
                return ('fixed', p, a, b) if fixed else ('holds', p, a, b, m)
            if known: return self.known(obj, x, p, m)
            return atom(None) if obj is None else atom(gap) if obj == 'gap' else self.thing(obj, atom, co)
        if isinstance(obj, tuple) and obj[0] == 'that' and p in KNOWING and (k := next((k for d in told_of(obj) if d[0] == 'np' for q, k in in_thing(d) if q in ('a', 'any')), None)): raise Unclear("'%s that ... %s ...' can mean knowing which %s, or only that there is one. Give a name, or start with 'For every %s X, ...' or 'There must be %s X such that ...'" % (p, an(k), k, k, an(k)))
        if known and fixed: raise Drop("the word list says '%s' never changes, so it can't be about what happened" % name, True)
        if fixed:
            if items or c.front or c.whiles: raise Drop("the word list says '%s' never changes, so it takes no time" % name, True)
            return said(None)
        if obj is not None and obj != 'gap' and not known and only_timed(items):      # the object comes before the time, so it's wider
            return self.thing(obj, lambda y: self.state((v[0], p, 'gap'), x, c, y, items), co)
        return self.when(said, "'%s'" % p, c, items)
    def lasting_items(self, items, name, obj):       # what can stand around something that lasts
        if ('adv', 'always') in items and in_thing(obj) and any(q in ('count', 'both') for i in items if i[0] == 'tp' for q, n in in_time(i[1])): raise Unclear("it isn't clear what the number counts. Leave 'always' out")
        if ('adv', 'always') in items and in_thing(obj) and (n := next((n for i in items if i[0] == 'tp' for q, n in in_time(i[1]) if q == 'a'), None)): raise Unclear("it isn't clear whether that is one %s for all. Say 'There is %s X such that throughout X, ...'" % (n, an(n)))
        for it in items:
            if it[0] == 'pp': raise Drop("%s has no '%s ...'" % (name, it[1]), True)
            if it[0] == 'size': raise Drop("%s isn't something with a %s" % (name, it[1][1]), True)
            if it[0] == 'nth': raise Unclear("'for the ... time' goes with something that happens")
            if it[0] == 'tp' and (cl := clause(it[1])[0]): self.while_(cl, it[1])
            if it[0] not in ('tp', 'adv'): raise Drop("%s isn't something that can be counted in time" % name)
        if any(i[0] == 'tp' and i[1][0] == 'some' for i in items) and any(q == 'every' for q, _ in in_thing(obj)): raise Unclear("it isn't clear whether that is one moment for all of them. If so, put the time in front: 'At some moment during ..., ... every ...'. If not, start with 'For every ...'")
        if holding(obj, 'either') and only_timed(items) and any(i[0] == 'tp' and (i[1][0] == 'throughout' or any(q == 'every' for q, _ in in_time(i[1]))) for i in items): raise Unclear("with 'or', it isn't clear whether it has to be the same one all the time. If not, put the time in front: '%s ..., ... or ...'" % next({'throughout': 'Throughout', 'some': 'At some moment during'}.get(i[1][0], 'At the end of') for i in items if i[0] == 'tp'))
    def when(self, said, name, c, items):       # at which moments it is so. said: what is so at a moment
        advs = [i[1] for i in items if i[0] == 'adv']; ts = [i[1] for i in items if i[0] == 'tp'] + list(c.front)
        if advs == ['always'] and len(ts) == 1 and ts[0][0] in ('during', 'throughout', 'some') and not c.moment:       # "during every story night, every door must always be locked"
            if ts[0][0] == 'some': raise Unclear("say 'always' or 'at some moment', not both")
            advs = []; ts = [('throughout', ts[0][1])]
        if len(advs) + len(ts) + bool(c.moment) > 1: raise Drop('it says twice when this holds', vague=True)
        every = lambda per: (lambda m: self.q('all', m, per(m) if per else TRUE, said(('v', m))))(self.var('moment', hidden=True))
        if advs == ['always']: return every(None)
        if advs:
            if not c.anchor and c.refer and advs == ['already']: return said(c.refer)
            if not c.anchor: raise Unclear("'%s' needs a 'When ...' to say at which moment" % advs[0])
            return said(('prior' if advs[0] == 'already' else 'post', c.anchor))
        if c.moment: return said(c.moment)
        def one(m):         # and what waits for a moment
            for w in c.later or (): w[1] = w[1] is not False
            return AND(said(m), *[w[0](m) for w in c.later or ()])
        if not ts and c.never: m = self.var('moment', hidden=True); return self.q('ex', m, TRUE, one(('v', m)))
        if not ts:
            if c.implicit and c.anchor: return said(('prior', c.anchor))
            return AND(said(('open',)), ('open', "say when: %s'always', 'throughout ...' or 'at the end of ...'" % ("'already' (just before), 'then' (just after), " if c.anchor or not c.so else '')))
        tp = ts[0]; k = tp[0]
        if k == 'now': return one(('now',))
        if k == 'at': return self.thing(self.edge(tp[1]), lambda y: one(('at', ('edge', tp[1][1], y))), c)
        if k == 'throughout': return self.period(tp[1], lambda per: every(lambda m: ('inside', ('v', m), per)), c)
        if k == 'some': return self.period(tp[1], lambda per: (lambda m: self.q('ex', m, ('inside', ('v', m), per), one(('v', m))))(self.var('moment', hidden=True)), c)
        if k in ('during', 'after', 'before'): return AND(said(('open',)), ('open', "'%s' with %s can mean all the time or at some moment. Say 'throughout ...', 'from ... until ...' or 'at some moment during ...'" % (k, name)))
        raise Drop("%s lasts, so it can't happen at a time. Say 'throughout ...'" % name)

    def known(self, n, x, p, m):    # knowing what happened is knowing the event, with everything in it. 'who' is everyone who did it by then, and there has to be someone
        if p not in KNOWING: raise Unclear("'%s who ...' and '%s that ...' could be about the person or about what they did. Only 'know', 'remember' and 'recall' take them" % (p, p))
        v = n[-2 if n[0] == 'knownwho' else -1]; cores = self.cores(v); wrong = "what someone knows here is one thing that happened, such as 'who opened the door' or 'that Ana opened the door'"
        if n[0] == 'knownthat' and all(y[0] not in ('event', 'passive') for y in cores) and self.w.takes(self.w.states.get(p, ()), self.kinds(x), ('claim',), self.w.fits): raise Drop(wrong, vague=True)          # "knew that the baker was awake" is about what is so
        if len(cores) != 1 or cores[0][0] not in ('event', 'passive') or negated(v): raise Unclear(wrong)
        if any(i[0] not in ('tp', 'pp', 'size') for i in unwrap(v)[1]): raise Unclear(wrong + ". Leave out how often")
        verb = self.w.verbs[cores[0][1]]; about = quantifiers(v) + (in_thing(n[1]) if n[0] == 'knownthat' else [])
        takes = lambda p: any(b not in (None, 'claim') and self.w.fits((verb.kind,), b) for _, b in self.w.states.get(p, ())); of = p + ' of'; s = self.w.shape[p]['s'] if p in self.w.shape else self.w.shape[of]['s'][:-3]
        def unsaid(d): return d is None or d[:1] == ('np',) and d[1] in ('a', 'any') and d[2][2] == () and all(self.w.is_a(k, d[2][1]) for k in verb.roles[verb.subject])       # "that someone opened the door", "that the door was opened": without who did it
        doer = n[1] if cores[0][0] == 'event' else cores[0][2]; rest = quantifiers(v)
        for q in in_thing(doer) if cores[0][0] == 'passive' and doer else []: q in rest and rest.remove(q)
        only = n[0] == 'knownthat' and unsaid(doer) and not rest and (cores[0][0] == 'event' or not in_thing(n[1]))
        pred = of if only and takes(of) else p
        if not takes(pred): raise Drop("the word list doesn't say who can %s what happened. Add a line such as 'character %s %s' under STATES" % (p, s + ' of' * only, verb.noun or 'event'), True)
        def did(who, k): e = self.var(verb.kind, hidden=True); return self.q('ex', e, TRUE, AND(who(lambda y: self.vp(v, y, Ctx(event=('v', e), so=True))), k(('v', e))))
        over = lambda e: ('over', e, m); knows = lambda e: AND(over(e), ('holds', pred, x, e, m))         # an effect can say that someone knows every opening, and nobody knows one that is still to come
        does = verb.roles[verb.subject][0]; noun = verb.noun or ''; q, k = about[0] if about else (None, None); k = does if k == 'person' else k; why = None
        add = ". If it's enough to know that it happened, add 'character %s of %s' under STATES" % (s, noun or 'event') if only else ''
        if n[-1] == 'neg': raise Unclear("'not %s who ...' can mean none of them, or not all of them. For none of them, say 'For every %s X, ... never %s that X ...'%s" % (p, does, p, " or '... never %s any %s ...'" % (p, noun) if noun else ''))
        if holding(n, 'either'): why = "what someone knows is one thing that happened, without 'or': it could be knowing which of them, or only that it was one of them"
        elif any(q == 'nth' for q, _ in about): why = "'the first ...' and 'the last ...' can't be part of what someone knows. Say which one by name, or leave it out"
        elif n[0] == 'knownthat' and any(q not in ('a', 'any') for q, _ in about): why = "what someone knows takes names, without 'every' or a number. Write one sentence for each"
        elif any(not k for _, k in about): why = "'%s who ...' is about one thing that happened. Write one sentence for each" % p
        elif about and n[0] == 'knownwho': why = "'%s who ... %s' can be about one %s or about each. Give a name, or say 'For every %s X, ...'" % (p, an(k), k, k)
        elif pred == of: pass
        elif about:         # knowing that someone opened it needn't be knowing who, and knowing the opening is knowing who and what
            say = ["'... %s %s ...'" % (p, 'any ' + noun if q == 'any' else an(noun))] * bool(noun) + ["'For every %s X, ...'" % k if q == 'any' else 'give a name']
            why = "'%s that ... %s ...' can mean knowing which %s, or only that there was one. Say %s" % (p, 'any ' + k if q == 'any' else an(k), k, ' or '.join(say)) + add
        elif cores[0][0] == 'passive' and cores[0][2] is None: why = "that can mean knowing who did it, or only that it happened. Say 'by ...' with a name%s" % (", or '... %s %s ...', with 'any' after 'not' or 'never'" % (p, an(noun)) if noun else '') + add
        one, each = self.var('person', hidden=True), self.var('person', hidden=True)
        f = self.thing(n[1], lambda y: did(lambda k: k(y), knows), Ctx(so=True)) if n[0] == 'knownthat' else AND(self.q('ex', one, TRUE, did(lambda k: k(('v', one)), over)), self.q('all', each, did(lambda k: k(('v', each)), over), did(lambda k: k(('v', each)), knows)))
        return AND(f, ('open', why)) if why else f
    def while_(self, cl, p):        # "every door must be locked before the thief enters"
        raise Unclear("that can mean all the time, or only at that moment. Say 'When ..., ... must %s ...'" % ('already' if 'before' in p else 'then'))
    # ================= time
    def edge(self, p):
        if p[2] is None: raise Unclear("'at the %s' of what?" % p[1])
        return p[2]
    def period(self, p, k, c, again=False):
        if p[0] == 'from' and not again:              # "from the locking until the opening" also says that the opening comes later
            way = self.order(*p[1:])
            if way == 'after': raise Unclear('it ends before it starts')
            if not way: k0 = k; k = lambda per: AND(('window', per[2], per[1], 0, None, 'after'), k0(per))
        n, fill = hoist(p)
        if n: return self.thing(n, lambda y: self.period(fill(y), k, c, True), c)
        if p[0] == 'next': return self.point(p[2], lambda y: k(('next', p[1], y)), c)
        if p[0] == 'from': return self.point(p[1], lambda y: self.point(p[2], lambda z: k(('from', y, z)), c), c)
        if p[1][0] in CLOCKS:
            what = 'times of day' if p[1][0] == 'hours' else 'days of the week'
            if self.w.unit: raise Unclear("a story counts in %ss, so it has no %s" % (self.w.unit, what))
            if not self.w.zone: raise Unclear("%s depend on where the clocks are. Add a section ZONE to the word list, with a line such as Europe/Berlin or UTC" % what)
            if p[1][1] == p[1][2] and p[1][0] == 'hours': raise Unclear('it starts and ends at the same time of day')
        if p[1][0] in ('v', 'date', *CLOCKS): return k(('period', p[1]))
        return self.thing(p[1], lambda y: k(('period', y)), c)
    def order(self, a, b):      # which of two points comes first, where the words alone show it: 'before', 'after' or None
        def spot(t):            # (what it is a part of, first, last)
            n = t[1] if t[0] == 'pt' else t[2] if t[0] == 'edge' else None
            if t[0] == 'date': return {'a date'}, t[1], t[2]
            if n and n[0] == 'unit': return {'a scene'}, (n[1], t[0] == 'edge' and t[1] == 'end'), (n[1], t[0] != 'edge' or t[1] == 'end')
            if n and t[0] == 'edge': o = self.vars.get(n[1]) if n[0] == 'v' else None; return {o.noun, o.label} if o else {n[2][1], n[2][3]} if n[0] == 'np' else {n[1]}, t[1] == 'end', t[1] == 'end'
        x, y = spot(a), spot(b)
        if not x or not y or not (x[0] & y[0]) - {None} or b[0] == 'edge' and b[2][0] not in ('ref', 'lab', 'unit'): return None
        return 'before' if x[1:] <= y[1:] else 'after'
    def point(self, p, k, c, way='after', far=False):
        if p[0] == 'date': return k(p)
        if far and p[1][0] == 'clause': raise Unclear("'at least ... %s' can mean one of them is that far away, or all of them are" % way)
        n = p[1] if p[0] == 'pt' else self.edge(p); det = n[1] if n[0] == 'np' else None
        if far and det == 'a' and not c.ante: raise Unclear("'at least ... %s a ...' can mean one of them is that far away, or all of them are. Say 'No ... may ... within ... %s any ...', or 'after a ...'" % (way, way))
        if way == 'before' and det in ('a', 'every') and not c.ante: raise Unclear("'before %s ...' can mean before the first one or before some one. Turn it round: 'must come after ...'" % det)
        if det and det[0] == 'nth':
            if way == 'before' and det[3] == 'neg': self.until()
            det = None
        if det not in (None, 'a', 'any') and not (det == 'every' and way == 'after'): raise Unclear("count from one thing: 'after the ...' or 'after a ...'")
        if det == 'every': raise Unclear("'after every ...' can mean after each one or after the last one")
        if p[0] == 'edge': return self.thing(n, lambda y: k(('edge', p[1], y)), c)
        return self.thing(n, k, c)
    def until(self): raise Unclear("if that never happens, this can mean always or never. Turn it round: 'Before ..., ... must ...'")
    def once(self, p): return ("it can happen more than once, so '%s ...' can mean the first time or the last. Say '... for the first time'%s" % (p[0], '' if p[0] == 'before' else ", or give a limit: 'within 10 s after ...'"))
    def time(self, p, e, c, word=None):
        k = p[0]
        if clause(p)[0] and k == 'before': self.until()        # under 'not'
        if word in ('start', 'end'): e = ('edge', word, e)
        if k == 'during':
            if p[2] in ('in', 'on') and p[1][0] == 'period' and p[1][1][0] not in ('unit', 'date', 'name'): raise Drop("say 'during' for time")
            return self.period(p[1], lambda per: ('during', e, per[1]) if per[0] == 'period' else ('window', e, per[2], 0, per[1], 'after'), c)
        if k == 'outside':
            n = p[1]
            if n[0] == 'np' and n[1] not in ('every', 'any'): raise Unclear("say 'outside every ...'")
            if n[0] == 'np': return NOT(self.thing(('np', 'any', n[2]), lambda y: ('overlap', e, y), c.but(lift=None, ante=False)))
            return NOT(self.thing(n, lambda y: ('overlap', e, y), c))
        if k == 'window': return self.point(p[3], lambda y: ('window', e, y, p[1], p[2], p[4]), c, p[4], p[2] is None)
        if k in ('after', 'before'): return self.point(p[1], lambda y: (k, e, y), c, k)
        if k == 'between':          # whichever of the two comes first
            way = self.order(*p[1:]); one = lambda y, z: AND(('window', e, y, 0, None, 'after'), ('window', e, z, 0, None, 'before'))
            return self.point(p[1], lambda y: self.point(p[2], lambda z: one(y, z) if way == 'before' else one(z, y) if way == 'after' else ('or', one(y, z), one(z, y)), c), c)
        raise Drop("'%s' goes with something that lasts" % {'at': 'at the ...', 'some': 'at some moment', 'now': 'now'}.get(k, 'throughout'))

    # ================= whole sentences
    def sentence(self, s, c=TOP):
        t = s[0]
        if c.need and t in ('must', 'there') and must_be_done(s[1]): c = c.but(need='by when')
        if c.present and t not in ('did', 'didnot', 'there', 'all', 'one', 'front'): c = c.but(present=False)
        if t in ('must', 'mustnot', 'did', 'didnot', 'musts'): c = c.but(later=[])
        if t == 'present':      # "the server answers every request": a habit, a rule or a report?
            for m in self.main(s[1]):
                if m[0] in ('did', 'didnot') and any(x[0] in ('event', 'passive', 'occurs') for x in self.cores(m[2])): raise Unclear("the plain present can be a habit, a rule or a report. Say 'must ...' for a rule, or use the past for what happened")
            return self.sentence(s[1], c.but(present=True))
        if t == 'all': return AND(*[self.part(lambda: self.sentence(x, c)) for x in s[1:3]])
        if t == 'one' and not (c.unless and c.unless[1] is None): return ('or', *[self.part(lambda: self.sentence(x, c)) for x in s[1:3]])
        if t == 'unless':
            if c.unless: raise Unclear("one 'unless' is enough: join them with 'or'")
            if s[1][0] == 'all': return AND(*[self.sentence(('unless', x, *s[2:]), c) for x in s[1][1:]])
            if s[1][0] == 'musts' and len(s) < 4: raise Unclear("it isn't clear whether 'unless' goes with both. Put 'Unless ..., ' in front, or write one sentence for each")
            used = self.lifts; f = self.sentence(s[1], c.but(unless=(s[2], None)))
            if self.lifts == used: raise Unclear("'unless' doesn't go with that. Start with 'While ...', or say how it should be when that is so in a sentence of its own")
            return f
        if c.unless and c.unless[1] is None:
            if t in ('there', 'not', 'apart', 'one') or t == 'must' and any(q not in ('every', 'no', 'both') for q, _ in in_thing(s[1])): c = c.but(unless=(c.unless[0], False)); return self.lifted(lambda c: self.sentence(s, c), c)
            if t in ('must', 'mustnot', 'only'): c = c.but(unless=(c.unless[0], forbids(s)))
        if t == 'musts':
            if s[1][:2] == ('np', 'no'): raise Unclear("'no ... must ... and must ...' can mean neither, or not both. Write one sentence for each, with 'may'")
            f = self.thing(s[1], lambda x: AND(*[self.sentence((p[0], x, p[1], *(p[2:] if p[0] == 'mustnot' else (False,))), c) for p in s[2]]), c)
            return f if len(s) < 4 or not any(q in ('a', 'every') for q, _ in in_time(s[3])) else AND(f, ('open', "it isn't clear whether that time is the same for both. Write one sentence for each"))
        if t == 'not': return NOT(self.sentence(s[1], c))
        if t == 'must' and c.need == 'by when' and s[1][0] == 'np' and isinstance(s[1][1], tuple) and unwrap(s[2])[0][0] == 'occurs' and not in_time_for(c.need, [*c.front, *described([('rel', s[2])])]): raise Unclear("say by when, for example 'within 10 s after ...'")
        if t in ('did', 'didnot') or t == 'there' and len(s) > 2: c = c.but(so=True)
        about = c if c.moment or c.anchor or t not in ('must', 'mustnot', 'did', 'didnot') else c.but(refer=self.its_time([s]))         # "every door that Ana has opened must be locked now"
        if t in ('must', 'did'): return self.thing(s[1], lambda x: self.vp(s[2], x, c), about)
        if t == 'mustnot' and len(s) > 3: c = c.but(never=True)
        if t == 'mustnot': return self.thing(s[1], lambda x: NOT(self.vp(s[2], x, c)), about)
        if t == 'didnot': return self.thing(s[1], lambda x: self.vp(('not', s[2]), x, c), about)
        if t == 'only':
            if s[2][0] in ('and', 'or'): raise Unclear("'only' with two actions: write one sentence for each")
            return NOT(self.vp(s[2], ('only', s[1]), c))
        if t == 'there':
            n = s[1]
            if n[0] == 'np' and n[1][0] in ('nth', 'share'): raise Drop("'there must be' goes with 'a ...' or a number")
            if any(x[0] == 'name' for x in parts(n)): raise Drop("'there must be' goes with 'a ...' or a number, not with a name")
            if any(x[0] == 'np' and x[1] == 'every' for x in parts(n)): raise Unclear("'there must be every ...' doesn't say what about them. Say what every one must do or be, or how many there must be")
            event = n[0] == 'np' and self.w.is_a(n[2][1], 'event')
            if c.need and event and not in_time_for(c.need, [*c.front, *described(n[2][2])]): raise Unclear("say %s, for example '%s within 10 s after ...'" % (c.need, an(n[2][1])))
            return self.thing(s[1], lambda x: AND(*[self.time(p, x, c) for p in c.front], *[w(x) for w in c.whiles]), c.but(deep=not event))
        if t == 'therewhen':    # "there must be a guard in the vault at the end of scene 3"
            p, n = s[1], s[2][-1][1] if s[2][0] == 'not' else s[2][1]
            if any(x[0] == 'np' and self.w.is_a(x[2][1], 'event') for x in parts(n)) or p[0] not in ('now', 'at', 'throughout', 'some'): raise Drop("a time goes with something that happens, or with 'now' and 'at the end of ...'", vague=True)
            if p[0] == 'throughout' or any(q != 'nth' for q, _ in in_time(p)): raise Unclear("it isn't clear whether that is the same one each time. If not, put the time in front: '%s ..., there must ...'. If it is, say 'For every ... X, there must be ... that ... X'" % {'throughout': 'Throughout', 'some': 'At some moment during'}.get(p[0], 'At the end of'))
            return self.used(p, lambda c: self.sentence(s[2], c), c) if p == ('now',) else self.front(('tp', p), s[2], c)
        if t == 'therewhich': return self.thing(('np', 'a', s[1]), lambda x: self.sentence(s[2], self.fronted(c, ('during', ('period', x), 'during'))), c)
        if t == 'theresuch': return self.thing(('np', 'a', s[1]), lambda x: self.sentence(s[2], c), c)
        if t == 'apart':
            _, noun, prep, same, d = s; r = self.role(noun, prep)
            if not r: raise Drop("the word list doesn't give %s a '%s ...'" % (an(noun), prep), True)
            if not self.w.might((same,), self.w.event_roles[noun][r]): raise Drop('%s is not %s %s' % (an(noun), prep, an(same)), True)
            a, b = self.var(noun, hidden=True), self.var(noun, hidden=True); x, y = ('v', a), ('v', b)
            return self.q('all', a, TRUE, self.q('all', b, AND(NOT(('is', x, y)), ('fills', r, x, ('role', r, y)), TRUE if self.w.always(noun, r, same) else ('isa', ('role', r, x), same)), ('apart', x, y, d)))         # "of the same guard": someone else can be there too
        if t == 'front': return self.front(s[1], s[2], c)
        raise ValueError(s)
    def used(self, m, rest, c):
        f = rest(c.but(moment=m))
        if not contains(f, m): raise Drop('nothing in this sentence can change from one moment to the next, so leave the time out')
        return f
    def fronted(self, c, p): return c.but(front=c.front + (p,))
    def main(self, s):          # the claims under the fronted phrases
        if s[0] == 'unless': return self.main(s[1])
        if s[0] == 'musts': return [('must', s[1], v, False) if m == 'must' else ('mustnot', s[1], v, *never) for m, v, *never in s[2]]
        return self.main(s[2]) if s[0] in ('front', 'therewhich', 'theresuch', 'therewhen') else self.main(s[1]) + self.main(s[2]) if s[0] in ('all', 'one') else [s]
    def front(self, f, s, c):
        t = f[0]; rest = lambda c: self.sentence(s, c)
        if t == 'tp':
            p = f[1]
            if s[0] == 'front' and s[1][0] in ('when', 'edge'): raise Unclear("it isn't clear whether the time is about the 'When' or about the rule. Put it in the clause it belongs to: 'When ... during ..., ...', or '..., ... must ... during ...'")
            if p[0] == 'window' and p[1] == 0 and any(m[0] == 'didnot' or forbids(m) for m in self.main(s)):
                raise Unclear("'within ...' in front of 'must not' can sound like a deadline for stopping. Say 'during the ... after ...'")
            if not (p[0] == 'during' and p[1][0] == 'period') and any(q == 'any' for q, _ in in_time(p)): raise Unclear("a time phrase with 'any ...' in front can mean one of them or every one. Say 'For every ..., ...'")
            n, fill = hoist(p, True)
            if n and n[0] == 'np' and n[1][0] == 'nth' and p[0] == 'before' and any(map(forbids, self.main(s))): self.until()
            if n and n[0] == 'clause':
                mains = self.main(s); no = [*map(forbids, mains)]; states = [x for m in mains if m[0] in ('must', 'mustnot') for x in self.cores(m[2]) if self.lasts(x, m[1])]
                if states: self.while_(n, p)
                if p[0] == 'before' and any(no): self.until()
                if clause(p)[1] and p[0] == 'after' and not all(no): raise Unclear(self.once(p))
            if n and n[0] == 'np' and n[1][0] == 'nth': return self.thing(n, lambda x: self.front(('tp', fill(x)), s, c), c)
            if n: return self.thing(n, lambda x: rest(self.fronted(c, fill(x))), c)
            if p[0] == 'during' and p[1][0] == 'period' and p[1][1][0] == 'np':
                n = p[1][1]
                raise Unclear("'During %s ...' in front can mean one or any. Say 'During every ...' or 'There is a ... during which ...'" % (n[1] if isinstance(n[1], str) else 'exactly 1' if n[1] == ('=', 1) else '(a number of)'))
            if p[0] == 'some' and p[2] == 'any': raise Unclear("in front, 'at any moment during ...' can mean all the time or at some moment. Say 'Throughout ...' or 'At some moment during ...'")
            if p[0] in ('throughout', 'some'):      # it comes first, so "at least 1 guard" is chosen anew at every moment
                v = self.var('moment', hidden=True); return self.period(p[1], lambda per: self.q('all' if p[0] == 'throughout' else 'ex', v, ('inside', ('v', v), per), self.used(('v', v), rest, c)), c)
            if any(q == 'a' for q, _ in in_time(p)): raise Unclear("a time phrase with 'a ...' in front can mean one of them or every one. Say 'When ..., ...' or 'For every ..., ...', or put it last")
            if p[0] == 'at' and p[1][2]: return self.thing(p[1][2], lambda x: self.used(('at', ('edge', p[1][1], x)), rest, c), c)
            return rest(self.fronted(c, p))
        if t == 'moment': v = self.var('moment', hidden=True); return self.q('all', v, TRUE, self.used(('v', v), rest, c))
        if t == 'for': return self.thing(('np', 'every', f[1]), lambda x: rest(c), c)
        if t == 'edge':         # "when a siren call starts": measured from that moment
            if f[2][0] not in ('np', 'ref', 'lab'): raise Drop('say which one')
            kind = f[2][2][1] if f[2][0] == 'np' else f[2][1]
            if f[2][0] != 'lab' and not self.w.is_a(kind, 'lasting event'): raise Drop('%s has no start and end' % an(kind), True)
            lift = []; box = []
            def said(x): box.append(x); return TRUE
            conds = self.thing(f[2], said, Ctx(lift=lift, ante=True))
            body = rest(c.but(anchor=('edge', f[1], box[0]), need='when')); f = body if conds == TRUE else ('or', NOT(conds), body)
            for x in reversed(lift): f = self.q('all', x, TRUE, f)
            return f
        n, v = f[1:]; lift = []
        if t == 'when':
            cores = self.cores(v)
            if len(cores) != 1 or cores[0][0] not in ('event', 'passive'): raise Unclear("a 'When' clause needs one thing that happens. Say 'While ...' for something that lasts, or 'If ...' for what never changes")
            return self.occasion(n, v, lambda ev: rest(c.but(anchor=ev, need='when')))
        been = t == 'if' and any(x[0] == 'perf' for x in self.cores(v)); mains = self.main(s)
        if been and not all(x[0] == 'perf' or self.constant(x, n) for x in self.cores(v)): raise Unclear("say 'While ...' for something that can change, and write a rule of its own for what has happened")
        if been and (m := c.moment or c.anchor and ('prior', c.anchor) or self.its_time(mains)): conds = self.thing(n, lambda x: self.vp(v, x, Ctx(lift=lift, ante=True, moment=m)), Ctx(lift=lift, ante=True)); f = ('or', NOT(conds), rest(c))
        elif t == 'if' and not been:
            if any(x[0] in ('event', 'passive') for x in self.cores(v)): raise Unclear("say 'When ...' for something that happens, or 'If ... has ...' for what has happened by then")
            if not all(self.constant(x, n) for x in self.cores(v)): raise Unclear("say 'While ...' for something that can change")
            conds = self.thing(n, lambda x: self.vp(v, x, Ctx(lift=lift, ante=True)), Ctx(lift=lift, ante=True))
            f = ('or', NOT(conds), rest(c))
        else:
            if been and any(unwrap(m[2])[1] and self.lasts(x, m[1]) for m in mains if m[0] in ('must', 'mustnot') for x in self.cores(m[2])): raise Unclear("it isn't clear whether 'has' counts up to that time. Put the time in front: 'At the end of ..., if ... has ..., ...'")
            if t == 'while' and all(x[0] == 'perf' for x in self.cores(v)): raise Unclear("say 'If ... has ...' for what has happened by then")
            if any(x[0] == 'occurs' for y in [v, *[m[2] for m in self.main(s) if len(m) > 2 and isinstance(m[2], tuple)]] for x in self.cores(y)): raise Drop("'While ...' takes no other time phrase")
            if not been and (any(x[0] in ('event', 'passive') or self.constant(x, n) for x in self.cores(v))): raise Unclear("'While' needs something that can change. Say 'If ...' for what never changes, or 'When ...' for something that happens")
            holds = lambda m: self.thing(n, lambda x: self.vp(v, x, Ctx(lift=lift, ante=True, moment=m)), Ctx(lift=lift, ante=True))
            states = [all(self.lasts(x, m[1]) for x in self.cores(m[2])) if m[0] in ('must', 'mustnot') else m[0] == 'there' and None for m in mains]
            if all(states):
                m = self.var('moment', hidden=True); h = holds(('v', m)); f = self.q('all', m, h, rest(c.but(moment=('v', m))))
            elif any(states) or any(not (m[0] in ('mustnot', 'only') or m[0] == 'must' and m[1][:2] == ('np', 'no')) for m in mains):
                raise Unclear("'%s ...' goes with 'must not' or with something that lasts. For something to be done, say 'When ...' and by when" % ('If ... has' if been else 'While'))
            else:
                first = []           # the clause is built once per action, at the moment just before it, always about the same things
                def at(e):
                    h = holds(('prior', e)); new = list(lift); del lift[:]
                    if not first: first.extend(new); return h
                    return self.fresh(h, dict(zip(new, first)))
                f = rest(c.but(whiles=c.whiles + (at,))); lift = first
        for x in reversed(lift): f = self.q('all', x, TRUE, f)
        return f
    def its_time(self, mains):  # the moment that all of a rule is about, if it names one outright
        def one(m):
            if m[0] not in ('must', 'mustnot', 'did', 'didnot'): return None
            core, items = unwrap(m[2]); p = items[0][1] if len(items) == 1 and items[0][0] == 'tp' and self.lasts(core, m[1]) else None
            return p if p == ('now',) else ('at', ('edge', p[1][1], self.term(p[1][2]))) if p and p[0] == 'at' and p[1][2] and p[1][2][0] not in ('np', 'both', 'either') else None
        ms = {one(m) for m in mains}; return ms.pop() if len(ms) == 1 else None
    def constant(self, v, n): return self.constant(v[1], n) and not self.moving(v[3 if v[0] == 'compared' else 2]) if v[0] in ('compared', 'mostof') else not (self.w.amounts[v[1][0]].changes or self.moving(v[2])) if v[0] == 'best' else not (self.changing(('amt', v[1], n) if v[1] else n) or self.changing(v[3])) if v[0] == 'measure' else v[0] in ('state', 'statepsv') and self.is_fixed(v[1])         # n: what it is said of
    def lasts(self, v, n): return v[0] in ('state', 'statepsv', 'perf') or v[0] in ('measure', 'best') and not self.constant(v, n) or v[0] in ('compared', 'mostof') and self.lasts(v[1], n)
    def changing(self, t):      # is there an amount in it that events change?
        if not isinstance(t, tuple) or not t: return False
        if t[0] == 'howmany': return self.moving(t[1])
        if t[0] == 'amt' or t[0] == 'agg' and len(t) == 5: return bool(self.pending(t[1 if t[0] == 'amt' else 2]))
        return contains(t, PENDING) or t[0] in ('times', 'sum', 'plus', 'both', 'either') and any(map(self.changing, t[1:]))
    def cores(self, v):
        v = unwrap(v)[0]
        if v[0] == 'shared': return list(v[2:4])
        if v[0] in ('and', 'or'): return self.cores(v[1]) + self.cores(v[2])
        if v[0] == 'not': return self.cores(v[1])
        return [v]

    # ================= questions: (what is asked, formula with one open variable)
    def question(self, s):
        t = s[0]
        if t == 'askamount':
            if s[1][:2] == ('amt', 'lasts') and s[1][2][0] == 'np' and not self.w.is_a(s[1][2][2][1], 'lasting event'): raise Drop("%s doesn't last. In the word list, 'lasting event' does" % an(s[1][2][2][1]))
            if s[1][0] != 'agg' and (holding(s[1], 'either') or any(q != 'nth' for q, _ in in_thing(s[1]))): raise Unclear("ask about one thing at a time: give a name, or say 'the first ...' or 'the last ...'")
            if s[1][:2] == ('amt', 'lasts') and self.w.unit: raise Unclear("a story counts in %ss, so nothing in it lasts for a time" % self.w.unit)
            if not self.changing(s[1]):
                if s[2:]: raise Drop('%s never changes, so it takes no time' % ("how long something lasts" if s[1][1] == 'lasts' else "'%s'" % s[1][1 + (s[1][0] == 'agg')] if s[1][0] in ('amt', 'agg') else 'this'), True)
                return ('amount', None, self.thing(s[1], lambda x: ('value', x), ASK))
            if not s[2:] and holding(s[1], 'amtat'): raise Drop('the other amount needs a time too', vague=True)
            if not s[2:]: self.thing(s[1], lambda x: TRUE, ASK)          # "the accounts now" is no reading at all
            if not s[2:] or s[2][0] not in ('now', 'at'): return ('amount', None, ('open', "say at which moment: 'now' or 'at the end of ...'"))
            def asked(c): return self.when(lambda m: self.thing(s[1], lambda x: ('value', at(x, m)), c(m)), '', ASK, (('tp', s[2]),))
            try: f = asked(lambda m: ASK.but(moment=m))         # "all guards in the vault" are those who are there then
            except Unclear:
                if s[2][0] != 'now': raise          # "all guards that opened a door": by then, or ever? For 'now' that's the same
                f = asked(lambda m: ASK)
            if f[0] == 'q' and not values(f): raise Unclear('ask about one thing at a time, and use a name for the other')
            return ('amount', None, f)
        if t == 'askeach':      # "how many doors did each guard open?": for everyone, also those with none
            noun, each, way, v = s[1:]; x = self.var(each[1], each[4], each[3]); y = ('v', x); who = self.which(each, y, ASK)
            if any(q != 'nth' for q, _ in quantifiers(v)): raise Unclear("ask 'how many' about one thing at a time")
            if any(i[0] == 'nth' for i in unwrap(v)[1]): raise Unclear("that can count the times for each one, or for all of them together. Leave out 'for the ... time'")
            return ('each', None, self.q('all', x, who, ('value', self.number(noun, ASK, lambda z: self.vp(v, *((y, ASK, z) if way == 'whom' else (z, ASK, y)))))))
        if t == 'askmore':      # "how much taller is Ana than the thief?"
            (name, op), x, y, *tp = s[1:]
            for n in (x, y):
                if n[0] in ('both', 'either') or any(q != 'nth' for q, _ in in_thing(n)): raise Unclear("ask about one thing at a time: give a name, or say 'the first ...' or 'the last ...'")
            amt = lambda n: n if n[0] in ('amt', 'amtat', 'agg', 'times', 'sum') else ('amt', name, n) if name else None
            if not amt(x) or not amt(y): raise Drop("say what of it: 'the ... of ...'", vague=True)
            if name and x[0] in ('amt', 'agg', 'times', 'sum'): raise Drop("say 'how much larger' or 'how much smaller' of an amount", vague=True)
            return ('more', None, self.question(('askamount', ('sum', *((amt(x), amt(y)) if op == '>' else (amt(y), amt(x))), -1), *tp))[2])
        if t == 'ask': return ('yes', None, self.thing(s[1], lambda x: self.vp(s[2], x, ASK), ASK))
        if t == 'asklong':
            if in_thing(s[1]): raise Unclear("ask 'how long' about one thing at a time, by name")
            if any(x[0] == 'occurs' for x in self.cores(s[2])): raise Drop("'how long' asks about something that can change, such as being in a place", vague=True)
            if any(not self.lasts(x, s[1]) or self.constant(x, s[1]) for x in self.cores(s[2])): raise Unclear("'how long' asks about something that can change, such as being in a place. For what happens, ask 'when'")
            v, items = unwrap(s[2])
            if len(items) == 1 and items[0][0] == 'tp' and items[0][1][0] == 'during' and not self.w.unit:          # "how long was Ana awake during the last story night?": in total
                if any(q != 'nth' for q, _ in quantifiers(s[2])): raise Unclear("ask 'how long' about one thing and one time")
                return ('amount', None, self.period(items[0][1][1], lambda per: self.thing(s[1], lambda x: ('value', self.spell(v, x, 'total', per, ASK)), ASK), ASK))
            if timed(s[2]): raise Unclear("'how long' asks about the whole time, so leave the other time out")
            m = self.var('moment', hidden=True); return ('long', m, self.thing(s[1], lambda x: self.vp(s[2], x, ASK.but(moment=('v', m))), ASK))
        if t == 'askwhen':
            core = self.cores(s[2])
            if len(core) != 1 or core[0][0] not in ('event', 'passive'): raise Unclear("'when' asks about something that happens. For something that lasts, ask 'Was ... at the end of ...?'")
            if s[1][0] in ('np', 'both', 'either') or any(q not in ('a', 'any', 'nth') for q, _ in quantifiers(s[2])): raise Unclear("ask 'when' about one thing at a time, by name, and without a number")
            if negated(s[2]): raise Unclear("something that didn't happen has no time")
            e = self.var(self.w.verbs[core[0][1]].kind, hidden=True)
            return ('when', e, self.thing(s[1], lambda x: self.vp(s[2], x, Ctx(event=('v', e), so=True)), ASK))
        if t == 'askwho' and any(v[:2] == ('state', ('same',)) for v in self.cores(s[2])) and not negated(s[2]): raise Unclear('a name already says who or what it is. Ask about something else')
        core, items = unwrap(s[-1])         # "which order failed for the second time?" can only count for each order
        if t in ('askwho', 'askwhom') and any(i[0] == 'nth' and (i[1] in (1, -1) or t == 'askwhom' or core[2:] and core[2] is not None) for i in items): raise Unclear("that can count the times for each one, or for all of them together. Leave out 'for the ... time', or ask about one by name")
        if t == 'askwho' and s[1][1][1] in ('person', 'thing', 'place'):       # "who is taller than Ana?" asks about those that have a height
            ks = {k for v in self.cores(s[2]) for ks in [[v[2][1]] if v[0] == 'best' else self.w.amounts[v[1][0] if v[0] == 'bestof' else v[1]].kinds if v[0] == 'bestof' or v[0] == 'measure' and v[1] in self.w.amounts else ()] if unwrap(s[2])[0][0] != 'or' for k in ks if self.w.is_a(k, s[1][1][1])}
            if len(ks) == 1: s = (t, (s[1][0], ('n', *ks, *s[1][1][2:])), *s[2:])
            elif any(v[0] == 'bestof' for v in self.cores(s[2])): raise Unclear("ask of whom: 'Which guard is the ...?'")
        if t == 'askwho': s = (t, s[1], given(s[2], s[1][1]))
        w = s[1]; noun = w[1]; x = self.var(noun[1], noun[4], noun[3]); who = self.which(noun, ('v', x), ASK)
        if t == 'askwho': f = self.vp(s[2], ('v', x), ASK)
        else:
            if s[2][0] == 'np' and s[2][1] != 'a': raise Unclear("'which ... did every ...' can ask for one answer or one for each. Ask about one thing, or turn it round")
            v = s[3]; f = self.thing(s[2], lambda y: self.vp(v, y, ASK, ('v', x)), ASK)
        if w[0] == 'share' and (r := pooled(w[1])): raise Unclear(r)
        if w[0] == 'share': return ('share', None, self.q(('share', '=', None), x, who, f))
        return ({'which': 'list', 'howmany': 'number'}[w[0]], x, AND(who, f))

# ================= wordings that brackets can't settle: which quantifier is wider, one or several, together or each
def parts(n): return [y for x in n[1:3] for y in parts(x)] if n[0] in ('both', 'either') else [n]         # "a dog, a guard and Ana"
def in_thing(n):
    """The quantifiers of a noun phrase, a time phrase or a verb phrase, in the order of the sentence: (class, how it reads)"""
    if not isinstance(n, tuple) or n[0] == 'np' and len(n) > 3: return []
    if n[0] == 'np': return [(n[1] if n[1] in ('every', 'a', 'any', 'no') else 'nth' if n[1][0] == 'nth' else 'count', n[2][1])]
    if n[0] == 'that': return in_thing(n[1]) + in_thing(n[3])
    if n[0] == 'knownthat': return in_thing(n[1]) + quantifiers(n[2])
    return [('both', '')] if n[0] == 'both' else in_thing(n[2]) if n[0] in ('of', 'amt') else in_thing(n[1]) if n[0] in ('plus', 'times') else in_thing(n[1]) + in_thing(n[2]) if n[0] == 'sum' else at_own_time(n) + in_thing(n[1]) if n[0] == 'amtat' else at_own_time(n) if n[0] == 'then' else []
def at_own_time(n):             # "than it was just before the payment"
    if not isinstance(n, tuple): return []
    if n[:1] in (('amtat',), ('then',)): way, p = n[2 if n[0] == 'amtat' else 1]; return in_thing(p[2] if way == 'at' and p[2] else p) + at_own_time(n[1])
    return [x for y in n for x in at_own_time(y)] if n[:1] in (('plus',), ('times',), ('sum',), ('measure',)) else []
def in_time(p):
    if p[0] == 'outside': return []
    if clause(p)[0]: return [('every', 'clause')] if clause(p)[0][1] == 'every' else []
    out = [('every', 'moment')] if p[0] == 'throughout' else []
    for x in p[1:]:
        if isinstance(x, tuple) and x: out += in_thing(x) if x[0] == 'np' else in_time(x) if x[0] in ('pt', 'edge', 'period', 'next', 'from') else []
    return out
def quantifiers(v):
    v, items = unwrap(v); t = v[0]; first = []; out = in_thing(v[4]) if t == 'compared' else in_thing(v[2]) if t in ('event', 'passive', 'state', 'statepsv') else in_time(v[1]) if t == 'occurs' else in_thing(v[3]) if t == 'measure' else in_thing(v[4]) if t == 'shared' else quantifiers(v[1]) + quantifiers(v[2]) if t in ('and', 'or') else quantifiers(v[1]) if t in ('not', 'perf') else []
    for it in items:
        k = it[0]
        if k == 'adv' and it[1] == 'always': first = [('every', 'moment')]
        if k == 'nth': continue
        if k in ('count', 'period', 'frame', 'total'): out = out + [('count', 'time')]
        if k in ('tp', 'frame', 'total') and it[-1]: out = out + in_time(it[-1])
        if k == 'pp': out = out + in_thing(it[2])
        if k == 'size': out = out + in_thing(it[1][3])
    return first + out
def only_timed(items): ks = {i[0] for i in items}; return 'tp' in ks and 'adv' not in ks         # a time after it, and no 'always' or 'already' before it
def timed(v):                   # does it say when it is so?
    v, items = unwrap(v); return any(i[0] in ('tp', 'adv') for i in items) or v[0] in ('not', 'and', 'or') and any(map(timed, v[1:]))
def told_of(x): return [d for y in (x[1], x[3]) if y for d in (told_of(y) if y[0] == 'that' else [y])]        # the things in 'that the thief knows that the door is locked'
def given(v, noun):             # "which guard is the tallest?": the tallest guard
    return v if not isinstance(v, tuple) else ('best', v[1], (*noun[:3], None, noun[4])) if v[:1] == ('bestof',) else (*v[:3], (*noun[:3], None, noun[4])) if v[:1] == ('mostof',) and not v[3] else tuple(given(x, noun) for x in v)
def waits(x): return holding(x, 'perf') or isinstance(x, tuple) and (x[:1] == ('adv',) and x[2] == 'already' or any(map(waits, x)))        # "that has opened a door": by then, so it needs a moment
WHEN = "it isn't clear by when that has happened. Start with 'At the end of ..., ...' or 'When ..., ...', and with 'When' say 'has already ...'. For at any time, leave out 'has': '... that Ana opened'"
def conds_of(x): return [x] if x[0] == 'cond' else conds_of(x[1]) + conds_of(x[2])
def timed_or_fixed(m, v, n): return timed(v) or all(m.constant(x, n) for x in m.cores(v))
def negated(v):
    v = unwrap(v)[0]; return v[0] == 'not' or v[0] in ('and', 'or') and any(map(negated, v[1:]))
def both_actions(v):         # 'and' between actions
    v = unwrap(v)[0]; return v[0] == 'perf' and both_actions(v[1]) or v[0] == 'and' or v[0] == 'shared' and v[1] == 'and' or v[0] == 'or' and any(map(both_actions, v[1:]))
def alternatives(v):            # "open or lock", "the vault or the kitchen"
    v, items = unwrap(v); return v[0] == 'perf' and alternatives(v[1]) or v[0] == 'or' or v[0] == 'shared' and v[1] == 'or' or any(isinstance(x, tuple) and x[:1] == ('either',) for x in [*v[1:], *[i[2] for i in items if i[0] == 'pp']])
def must_be_done(n):            # does 'n must ...' ask for something to happen, or only rule something out?
    return n[0] != 'np' or n[1] not in ('no', 'any') and n[1][n[1][0] == 'share'] not in ('<', '<=') and len(n) == 3
def forbids(m): return m[0] in ('mustnot', 'only', 'not') or m[0] in ('must', 'there') and not must_be_done(m[1])
def in_time_for(need, ps): return any(need != 'by when' or limits(p) for p in ps)
def described(mods):            # the time phrases that say when an event is: "a retry within ...", "a retry that happens within ..."
    out = []
    for m in mods:
        if m[0] == 'tp': out.append(m[1])
        if m[0] == 'rel': v, items = unwrap(m[1]); out += [v[1]] * (v[0] == 'occurs') + [i[1] for i in items if i[0] == 'tp']
    return out
def limits(p):                  # does this time phrase say by when?
    return not (clause(p)[0] or p[0] in ('after', 'outside') or by_clock(p) or p[0] == 'window' and p[2] is None and p[4] == 'after')
def both_times(v):              # "answer X and log Y during a maintenance": the same one, or one each?
    core = v[1]
    while core[0] == 'tp': core = core[1]
    return core[0] in ('and', 'or', 'shared') and any(q == 'a' for q, _ in in_time(v[2]))
def during(m):                  # the quantifiers of the time phrases in a description
    if m[0] == 'tp': return in_time(m[1])
    v = m[1] if m[0] == 'rel' else m[2] if m[0] in ('relobj', 'suchthat') else None; out = []
    while isinstance(v, tuple) and v and v[0] in ('tp', 'occurs', 'pp', 'count'):
        out += in_time(v[1]) if v[0] == 'occurs' else in_time(v[2]) if v[0] == 'tp' else []; v = v[1] if v[0] != 'occurs' else None
    return out
def times(v):                   # the nouns of its time phrases
    if not isinstance(v, tuple) or not v: return []
    return ([n for _, n in in_time(v[-1])] if v[0] in ('tp', 'frame', 'total') and isinstance(v[-1], tuple) else []) + (times(v[1]) if v[0] in ('tp', 'count', 'frame', 'total', 'pp', 'and', 'or') else [])
def pooled(n):                  # "the total size of all answers by a server": of all servers together, or for each?
    for m in n[2]:
        for q, k in in_thing(m[2]) if m[0] == 'pp' and m[1] != 'with' else in_thing(m[1]) if m[0] == 'relobj' else in_time(m[1]) if m[0] == 'tp' else ():
            if q in ('a', 'every', 'count', 'both'): return "it isn't clear whether that is for each %s, or for all together. Say 'For every %s X, ...', or 'any %s' for all together" % (k, k, k)
def values(f): return f[0] == 'value' or f[0] == 'q' and values(f[5])          # the amount of something, or of each of some things
def holding(x, *ts): return isinstance(x, tuple) and (x[:1] and x[0] in ts or any(holding(y, *ts) for y in x))        # is there such a part anywhere in the tree?
def by_clock(x): return holding(x, *CLOCKS)
def daily(f, m, rule):           # "at most 3 deploys between 9:00 and 17:00": each day, or ever? rule: does the sentence say what must be so?
    each = "it isn't clear whether that is for each such time, or for all of them together"; kind = lambda v: m.vars[v].noun
    once = "it isn't clear whether that is once, or every day. Say 'Every ... must happen between ... and ...' or 'No ... may ...'"
    def go(f, yes, env, many):  # yes: does it ask for f? env: the variables around it. many: is it inside something that is counted?
        if f[0] in ('during', 'overlap', 'inside') and by_clock(f[2]):
            if many not in (False, (f[1][2] if f[1][0] == 'edge' else f[1])[1]): return each
            v = f[1][1] if f[1][0] == 'v' and f[0] != 'inside' else None
            if v and m.w.is_a(kind(v), 'lasting event') and not (rule and yes and env[v] == 'all'): return "only part of %s can be in that time. Say '... may start ...' or '... that starts ...'" % an(kind(v))
            v = v or f[1][0] == 'edge' and f[1][2][1]
            if v and rule and yes and holding(f[2], 'hours') and env[v] == 'ex' and not any((q == 'all' or q[0] == 'share') and m.w.is_a(kind(x), 'event') for x, q in env.items()): return once
            return None
        if f[0] == 'not': return go(f[1], not yes, env, many)
        if f[0] == 'value' and f[1][0] == 'agg' and f[1][4] != 'moment': return go(f[1][5], False, {**env, f[1][3]: 'agg'}, many)         # what a question asks for is all of them together
        if f[0] == 'agg': return go(f[5], False, {**env, f[3]: 'agg'}, True)
        if f[0] == 'q':
            new = {**env, f[2]: f[1]}; n = many or isinstance(f[1], tuple) and (f[1][0] != 'share' or f[1][1] in ('<', '<=') and f[2])          # "at least 90% of deploys must happen on a weekday" is about each of them, but "at most 50% may fail on a Friday" isn't
            return go(f[4], f[1] == 'ex' and yes, new, bool(many) or isinstance(f[1], tuple) or f[2] in m.firsts) or go(f[5], yes, new, n)
        return next(filter(None, (go(x, yes, env, many) for x in f[1:] if isinstance(x, tuple) and x)), None)
    return go(f, True, {}, False)
def scope_problem(s):
    """A reason to refuse, or None. s: a syntax tree; looks at every clause in it"""
    if not isinstance(s, tuple) or not s: return None
    if s[0] == 'musts':
        every = in_thing(s[1])[:1] == [('every', s[1][2][1])] if s[1][0] == 'np' else False; one = ('ref', 'it', 0) if every and any(p[0] == 'must' for p in s[2]) else s[1]       # "every ... must ... and must not ..." is about each
        does = lambda p: p[1][1] if len(s) > 3 and in_time(s[3]) else p[1]        # a time at the end can belong to one or both, which brackets show
        return next(filter(None, (scope_problem(('must', s[1], does(p), False) if p[0] == 'must' else ('mustnot', one, does(p), *p[2:])) for p in s[2])), None)
    if s[0] == 'howmany' and (r := pooled(s[1])): return r
    if s[0] == 'agg': return pooled(s[3]) or scope_problem(('np', 'every', s[3]))
    if s[0] == 'np' and s[1] == 'no' and holding(s[2], 'knownwho'): return "'no ... that knows who ...' can mean that nobody knows any of them, or that nobody knows them all. For none of them, name what happened: '... that knows any opening of the door'"
    if s[0] == 'np' and s[1][0] == 'share' and (r := pooled(s[2])): return r
    qs = None; sq = []
    if s[0] in ('must', 'did', 'mustnot', 'didnot', 'relobj', 'when', 'if', 'while', 'ask', 'cond', 'asklong'):
        subj, v = s[1], s[2]; each = s[0] in ('must', 'did') and s[3]
        sq = in_thing(subj); qs = sq + quantifiers(v)
        if any(q == 'no' for q, _ in sq) and holding(v, 'knownwho'): return "'nobody knows who ...' can mean that nobody knows any of them, or that nobody knows them all. For none of them, name what happened: '... knows any opening of the door'"
        if s[0] == 'must' and sq and sq[0][0] == 'a': return "'%s must' can mean every one, or some one. Say 'every ...', or 'There must be ... that ...'" % an(sq[0][1])
        if s[0] in ('mustnot', 'didnot') and sq and sq[0][0] in ('every', 'count', 'a', 'no'): return "'%s ... not' can mean none, or not all. Say 'No ... may ...', or name one thing" % sq[0][0]
        if (s[0] == 'mustnot' or sq and sq[0][0] == 'no') and any(q == 'every' for q, _ in qs[len(sq):]): return "'not ... always' and 'not ... throughout' can mean never, or not all the time. Say 'at any moment during ...' or 'must never'"
        if each: qs = qs[len(sq):]
    elif s[0] == 'only' and any(q == 'count' or q == 'every' for q, _ in quantifiers(s[2])): return "'only' with a number or 'always' can be read in two ways. Say 'No ... that is not ... may ...'"
    elif s[0] in ('rel', 'only', 'suchthat', 'askwho', 'askwhom'): qs = quantifiers(s[1] if s[0] == 'rel' else s[2] if s[0] != 'askwhom' else s[3])
    if qs:
        timed = {n for x in s[1:] for n in times(x)}; one = "'There must be %s that ...'" if s[1][0] != 'np' or s[1][1][0] != 'share' else "'... must each ...'%.0s"
        for i, (q, n) in enumerate(qs):
            for r, m in qs[i + 1:]:
                if q in ('a', 'count') and m == 'clause': return "it isn't clear whether it's the same %s each time. Put the 'before ...' or 'after ...' part in front" % n if n != 'time' else "it isn't clear whether that counts once for all, or anew each time. Put the 'before ...' or 'after ...' part in front"
                if q in ('a', 'count') and r == 'every': return "it isn't clear whether it's the same %s %s. For the same one, say %s. Otherwise %s" % (n, 'all the time' if m == 'moment' else 'for every ' + m, one % (an(n) if q == 'a' else 'at least ...'), "start with 'At every moment, ...' or 'Throughout ..., ...'" if m == 'moment' else "put 'every %s' first" % m)
                if q == 'count' and r == 'no' and s[0] in ('must', 'did'): return "it isn't clear whether that counts the %ss or rules out each %s. Say %s" % (n, m, one % '...')
                if q == 'a' and r == 'both' and not (s[0] == 'did' and i < len(sq)): return "it isn't clear whether it's the same %s for both. For the same one, say 'There must be %s that ...'. Otherwise write one sentence for each" % (n, an(n))
                if q == 'a' and r == 'count' and not (s[0] == 'did' and i < len(sq)): return "it isn't clear whether it's the same %s each time. Say 'There must be %s that ...', or give no number" % (n, an(n))
                if q == 'no' and r == 'a' and i == 0 and s[0] in ('must', 'did'): return "after 'no ...', say 'any %s', not 'a %s'" % (m, m)
                t_ = m in timed
                if q in ('count', 'no') and r == 'a': return "it isn't clear whether that is one %s or several. For one, say %s. For several, say %s" % (m, *(("'There is %s during which ...'" % an(m), "', each ... during %s'" % an(m)) if t_ else ("'There must be %s that ...'" % an(m), "'must each ...'")))
                if q == 'both' and r == 'a': return "it isn't clear whether it's the same %s for both. Say 'must each ...', or 'There must be %s that ...' for the same one" % (m, an(m))
                if q in ('count', 'both') and r == 'count': return "it isn't clear whether the %s count together or each. Say 'must each ...', or 'There must be ... that ...'" % (n and n + 's' or 'two')
    if s[0] in ('must', 'did') and alternatives(s[2]):
        if s[1][0] == 'both' and not s[3]: return "it isn't clear whether both have to do the same. Say '%s' if they may differ" % ('must each ...' if s[0] == 'must' else 'each ...')
        if any(q == 'both' for q, _ in quantifiers(s[2])): return "it isn't clear whether 'or' is the same for both. Write one sentence for each"
    v = s[1] if s[0] == 'not' else s[2] if s[0] in ('mustnot', 'didnot', 'only') or s[0] in ('must', 'did') and sq and sq[0][0] == 'no' else None      # what is ruled out
    if v and (both_actions(v) or any(q == 'both' for q, _ in quantifiers(v))): return "'not ... and ...' can mean neither, or not both together. Write one sentence for each, or say 'or' for neither"
    if len(s) == 3 and s[0] == 'tp' and both_times(s): return "it isn't clear whether both happen in the same one. Say 'There is a ... during which ...'"
    if s[0] == 'only' and (sq := in_thing(s[1])) and sq[0][0] != 'a': return "after 'only', give a name or say 'a ...'"
    if s[0] == 'np':
        det, (_, kind, mods, *_) = s[1:3]
        if det not in ('every', 'any', 'no') and det[0] not in ('<', '<=', 'share'):
            for m in mods:
                for q, k in in_thing(m[2]) if m[0] == 'pp' else quantifiers(m[1]) if m[0] == 'rel' and m[1][0] in ('event', 'passive', 'state', 'statepsv', 'measure', 'perf') else ():
                    if q == 'any': return "'any %s' here can mean some or every. Say 'a %s' or 'every %s'" % (k, k, k)
        if det[0] == 'nth' and any(in_thing(m[2]) for m in mods if m[0] == 'pp'): return "it isn't clear whether that is the first of all of them, or one for each. Name it first: 'When a request fails for the first time, ...', or 'For every request, ... the first answer of the request ...'"
        if isinstance(det, tuple) and any(q == 'a' for m in mods for q, _ in during(m)): return "it isn't clear whether that is one period or several. Say 'during any ...' for several, or 'There is a ... during which ...' for one"
        for m in mods:
            for q, k in (in_time(m[1]) if m[0] == 'tp' else in_thing(m[2]) if m[0] == 'pp' and m[1] != 'with' else ()):
                if q == 'every' and k != 'moment': return "it isn't clear whether there is one %s for all, or one for every %s. Say 'For every %s X, ...', or for one: 'that happens ...'" % (kind, k, k)
    for c in s:
        r = scope_problem(c)
        if r: return r
    return None
