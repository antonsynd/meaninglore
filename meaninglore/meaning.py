"""From a syntax tree to a formula.

Formulas: ('and', ...) ('or', ...) ('not', f) ('true',) ('q', kind-of-quantifier, variable, noun, which, body)
  ('fills', role, event, x) ('fixed', pred, x, y) ('holds', pred, x, y, moment) ('inside', moment, period) ('=', x, y)
  ('during'|'overlap'|'after'|'before', x, y) ('window', x, y, lo, hi, 'after'|'before') ('apart', x, y, d)
  ('open', reason): something the sentence leaves out. A reader still sees the reading, so it counts, but it can't be accepted.
Terms: ('v', variable) ('name', n) ('role', r, event) ('edge', 'start'|'end', x) ('unit', n) ('date', ms) ('that', pred, x, y, yes)
Moments: ('prior', event) ('post', event) ('at', edge) ('now',) or a variable of kind 'moment'."""
import itertools
from .words import Refused

class Drop(Exception):
    """An impossible reading. from_words: only the word list rules it out, so the author is told."""
    def __init__(self, why, from_words=False): Exception.__init__(self, why); self.why = why; self.from_words = from_words
class Unclear(Refused):
    """The words themselves leave something open that brackets can't settle: refuse the sentence whatever else it could mean."""

TRUE = ('true',); _n = itertools.count(1)
def AND(*fs):
    out = []
    for f in fs: out += f[1:] if f[0] == 'and' else () if f == TRUE else (f,)
    return TRUE if not out else out[0] if len(out) == 1 else ('and', *out)
def contains(f, x): return f == x or isinstance(f, tuple) and any(contains(c, x) for c in f)
def NOT(f): return ('not', f)
class Var:
    """Everything a binder has to remember about its variable."""
    def __init__(self, noun, pos=0, label=None, hidden=False): self.id = 'v%d' % next(_n); self.noun, self.pos, self.label, self.hidden = noun, pos, label, hidden
class Ctx:
    """What a phrase can see around it."""
    def __init__(self, **k): self.__dict__.update(dict(lift=None, anchor=None, implicit=False, moment=None, need=False, front=(), whiles=(), ante=False, event=None, never=False)); self.__dict__.update(k)
    def but(self, **k): return Ctx(**{**self.__dict__, **k})
TOP = Ctx()

class Meaning:
    def __init__(self, words): self.w = words; self.vars = {}
    def var(self, *a, **k): v = Var(*a, **k); self.vars[v.id] = v; return v.id
    def q(self, kind, v, which, body): return ('q', kind, v, self.vars[v].noun, which, body)

    # ================= things
    def thing(self, n, k, c):
        """n: a noun phrase; k: what is said of it. First in the sentence means widest scope."""
        t = n[0]
        if t == 'np':
            if len(n) > 3 and not c.ante:       # a wording that is refused, but it counts as a reading
                m = n[2][1]; why = {'a': "after 'not', 'no' or 'never', say 'any %s': '%s' can mean none, or not one of them" % (m, self.w.an(m)), 'every': "'not ... every %s' can mean none, or not all. Say 'any %s' for none" % (m, m),
                    'any': "'any %s' here can mean some or every. Say '%s' or 'every %s'" % (m, self.w.an(m), m)}.get(n[1], "'not' with a number can be read in two ways. Say 'any ...' or 'more than ...'")
                return AND(self.thing(n[:3], k, c), ('open', why))
            det, noun = n[1], n[2]; _, kind, mods, label, pos = noun
            if c.ante and det not in ('a', 'any'): raise Unclear("in a 'When', 'If' or 'While' clause use 'a' or 'the': it already covers every case")
            v = self.var(kind, pos, label); x = ('v', v); inner = c.but(lift=None, ante=False)
            if det in ('a', 'any'):
                if c.lift is not None: c.lift.append(v); return AND(self.which(noun, x, c.but(ante=False)), k(x))
                return self.q('ex', v, self.which(noun, x, inner), k(x))
            which = self.which(noun, x, inner)
            if det == 'every': return self.q('all', v, which, k(x))
            if det == 'no': return NOT(self.q('ex', v, which, k(x)))
            return self.q(det, v, which, k(x))
        if t in ('both', 'either'):
            if t == 'both' and c.ante: raise Unclear("'and' between two things in a 'When' clause can mean together or each. Write one sentence for each")
            c = c.but(lift=None); return (AND if t == 'both' else lambda *a: ('or', *a))(self.thing(n[1], k, c), self.thing(n[2], k, c))
        if t == 'described':    # "the request during a maintenance": which request is already settled, so this can be seen but not accepted
            if not self.w.is_a(n[1][0], 'event'): raise Drop('%s has no time' % self.w.an(n[1][0]))
            return AND(k(('ref', *n[1])), ('open', "'the %s' already says which one, so it takes no description" % n[1][0]))
        return k(self.term(n))
    def term(self, n):
        t = n[0]
        if t == 'of': return ('of', n[1], self.term(n[2]))
        if t == 'that': return ('that', n[2], self.term(n[1]), n[3] and self.term(n[3]), n[5], self.is_fixed(n[2]))
        return n                # ref, name, lab, it, described: settled by resolve()
    def is_fixed(self, p): return isinstance(p, tuple) or p in self.w.fixed
    def which(self, noun, x, c):
        c = c.but(front=(), whiles=(), need=False, event=None, ante=False, never=False)
        return AND(*[self.describe(m, x, c, noun[1]) for m in noun[2]])
    def describe(self, m, x, c, kind):
        t = m[0]; event = self.w.is_a(kind, 'event')
        if t == 'is': return self.vp(('state', m[1], None, m[2]), x, c)
        if t == 'rel':
            if m[2] == 'who' and not self.w.is_a(kind, 'person'): raise Drop("'who' is for people: write 'that'")
            return self.vp(m[1], x, c)
        if t == 'relobj': return self.thing(m[1], lambda s: self.vp(m[2], s, c, x), c.but(ante=False))
        if t == 'suchthat': return self.thing(m[1], lambda s: self.vp(m[2], s, c), c)
        if t == 'without': return NOT(self.having(m[1], x, c.but(lift=None)))
        if t == 'tp':
            if not event: raise Drop('%s has no time' % self.w.an(kind))
            return self.time(m[1], x, c)
        if t == 'same': return self.related(kind, m[1], x, ('sameas', m[2]))
        if t == 'pp':
            if event and self.role(kind, m[1]): return self.thing(m[2], lambda y: ('fills', self.role(kind, m[1]), x, y), c)
            if m[1] in self.w.states: return self.vp(('state', m[1], m[2], False), x, c)
            if m[1] == 'with': return self.having(m[2], x, c)
            if event: return self.related(kind, m[1], x, None)
            raise Drop("%s can't be described with '%s ...'" % (self.w.an(kind), m[1]), True)
        raise ValueError(m)
    def having(self, n, x, c):
        if 'have' not in self.w.fixed: raise Drop("the word list doesn't say what can have what", True)
        return self.thing(n, lambda y: ('fixed', 'have', x, y), c)
    def role(self, kind, prep):
        rs = self.w.event_roles.get(kind, {})
        return prep if prep in rs else 'of' if prep == 'by' and set(rs) == {'of'} else None
    def related(self, kind, prep, x, y):
        r = self.role(kind, prep)
        if not r: raise Drop("the word list doesn't give %s a '%s ...'" % (self.w.an(kind), prep), True)
        return ('fills', r, x, y)

    # ================= what happens or holds
    def vp(self, v, x, c, gap=None, items=()):
        """x: the subject. items: what was attached around the verb, innermost first"""
        t = v[0]
        if t in ('tp', 'count', 'frame', 'total', 'period', 'each', 'pp', 'adv'):
            child = v[2] if t == 'adv' else v[1]; it = (t, v[1]) if t == 'adv' else (t, *v[2:])
            return self.vp(child, x, c, gap, (it, *items))
        if t == 'not':
            if c.ante and c.event: raise Unclear("a 'When' clause needs something that happens")
            return NOT(self.vp(v[1], x, c.but(lift=None), gap, items))
        if t in ('and', 'or', 'shared'):
            if any(i[0] in ('count', 'frame', 'total', 'period') for i in items): raise Unclear('a count after two actions can count each or both together. Count them one at a time')
            if c.event: raise Unclear("a 'When' clause takes one action. Write one sentence for each")
            c2 = c.but(lift=None) if t == 'or' else c
            if t == 'shared': return self.thing(v[4], lambda y: self.vp((v[1], v[2], v[3]), x, c, y, items), c)       # "answer or log every request": one object for both
            return (AND if t == 'and' else lambda *a: ('or', *a))(*[self.vp(p, x, c2, gap, items) for p in v[1:]])
        if t in ('event', 'passive'): return self.event(v, x, c, gap, items)
        if t in ('state', 'statepsv'): return self.state(v, x, c, gap, items)
        if t == 'occurs':
            if any(i[0] != 'tp' for i in items): raise Drop("only a time phrase can follow '%s'" % v[2])
            if c.event: raise Unclear("name what happens in a 'When' clause")
            return AND(*[self.time(p, x, c, word=v[2]) for p in (v[1], *[i[1] for i in items], *c.front)], *[w(x) for w in c.whiles])
        raise ValueError(v)
    def event(self, v, x, c, gap, items):
        if c.moment: raise Unclear("'%s' happens; it doesn't hold at a moment. Say 'during ...', or 'within ... after ...'" % v[1])
        verb = self.w.verbs[v[1]]; conds = []; order = []; passive = v[0] == 'passive'
        mine, other = ('of', 'by') if passive else (verb.subject, 'of')
        if passive and verb.subject == 'of': raise Drop("'%s' has no passive" % verb.base)
        e = c.event or ('v', self.var(verb.kind, hidden=True))
        def fill(r, y): return NOT(self.thing(y[1], lambda z: ('fills', r, e, z), c)) if y[0] == 'only' else ('fills', r, e, y)
        def place(r, n):        # a thing in a role. Quantifiers keep the order of the sentence, outside the event
            if n == 'gap': conds.append(fill(r, gap))
            else: order.append((n, r))
        conds.append(fill(mine, x))
        if v[2] is not None: place('by' if passive else other, v[2])
        inner = []; outer = []; count = None; frames = [('tp', t) for t in c.front]; timed = bool(frames or c.whiles)
        for it in items:
            t = it[0]
            if t == 'pp':
                r = it[1] if it[1] in verb.roles and it[1] not in ('by', 'of') else None
                if not r: raise Drop("the word list doesn't give '%s' a '%s ...'" % (verb.base, it[1]), True)
                place(r, it[2]); continue
            if t == 'adv': raise Drop("'%s' goes with something that lasts, not with '%s'" % (it[1], verb.base))
            if t in ('count', 'frame', 'total', 'period'):
                if count: raise Drop('there are two counts')
                count = it[1]
                if t == 'frame': inner.append(('tp', it[2]))
                if t == 'total':
                    if it[2] is not None and count[0] in ('>=', '>'): raise Drop('the same as counting inside the limit')
                    if it[2] is not None: outer.append(('tp', it[2]))
                if t == 'period' and not (inner and inner[-1][1][0] == 'window'): raise Drop("'in that period' needs a time limit just before it")
            if t == 'each' and it[1] != verb.noun: raise Drop("the action here is not called '%s'" % it[1])
            if t in ('tp', 'each'): (outer if count and count[0] not in ('>=', '>') else inner).append(('tp', it[-1]))
            timed = timed or t in ('tp', 'each', 'frame') or t == 'total' and it[2] is not None
        def spread(ts):         # "during every maintenance" ranges outside the event, like any other 'every'
            out = []
            for _, p in ts:
                if p[0] == 'between' and p[1][0] == 'edge' and p[1][2] and p[1][2][:2] == ('np', 'every'):
                    y = ('v', self.var('?')); order.append((p[1][2], y)); p = ('between', ('edge', p[1][1], y), p[2])
                if p[0] == 'during' and p[1][0] == 'period' and p[1][1][0] == 'np' and p[1][1][1] == 'every':
                    y = ('v', self.var('?')); order.append((p[1][1], y)); p = ('during', ('period', y), p[2])
                out.append(p)
            return out
        inner = spread(frames + inner); outer = spread(outer); bound = {}
        def body():
            put = lambda p: self.time(self.swap(p, bound), e, c)
            ins = AND(*conds, *[('fills', r, e, y) for r, y in filled], *[put(p) for p in inner], *[w(e) for w in c.whiles])
            if c.need and not timed: ins = AND(ins, ('open', "say when to %s, for example 'within 10 s after ...'" % verb.base))
            if c.event: return AND(ins, *[put(p) for p in outer])
            out = AND(*[put(p) for p in outer]); one = lambda k, b: ('q', k, e[1], verb.kind, TRUE, b)
            if not count: return one('ex', AND(ins, out))
            f = one(count, ins)
            return f if out == TRUE else AND(f, NOT(self.fresh(one('ex', AND(ins, NOT(out))))))
        filled = []
        def quantify(i):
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
    def swap(self, t, bound):
        return bound.get(t) or (tuple(self.swap(c, bound) for c in t) if isinstance(t, tuple) else t)
    def fresh(self, f, m=None):  # a second copy of a formula needs its own variables
        m = m or {}
        if f[0] == 'q':
            o = self.vars[f[2]]; v = self.var(o.noun, o.pos, o.label, o.hidden); m = {**m, f[2]: v}
            return ('q', f[1], v, f[3], self.fresh(f[4], m), self.fresh(f[5], m))
        if f[0] == 'v': return ('v', m.get(f[1], f[1]))
        return tuple(self.fresh(c, m) if isinstance(c, tuple) and c and isinstance(c[0], str) else c for c in f)

    def state(self, v, x, c, gap, items):
        p = v[1]; passive = v[0] == 'statepsv'; obj = v[2]; fixed = self.is_fixed(p); name = p if isinstance(p, str) else 'being ' + self.w.an(p[1])
        if x[0] == 'only': raise Unclear("'only ... may' is for actions")
        if c.event: raise Unclear("a 'When' clause needs something that happens. Say 'While ...' for something that lasts%s" % (", or 'If ...' for what never changes" if fixed else ''))
        for it in items:
            if it[0] == 'pp': raise Drop("'%s' has no '%s ...'" % (name, it[1]), True)
            if it[0] not in ('tp', 'adv'): raise Drop("'%s' isn't something that can be counted in time" % name)
        co = c.but(ante=False, lift=None) if obj and obj[:2] == ('np', 'no') else c          # "if a request has no token"
        def said(m):
            def atom(y):
                a, b = (y, x) if passive else (x, y)
                if isinstance(p, tuple): return ('isa', x, p[1])
                return ('fixed', p, a, b) if fixed else ('holds', p, a, b, m)
            return atom(None) if obj is None else atom(gap) if obj == 'gap' else self.thing(obj, atom, co)
        if fixed:
            if items or c.front or c.whiles: raise Drop("the word list says '%s' never changes, so it takes no time" % name, True)
            return said(None)
        advs = [i[1] for i in items if i[0] == 'adv']; ts = [i[1] for i in items if i[0] == 'tp'] + list(c.front)
        if advs == ['always'] and len(ts) == 1 and ts[0][0] in ('during', 'throughout', 'some') and not c.moment:       # "during every story night, every door must always be locked"
            if ts[0][0] == 'some': raise Unclear("say 'always' or 'at some moment', not both")
            advs = []; ts = [('throughout', ts[0][1])]
        if len(advs) + len(ts) + bool(c.moment) > 1: raise Drop('it says twice when this holds')
        every = lambda per: (lambda m: self.q('all', m, per(m) if per else TRUE, said(('v', m))))(self.var('moment', hidden=True))
        if advs == ['always']: return every(None)
        if advs:
            if not c.anchor: raise Unclear("'%s' needs a 'When ...' to say at which moment" % advs[0])
            return said(('prior' if advs[0] == 'already' else 'post', c.anchor))
        if c.moment: return said(c.moment)
        if not ts and c.never: m = self.var('moment', hidden=True); return self.q('ex', m, TRUE, said(('v', m)))
        if not ts:
            if c.implicit and c.anchor: return said(('prior', c.anchor))
            return AND(said(('open',)), ('open', "say when: 'already' (just before), 'then' (just after), 'always', 'throughout ...' or 'at the end of ...'"))
        tp = ts[0]; k = tp[0]
        if k == 'now': return said(('now',))
        if k == 'at': return self.thing(self.edge(tp[1]), lambda y: said(('at', ('edge', tp[1][1], y))), c)
        if k == 'throughout': return self.period(tp[1], lambda per: every(lambda m: ('inside', ('v', m), per)), c)
        if k == 'some': return self.period(tp[1], lambda per: (lambda m: self.q('ex', m, ('inside', ('v', m), per), said(('v', m))))(self.var('moment', hidden=True)), c)
        if k in ('during', 'after', 'before'): return AND(said(('open',)), ('open', "'%s' with '%s' can mean all the time or at some moment. Say 'throughout ...', 'from ... until ...' or 'at some moment during ...'" % (k, p)))
        raise Drop("'%s' lasts, so it can't happen at a time. Say 'throughout ...'" % p)

    # ================= time
    def edge(self, p):
        if p[2] is None: raise Unclear("'at the %s' of what?" % p[1])
        return p[2]
    def period(self, p, k, c):
        if p[0] == 'from':              # "from the locking until the opening" also says that the opening comes later
            a, b = p[1:]; same = a[0] == b[0] == 'edge' and a[1] == 'start' and b[1] == 'end' and b[2] and b[2][0] == 'ref' and a[2] and (a[2][0] == 'v' or a[2][0] == 'np' and a[2][2][1] == b[2][1])
            if not same and 'date' not in (a[0], b[0]) and not any(t[0] == 'edge' and t[2] and t[2][0] == 'unit' for t in (a, b)):
                k0 = k; k = lambda per: AND(('window', per[2], per[1], 0, None, 'after'), k0(per))
        if p[0] == 'from' and p[1][0] == 'edge' and p[1][2] and p[1][2][:2] == ('np', 'every'): return self.thing(p[1][2], lambda y: self.point(p[2], lambda z: k(('from', ('edge', p[1][1], y), z)), c), c)
        if p[0] == 'next': return self.point(p[2], lambda y: k(('next', p[1], y)), c)
        if p[0] == 'from': return self.point(p[1], lambda y: self.point(p[2], lambda z: k(('from', y, z)), c), c)
        if p[1][0] in ('v', 'date'): return k(('period', p[1]))
        return self.thing(p[1], lambda y: k(('period', y)), c)
    def point(self, p, k, c, way='after', far=False):
        if p[0] == 'date': return k(p)
        n = p[1] if p[0] == 'pt' else self.edge(p); det = n[1] if n[0] == 'np' else None
        if far and det == 'a' and not c.ante: raise Unclear("'at least ... %s a ...' can mean one of them is that far away, or all of them are. Say 'No ... may ... within ... %s any ...', or 'after a ...'" % (way, way))
        if way == 'before' and det in ('a', 'every') and not c.ante: raise Unclear("'before %s ...' can mean before the first one or before some one. Turn it round: 'must come after ...'" % det)
        if det not in (None, 'a', 'any') and not (det == 'every' and way == 'after'): raise Unclear("count from one thing: 'after the ...' or 'after a ...'")
        if det == 'every': raise Unclear("'after every ...' can mean after each one or after the last one")
        if p[0] == 'edge': return self.thing(n, lambda y: k(('edge', p[1], y)), c)
        return self.thing(n, k, c)
    def time(self, p, e, c, word=None):
        k = p[0]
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
        if k == 'between': return self.point(p[1], lambda y: self.point(p[2], lambda z: AND(('window', e, y, 0, None, 'after'), ('window', e, z, 0, None, 'before')), c), c)
        raise Drop("'%s' goes with something that lasts" % {'at': 'at the ...', 'some': 'at some moment', 'now': 'now'}.get(k, 'throughout'))

    def adjectival(self, s):    # "the door is locked": when the word list has 'locked' as a state, the bare word is the state, not the action
        if s[:1] == ('passive',) and s[2] is None and (pp := self.w.clash.get(s[1])): return pp
        return next((r for c in s if isinstance(c, tuple) and (r := self.adjectival(c))), None)

    # ================= whole sentences
    def sentence(self, s, c=TOP):
        t = s[0]
        if t == 'claim': return self.sentence(s[1], c)
        if t == 'present':      # "the server answers every request": a habit, a rule or a report?
            for m in self.main(s[1]):
                if m[0] in ('did', 'didnot') and any(x[0] in ('event', 'passive', 'occurs') for x in self.cores(m[2])): raise Unclear("the plain present can be a habit, a rule or a report. Say 'must ...' for a rule, or use the past for what happened")
            return self.sentence(s[1], c)
        if t == 'all': return AND(self.sentence(s[1], c), self.sentence(s[2], c))
        if t == 'not': return NOT(self.sentence(s[1], c))
        if t in ('must', 'did'): return self.thing(s[1], lambda x: self.vp(s[2], x, c), c)
        if t == 'mustnot' and len(s) > 3: c = c.but(never=True)
        if t in ('mustnot', 'didnot'): return self.thing(s[1], lambda x: NOT(self.vp(s[2], x, c)), c)
        if t == 'only':
            if s[2][0] in ('and', 'or'): raise Unclear("'only' with two actions: write one sentence for each")
            return NOT(self.vp(s[2], ('only', s[1]), c))
        if t == 'there': return self.thing(s[1], lambda x: AND(*[self.time(p, x, c) for p in c.front], *[w(x) for w in c.whiles]), c)
        if t == 'therewhich': return self.thing(('np', 'a', s[1]), lambda x: self.sentence(s[2], self.fronted(c, ('during', ('period', x), 'during'))), c)
        if t == 'theresuch': return self.thing(('np', 'a', s[1]), lambda x: self.sentence(s[2], c), c)
        if t == 'apart':
            _, noun, prep, same, d = s; r = self.role(noun, prep)
            if not r: raise Drop("the word list doesn't give %s a '%s ...'" % (self.w.an(noun), prep), True)
            if not self.w.fits((same,), self.w.event_roles[noun][r]): raise Drop('%s is not %s %s' % (self.w.an(noun), prep, self.w.an(same)), True)
            a, b = self.var(noun, hidden=True), self.var(noun, hidden=True); x, y = ('v', a), ('v', b)
            return self.q('all', a, TRUE, self.q('all', b, AND(NOT(('=', x, y)), ('fills', r, x, ('role', r, y))), ('apart', x, y, d)))
        if t == 'front': return self.front(s[1], s[2], c)
        raise ValueError(s)
    def used(self, m, rest, c):
        f = rest(c.but(moment=m))
        if not contains(f, m): raise Unclear('nothing in this sentence can change from one moment to the next, so leave the time out')
        return f
    def fronted(self, c, p): return c.but(front=c.front + (p,))
    def main(self, s):          # the claims under the fronted phrases
        return self.main(s[2]) if s[0] in ('front', 'therewhich', 'theresuch') else self.main(s[1]) + self.main(s[2]) if s[0] == 'all' else [s]
    def front(self, f, s, c):
        t = f[0]; rest = lambda c: self.sentence(s, c)
        if t == 'tp':
            p = f[1]
            if p[0] == 'window' and p[1] == 0 and any(m[0] in ('mustnot', 'didnot', 'not', 'only') or m[1][:2] == ('np', 'no') for m in self.main(s)):
                raise Unclear("'within ...' in front of 'must not' can sound like a deadline for stopping. Say 'during the ... after ...'")
            if p[0] == 'during' and p[1][0] == 'period' and p[1][1][0] == 'np':
                n = p[1][1]
                if n[1] == 'every': return self.thing(n, lambda x: rest(self.fronted(c, ('during', ('period', x), p[2]))), c)
                raise Unclear("'During %s ...' in front can mean one or any. Say 'During every ...' or 'There is a ... during which ...'" % (n[1] if isinstance(n[1], str) else 'exactly 1' if n[1] == ('=', 1) else '(a number of)'))
            if p[0] in ('throughout', 'some'):      # it comes first, so "at least 1 guard" is chosen anew at every moment
                v = self.var('moment', hidden=True); return self.period(p[1], lambda per: self.q('all' if p[0] == 'throughout' else 'ex', v, ('inside', ('v', v), per), self.used(('v', v), rest, c)), c)
            if p[0] == 'between':       # "between the start of every call and the end of the call"
                a, b = p[1:]
                if a[0] == 'edge' and a[2] and a[2][:2] == ('np', 'every'):
                    return self.thing(a[2], lambda x: rest(self.fronted(c, ('between', ('edge', a[1], x), b))), c)
            if any(q == 'a' for q, _ in tp_quantifiers(p)): raise Unclear("a time phrase with 'a ...' in front can mean one of them or every one. Say 'When ..., ...' or 'For every ..., ...', or put it last")
            if p[0] == 'at' and p[1][2]: return self.thing(p[1][2], lambda x: self.used(('at', ('edge', p[1][1], x)), rest, c), c)
            return rest(self.fronted(c, p))
        if t == 'moment': v = self.var('moment', hidden=True); return self.q('all', v, TRUE, self.used(('v', v), rest, c))
        if t == 'for': return self.thing(('np', 'every', f[1]), lambda x: rest(c), c)
        if t == 'edge':         # "when a siren call starts": measured from that moment
            if f[2][0] not in ('np', 'ref', 'lab'): raise Drop('say which one')
            lift = []; box = []
            def said(x): box.append(x); return TRUE
            conds = self.thing(f[2], said, Ctx(lift=lift, ante=True))
            body = rest(c.but(anchor=('edge', f[1], box[0]), need=True)); f = body if conds == TRUE else ('or', NOT(conds), body)
            for x in reversed(lift): f = self.q('all', x, TRUE, f)
            return f
        n, v = f[1:]; lift = []; core = v
        while core[0] in ('tp', 'count', 'frame', 'total', 'period', 'each', 'pp', 'adv'): core = core[2] if core[0] == 'adv' else core[1]
        if t == 'when':
            if core[0] not in ('event', 'passive'): raise Unclear("a 'When' clause needs one thing that happens. Say 'While ...' for something that lasts, or 'If ...' for what never changes")
            verb = self.w.verbs[core[1]]; e = self.var(verb.kind, hidden=not verb.noun); ev = ('v', e)
            conds = self.thing(n, lambda x: self.vp(v, x, Ctx(lift=lift, anchor=ev, implicit=True, ante=True, event=ev)), Ctx(lift=lift, anchor=ev, implicit=True, ante=True))
            f = self.q('all', e, conds, rest(c.but(anchor=ev, need=True)))
        elif t == 'if':
            if any(x[0] in ('event', 'passive') for x in self.cores(v)): raise Unclear("say 'When ...' for something that happens")
            if not all(x[0] in ('state', 'statepsv') and self.is_fixed(x[1]) for x in self.cores(v)): raise Unclear("say 'While ...' for something that can change")
            conds = self.thing(n, lambda x: self.vp(v, x, Ctx(lift=lift, ante=True)), Ctx(lift=lift, ante=True))
            f = ('or', NOT(conds), rest(c))
        else:
            if any(x[0] == 'occurs' for y in [v, *[m[2] for m in self.main(s) if len(m) > 2 and isinstance(m[2], tuple)]] for x in self.cores(y)): raise Drop("'While ...' takes no other time phrase")
            if any(x[0] in ('event', 'passive') or x[0] in ('state', 'statepsv') and self.is_fixed(x[1]) for x in self.cores(v)): raise Unclear("'While' needs something that lasts and can change. Say 'When ...' for something that happens")
            holds = lambda m: self.thing(n, lambda x: self.vp(v, x, Ctx(lift=lift, ante=True, moment=m)), Ctx(lift=lift, ante=True))
            mains = self.main(s); states = [all(x[0] in ('state', 'statepsv') for x in self.cores(m[2])) if m[0] in ('must', 'mustnot') else m[0] == 'there' and None for m in mains]
            if all(states):
                m = self.var('moment', hidden=True); h = holds(('v', m)); f = self.q('all', m, h, rest(c.but(moment=('v', m))))
            elif any(states) or any(not (m[0] in ('mustnot', 'only') or m[0] == 'must' and m[1][:2] == ('np', 'no')) for m in mains):
                raise Unclear("'While ...' goes with 'must not' or with something that lasts. For something to be done, say 'When ...' and by when")
            else:
                first = []           # the clause is built once per action, at the moment just before it, always about the same things
                def at(e):
                    h = holds(('prior', e)); new = list(lift); del lift[:]
                    if not first: first.extend(new); return h
                    return self.rename(h, dict(zip(new, first)))
                f = rest(c.but(whiles=c.whiles + (at,))); lift = first
        for x in reversed(lift): f = self.q('all', x, TRUE, f)
        return f
    def rename(self, f, m):
        if f[0] == 'v': return ('v', m.get(f[1], f[1]))
        return tuple(self.rename(c, m) if isinstance(c, tuple) and c and isinstance(c[0], str) else c for c in f)
    def cores(self, v):
        if v[0] == 'shared': return list(v[2:4])
        if v[0] in ('and', 'or'): return self.cores(v[1]) + self.cores(v[2])
        if v[0] == 'adv': return self.cores(v[2])
        if v[0] in ('tp', 'count', 'frame', 'total', 'period', 'each', 'pp', 'not'): return self.cores(v[1])
        return [v]

    # ================= questions: (what is asked, formula with one open variable)
    def question(self, s):
        t = s[0]
        if t == 'ask': return ('yes', None, self.thing(s[1], lambda x: self.vp(s[2], x, TOP), TOP))
        if t == 'askwhen':
            core = self.cores(s[2])
            if len(core) != 1 or core[0][0] not in ('event', 'passive'): raise Unclear("'when' asks about something that happens. For something that lasts, ask 'Was ... at the end of ...?'")
            if s[1][0] in ('np', 'both', 'either'): raise Unclear("ask 'when' about one thing at a time, by name")
            e = self.var(self.w.verbs[core[0][1]].kind, hidden=True)
            return ('when', e, self.thing(s[1], lambda x: self.vp(s[2], x, Ctx(event=('v', e))), TOP))
        w = s[1]; noun = w[1]; x = self.var(noun[1], noun[4], noun[3]); who = self.which(noun, ('v', x), TOP)
        if t == 'askwho': f = self.vp(s[2], ('v', x), TOP)
        else:
            if s[2][0] == 'np' and s[2][1] != 'a': raise Unclear("'which ... did every ...' can ask for one answer or one for each. Ask about one thing, or turn it round")
            v = s[3]; f = self.thing(s[2], lambda y: self.vp(v, y, TOP, ('v', x)), TOP)
        return ({'which': 'list', 'howmany': 'number'}[w[0]], x, AND(who, f))

# ================= wordings that brackets can't settle: which quantifier is wider, one or several, together or each
def quantifiers(v):
    """The quantifiers of one verb phrase, in the order of the sentence: (class, how it reads)"""
    t = v[0] if isinstance(v, tuple) and v else None
    def thing(n):
        if not isinstance(n, tuple): return []
        if n[0] == 'np' and len(n) > 3: return []
        if n[0] == 'np': return [('every' if n[1] == 'every' else 'a' if n[1] == 'a' else 'any' if n[1] == 'any' else 'no' if n[1] == 'no' else 'count', n[2][1])]
        if n[0] == 'both': return [('both', '')]
        if n[0] == 'of': return thing(n[2])
        return []
    def tp(p):
        if p[0] == 'throughout': return [('every', 'moment')] + tp(('', p[1]))
        if p[0] == 'outside': return []
        out = []
        for x in p[1:]:
            if isinstance(x, tuple) and x: out += thing(x) if x[0] == 'np' else tp(x) if x[0] in ('pt', 'edge', 'period', 'next', 'from') else []
        return out
    if t in ('event', 'passive', 'state', 'statepsv'): return thing(v[2])
    if t == 'occurs': return tp(v[1])
    if t == 'adv': return [('every', 'moment')] * (v[1] == 'always') + quantifiers(v[2])
    if t == 'tp': return quantifiers(v[1]) + tp(v[2])
    if t in ('count', 'period'): return quantifiers(v[1]) + [('count', 'time')]
    if t in ('frame', 'total'): return quantifiers(v[1]) + [('count', 'time')] + (tp(v[3]) if v[3] else [])
    if t == 'each': return quantifiers(v[1])
    if t == 'pp': return quantifiers(v[1]) + thing(v[3])
    if t == 'shared': return thing(v[4])
    if t in ('and', 'or'): return quantifiers(v[1]) + quantifiers(v[2])
    if t == 'not': return quantifiers(v[1])
    return []
def both_times(v):              # "answer X and log Y during a maintenance": the same one, or one each?
    core = v[1]
    while isinstance(core, tuple) and core and core[0] == 'tp' and len(core) == 3: core = core[1]
    return core[0] in ('and', 'or', 'shared') and any(q == 'a' for q, _ in quantifiers(('occurs', v[2])))
def tp_quantifiers(p): return quantifiers(('occurs', p))
def during(m):                  # the quantifiers of the time phrases in a description
    if m[0] == 'tp': return quantifiers(('occurs', m[1]))
    v = m[1] if m[0] == 'rel' else m[2] if m[0] in ('relobj', 'suchthat') else None; out = []
    while isinstance(v, tuple) and v and v[0] in ('tp', 'occurs', 'pp', 'count'):
        out += quantifiers(('occurs', v[1])) if v[0] == 'occurs' else quantifiers(('occurs', v[2])) if v[0] == 'tp' else []; v = v[1] if v[0] != 'occurs' else None
    return out
def times(v):                   # the nouns of its time phrases
    if not isinstance(v, tuple) or not v: return []
    return ([n for _, n in quantifiers(('occurs', v[-1]))] if v[0] in ('tp', 'frame', 'total') and isinstance(v[-1], tuple) else []) + (times(v[1]) if v[0] in ('tp', 'count', 'frame', 'total', 'pp', 'and', 'or') else [])
def scope_problem(s, word=None):
    """A reason to refuse, or None. s: a syntax tree; looks at every clause in it"""
    if not isinstance(s, tuple): return None
    qs = None; sq = []; each = False; an = lambda w: ('an ' if w[0] in 'aeiou' else 'a ') + w; timed = set()
    if s and s[0] in ('must', 'did', 'mustnot', 'didnot', 'relobj', 'when', 'if', 'while', 'ask'):
        subj, v = s[1], s[2]; each = s[0] in ('must', 'did') and s[3]
        sq = quantifiers(('state', '', subj)); qs = sq + quantifiers(v)
        if s[0] == 'must' and sq and sq[0][0] == 'a': return "'%s must' can mean every one, or some one. Say 'every ...', or 'There must be ... that ...'" % an(sq[0][1])
        if s[0] in ('mustnot', 'didnot') and sq and sq[0][0] in ('every', 'count', 'a', 'no'): return "'%s ... not' can mean none, or not all. Say 'No ... may ...', or name one thing" % sq[0][0]
        if (s[0] == 'mustnot' or sq and sq[0][0] == 'no') and any(q == 'every' for q, _ in qs[len(sq):]): return "'not ... always' and 'not ... throughout' can mean never, or not all the time. Say 'at any moment during ...' or 'must never'"
        if each: qs = qs[len(sq):]
    elif s and s[0] == 'only' and any(q == 'count' or q == 'every' for q, _ in quantifiers(s[2])): return "'only' with a number or 'always' can be read in two ways. Say 'No ... that is not ... may ...'"
    elif s and s[0] in ('rel', 'only', 'suchthat', 'askwho', 'askwhom'): qs = quantifiers(s[1] if s[0] == 'rel' else s[2] if s[0] != 'askwhom' else s[3])
    if qs:
        timed = {n for x in s[1:] for n in times(x)}
        for i, (q, n) in enumerate(qs):
            for r, m in qs[i + 1:]:
                if q in ('a', 'count') and r == 'every': return "it isn't clear whether it's the same %s %s. For the same one, say 'There must be %s that ...'. Otherwise %s" % (n, 'all the time' if m == 'moment' else 'for every ' + m, an(n) if q == 'a' else 'at least ...', "start with 'At every moment, ...' or 'Throughout ..., ...'" if m == 'moment' else "put 'every %s' first" % m)
                if q == 'count' and r == 'no' and s[0] in ('must', 'did'): return "it isn't clear whether that counts the %ss or rules out each %s. Say 'There must be ... that ...'" % (n, m)
                if q == 'a' and r == 'count' and not (s[0] == 'did' and i < len(sq)): return "it isn't clear whether it's the same %s each time. Say 'There must be %s that ...', or give no number" % (n, an(n))
                if q == 'no' and r == 'a' and i == 0 and s[0] in ('must', 'did'): return "after 'no ...', say 'any %s', not 'a %s'" % (m, m)
                t_ = m in timed
                if q in ('count', 'no') and r == 'a': return "it isn't clear whether that is one %s or several. For one, say %s. For several, say %s" % (m, *(("'There is %s during which ...'" % an(m), "', each ... during %s'" % an(m)) if t_ else ("'There must be %s that ...'" % an(m), "'must each ...'")))
                if q in ('count', 'both') and r == 'count': return "it isn't clear whether the %s count together or each. Say 'must each ...', or 'There must be ... that ...'" % (n and n + 's' or 'two')
    if len(s) == 3 and s[0] == 'tp' and both_times(s): return "it isn't clear whether both happen in the same one. Say 'There is a ... during which ...'"
    if s and s[0] == 'only' and quantifiers(('state', '', s[1]))[:1] and quantifiers(('state', '', s[1]))[0][0] != 'a': return "after 'only', give a name or say 'a ...'"
    if s and s[0] == 'np' and s[1] not in ('every', 'any', 'no') and s[1][0] not in ('<', '<='):
        for m in s[2][2]:
            for q, k in quantifiers(('event', None, m[2])) if m[0] == 'pp' else quantifiers(m[1]) if m[0] == 'rel' and m[1][0] in ('event', 'passive', 'state', 'statepsv') else ():
                if q == 'any': return "'any %s' here can mean some or every. Say 'a %s' or 'every %s'" % (k, k, k)
    if s and s[0] == 'np' and isinstance(s[1], tuple) and any(q == 'a' for m in s[2][2] for q, _ in during(m)): return "it isn't clear whether that is one period or several. Say 'during any ...' for several, or 'There is a ... during which ...' for one"
    if s and s[0] == 'np':
        for m in s[2][2]:
            for q, k in (tp_quantifiers(m[1]) if m[0] == 'tp' else quantifiers(('event', None, m[2])) if m[0] == 'pp' and m[1] != 'with' else ()):
                if q == 'every' and k != 'moment': return "it isn't clear whether there is one %s for all, or one for every %s. Say 'For every %s X, ...', or for one: 'that happens ...'" % (s[2][1], k, k)
    for c in s:
        r = scope_problem(c)
        if r: return r
    return None
