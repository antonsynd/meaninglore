"""The loose grammar. It is meant to find every way to group a sentence, not only the intended one; types and checks come later.

A rule is (left side, right side, action). On the right side, lower-case items are the words themselves and the rest are symbols.
Words aren't passed to the action. Symbols carry features after dots:
  verb form   base ("must be"), do ("did answer"), sg, pl, pr (what follows "is not")
  polarity    pos, neg (under "not": "any" and no other quantifier), mix (inside a description under "not": both)
  tense       now, past
Actions build a syntax tree out of tuples, described where meaning.py reads them."""
import itertools
from fractions import Fraction
from .words import Refused, exact
RULES = []
def rule(left, right, action=lambda *a: a[0] if a else None): RULES.append((left, tuple(right.split()), action))
FIN = ('sg', 'pl'); FORMS = ('base', 'do', 'sg', 'pl', 'pr'); POL = ('pos', 'neg', 'mix'); TENSE = ('now', 'past')
DO = {'now': {'sg': 'does', 'pl': 'do'}, 'past': {'sg': 'did', 'pl': 'did'}}
BE = {'now': {'sg': 'is', 'pl': 'are'}, 'past': {'sg': 'was', 'pl': 'were'}}
HAVE = {'base': 'have', 's': 'has', 'past': 'had'}
def verb_class(f, t): return 'base' if f in ('base', 'do') or f == 'pl' and t == 'now' else 's' if t == 'now' else 'past'
def mod(n, m): return ('n', n[1], n[2] + (m,), n[3], n[4])

# ---------------- things
rule('D', 'the Noun.sg', lambda n: ('ref', *n)); rule('D', 'Name', lambda n: ('name', *n)); rule('D', 'Label', lambda l: ('lab', l)); rule('D', 'It')
rule('D', 'the Role of D', lambda r, d: ('of', r, d)); rule('D', 'the Noun.sg of D', lambda n, d: ('of', n[0], d))
rule('D', "D 's Role", lambda d, r: ('of', r, d)); rule('D', "D 's Noun.sg", lambda d, n: ('of', n[0], d))
rule('D', 'Its Role', lambda i, r: ('of', r, i)); rule('D', 'Its Noun.sg', lambda i, n: ('of', n[0], i))
ONES = {'every': ('everyone', 'everybody'), 'a': ('someone', 'somebody'), 'any': ('anyone', 'anybody'), 'no': ('nobody',)}      # said of the kind 'person'
rule('CMP', 'exactly', lambda: '='); rule('CMP', 'at least', lambda: '>='); rule('CMP', 'at most', lambda: '<='); rule('CMP', 'more than', lambda: '>'); rule('CMP', 'fewer than', lambda: '<')
def det(q, mark=()): return lambda n: ('np', q, n, *mark)
def counted(mark=()): return lambda c, k, n: ('np', (c, k), n, *(() if c == '>' else mark))
def share(op, k, n):
    if k > 100: raise Refused('a share is at most 100%')
    return ('np', ('share', op, exact(Fraction(k) / 100)), n)
for t in TENSE:
    N = '%s N.%s.mix.' + t
    for p in POL:
        P = '%s.%s' % (p, t)
        # Refused wordings are still readings, marked with why: "must not log any request during a maintenance" mustn't quietly become "[any request during a maintenance]"
        no = ('neg',) if p == 'neg' else (); any_ = ('pos',) if p == 'pos' else ()
        rule('NP.sg.' + P, 'D')
        for w, q in (('every', 'every'), ('a', 'a'), ('an', 'a'), ('no', 'no')): rule('NP.sg.' + P, N % (w, 'sg'), det(q, no))
        rule('NP.sg.' + P, N % ('CMP One', 'sg'), counted(no)); rule('NP.pl.' + P, N % ('CMP Many', 'pl'), counted(no))
        for u in FIN: rule('NP.%s.%s' % (u, P), N % ('any', u), det('any', any_))
        for all_ in ('', 'all '): rule('NP.pl.' + P, 'CMPA Dec % of ' + all_ + 'N.pl.mix.' + t, lambda c, k, n, no=no: share(c, k, n) + (() if c == '>' else no))
        for u in ('sg',) if p == 'neg' else FIN:
            rule('NP.pl.' + P, 'NP.sg.%s and NP.%s.%s' % (P, u, P), lambda x, y: ('both', x, y)); rule('NP.%s.%s' % (u, P), 'NP.sg.%s or NP.%s.%s' % (P, u, P), lambda x, y: ('either', x, y))
        for u in FIN: rule('OB.' + P, 'NP.%s.%s' % (u, P))
        rule('NP.sg.' + P, 'the Ord N.sg.mix.' + t, lambda k, n, p=p, q='all' if P == 'pos.now' else 'ex': ('np', ('nth', k, q, p), n))
        for a, u in (('the Most ', 'sg'), ('the Most of all ', 'pl')): rule('TOP.' + P, a + 'N.%s.mix.%s' % (u, t), lambda m, n, p=p, q='all' if P == 'pos.now' else 'ex': ('np', ('nth', ('bestof', m), q, p), n))
        rule('NP.sg.' + P, 'TOP.' + P)
        for w, s in itertools.product(('that', 'who'), {t, 'past'}): rule('NP.sg.' + P, 'the Noun.sg %s DOER.%s' % (w, s), lambda n, v, p=p, q='all' if P == 'pos.now' else 'ex': ('np', ('nth', v, q, p), ('n', n[0], (), None, n[1])))        # "the guard that opened the most doors"
        for q in {'pos': ('every', 'a', 'no'), 'neg': ('any',), 'mix': tuple(ONES)}[p]: rule('NP.sg.' + P, 'ONE.%s.%s' % (q, t), det(q))

# ---------------- descriptions: "request that arrives during a maintenance", "key in the box", "answer by the server"
for t in TENSE:
    P = 'mix.' + t
    for u in FIN:
        N = 'N.%s.%s' % (u, P)
        rule(N, 'Noun.' + u, lambda n: ('n', n[0], (), None, n[1])); rule(N, 'Noun.%s Label' % u, lambda n, l: ('n', n[0], (), l, n[1]))
        rule(N, 'Adj ' + N, lambda a, n: mod(n, ('is', a)))
        rule(N, '%s RC.%s.%s' % (N, u, P), mod); rule(N, '%s TP.%s' % (N, P), lambda n, x: mod(n, ('tp', x)))
        for prep in ('Prep', 'Of', 'By'): rule(N, '%s %s OB.%s' % (N, prep, P), lambda n, r, o: mod(n, ('pp', r, o)))
        for prep in ('Prep', 'Of', 'By'): rule(N, '%s %s the same Noun.sg' % (N, prep), lambda n, r, m: mod(n, ('same', r, m[0])))
        for art in ('a', 'an'): rule(N, '%s without %s N.sg.%s' % (N, art, P), lambda n, m: mod(n, ('without', ('np', 'any', m))))
        for w in ('that', 'who'):
            rule('RC.%s.%s' % (u, P), '%s VP.%s.%s' % (w, u, P), lambda v, w=w: ('rel', v, w))
            rule('RC.%s.%s' % (u, P), '%s NOT.%s.%s' % (w, u, t), lambda v, w=w: ('rel', v, w))
        for v in FIN:
            rule('RC.%s.%s' % (u, P), 'that NP.%s.%s GAP.%s.%s' % (v, P, v, P), lambda s, v: ('relobj', s, v))
            rule('RC.%s.%s' % (u, P), 'that NP.%s.%s %s not GAP.do.neg.%s' % (v, P, DO[t][v], t), lambda s, v: ('relobj', s, ('not', v)))
            rule('RC.%s.%s' % (u, P), 'that NP.%s.%s %s not DGAP.neg.%s' % (v, P, HAVE[verb_class(v, t)], t), lambda s, v, t=t: ('relobj', s, ('not', ('perf', v, t))))
            rule('RC.%s.%s' % (u, P), 'that NP.%s.%s %s GAP.pr.%s' % (v, P, BE[t][v], P), lambda s, v: ('relobj', s, v)); rule('RC.%s.%s' % (u, P), 'that NP.%s.%s %s not GAP.pr.neg.%s' % (v, P, BE[t][v], t), lambda s, v: ('relobj', s, ('not', v)))       # "the room that Ana is in now"
        rule('RC.%s.%s' % (u, P), 'such that NP.sg.%s VP.%s.%s' % (P, u, P), lambda s, v: ('suchthat', s, v))

# ---------------- amounts: "a size of at most 5 MB", "the size of every answer", "larger than the request"
for w, o in (('exactly', '='), ('at least', '>='), ('at most', '<='), ('more than', '>'), ('less than', '<')): rule('CMPA', w, lambda o=o: o)
rule('VALUE', 'Dec AU', lambda n, u: ('num', n * u[1], u[0])); rule('VALUE', 'Dec', lambda n: ('num', n, None))
def than(name, op, n): return ('measure', name, op, ('amtat', ('amt', name, n[1]), n[2]) if n[0] == 'was' else n if n[0] in ('num', 'amt', 'agg', 'times', 'sum', 'amtat', 'then') else ('amt', name, n))
def by(o, d, op, n):            # "at least 5 cm taller than Ana": >= her height and 5 cm. o: None if it says neither 'exactly' nor 'at least'
    return (o and o.replace('>', '<') if op == '<' else o or '=', ('plus', n, (d[0], -d[1] if op == '<' else d[1], d[2]), 'low' if d[1] <= 0 else None if o in ('=', '>', '>=') else 'bare' if o is None else 'at least' if o == '<' else 'more than'))
def asked(t): return t if not isinstance(t, tuple) else (*t[:4], 'ask') if t[:1] == ('agg',) else tuple(map(asked, t))        # an average that is asked for may turn out to be of nobody
def times(k, a):
    if k <= 0: raise Refused('a multiple is more than 0')
    return ('times', a, exact(k))
LIKE = (('larger', '>'), ('greater', '>'), ('higher', '>'), ('smaller', '<'), ('lower', '<'))          # said of any amount: "the balance of Ana must be larger than ..."
def farther(name, o, d, op, n): m = than(name, op, n); o, y = by(o, d, op, m[3]); return ('measure', name, o, y)
for t in TENSE:
    for p in POL:
        P = '%s.%s' % (p, t); NP = 'NP.sg.' + P; A = 'AMT.' + P
        rule(A, 'the Amt of ' + NP, lambda a, n: ('amt', a, n)); rule(A, "D 's Amt", lambda d, a: ('amt', a, d)); rule(A, 'Its Amt', lambda i, a: ('amt', a, i)); rule(NP, A)
        for f in ('average', 'total'):
            for all_ in ('', 'all '): rule(A, 'the %s Amt of %sN.pl.mix.%s' % (f, all_, t), lambda a, n, f=f, p=p: ('agg', f, a, n, p))
        rule('COMB.' + P, 'the number of N.pl.mix.' + t, lambda n: ('howmany', n))
        for w, k in (('twice', 2), ('half', Fraction(1, 2)), ('half of', Fraction(1, 2))): rule('COMB.' + P, '%s %s' % (w, A), lambda a, k=k: ('times', a, k))
        rule('COMB.' + P, 'Dec times ' + A, times); rule('COMB.' + P, 'Dec %% of %s' % A, lambda k, a: times(Fraction(k) / 100, a))
        rule(A, 'COMB.' + P)
        for w, k in (('plus', 1), ('minus', -1)): rule('COMB.' + P, '%s %s %s' % (A, w, A), lambda a, b, k=k: ('sum', a, b, k)); rule('COMB.' + P, '%s %s VALUE' % (A, w), lambda a, b, k=k: ('sum', a, b, k))
        for w in ('before', 'after'): rule('TA.' + P, 'just %s %s' % (w, NP), lambda n, w=w: (w, n))
        rule('TA.' + P, 'at PLACE ' + NP, lambda e, n: ('at', ('edge', e, n))); rule(A, '%s TA.%s' % (A, P), lambda a, x: ('amtat', a, x))         # "the balance of Ana at the end of scene 3"
        for w in ('', 'it was '): rule('THEN.' + P, w + 'TA.' + P, lambda x, w=w: ('then', x, w))           # "(smaller than) it was just before the payment"
        rule('RHS.' + P, 'VALUE'); rule('RHS.' + P, A); rule('RHS.' + P, 'THEN.' + P)
        for w, op in LIKE: rule('QTY.' + P, '%s than RHS.%s' % (w, P), lambda r, op=op: (op, r)); rule('QTY.' + P, 'CMPA VALUE %s than RHS.%s' % (w, P), lambda o, d, n, op=op: by(o, d, op, n)); rule('QTY.' + P, 'VALUE %s than RHS.%s' % (w, P), lambda d, n, op=op: by(None, d, op, n))
        rule('QTY.' + P, 'RHS.' + P, lambda r: ('=', r)); rule('QTY.' + P, 'CMPA RHS.' + P, lambda o, r: (o, r))          # "5 MB" alone is exactly 5 MB
        for (w, op), X in itertools.product((('more', '>'), ('less', '<')), (A, 'THEN.' + P)): rule('QTY.' + P, 'CMPA VALUE %s than %s' % (w, X), lambda o, d, n, op=op: by(o, d, op, n)); rule('QTY.' + P, 'VALUE %s than %s' % (w, X), lambda d, n, op=op: by(None, d, op, n))
        for art in ('a', 'an'): rule('SIZE.' + P, art + ' Amt of QTY.' + P, lambda a, q: ('measure', a, *q))
        rule('THAN.' + P, 'VALUE'); rule('THAN.' + P, NP); rule('THAN.' + P, 'THEN.' + P)
    for N in ('N.sg.mix.' + t, 'N.pl.mix.' + t, *['ONE.%s.%s' % (q, t) for q in ONES]): rule(N, '%s with SIZE.mix.%s' % (N, t), lambda n, m: mod(n, ('rel', m, 'that')))
rule('LONG', 'DUR', lambda d: ('=', ('num', d, 'time'))); rule('LONG', 'CMPA DUR', lambda o, d: (o, ('num', d, 'time')))

for t in TENSE:
    for q in ONES:
        N = 'ONE.%s.%s' % (q, t); rule(N, 'One.' + q, lambda i: ('n', 'person', (), None, i))
        rule(N, '%s RC.sg.mix.%s' % (N, t), mod); rule(N, '%s TP.mix.%s' % (N, t), lambda n, x: mod(n, ('tp', x)))
        rule(N, '%s Prep OB.mix.%s' % (N, t), lambda n, r, o: mod(n, ('pp', r, o)))

for u, be, w in (('sg', 'is', 'who'), ('sg', 'is', 'that'), ('pl', 'are', 'who'), ('pl', 'are', 'that')):          # who someone is doesn't change, so "that is not Ana" goes with the past too
    rule('RC.%s.mix.past' % u, '%s %s not D' % (w, be), lambda d, w=w: ('rel', ('not', ('state', ('same',), d)), w)); rule('RC.%s.mix.past' % u, '%s %s not D or D' % (w, be), lambda d, e, w=w: ('rel', ('not', ('state', ('same',), ('either', d, e))), w))
for u in FIN: rule('RC.%s.mix.now' % u, 'RC.%s.mix.past' % u)       # "every request that failed must be logged"

# ---------------- time
rule('DUR', 'Num Unit', lambda n, u: n * u)
def whole(x):
    if x != int(x): raise Refused('a length of time has to come out as a whole number of ms, or of scenes, steps or days in a story')
    return int(x)
rule('DUR', 'Frac Unit', lambda n, u: whole(n * u))
rule('PLACE', 'the start of', lambda: 'start'); rule('PLACE', 'the end of', lambda: 'end')
for t in TENSE:
    for p in POL:
        P = '%s.%s' % (p, t); NP = 'NP.sg.' + P; TP = 'TP.' + P
        rule('POINT.' + P, NP, lambda n: ('pt', n)); rule('POINT.' + P, 'PLACE ' + NP, lambda e, n: ('edge', e, n)); rule('POINT.' + P, 'Date', lambda d: ('date', *d))
        rule('POINT.' + P, 'the Noun.sg ' + TP, lambda n, x: ('pt', ('described', n, x)))
        rule('PERIOD.' + P, NP, lambda n: ('period', n)); rule('PERIOD.' + P, 'the DUR after POINT.' + P, lambda d, x: ('next', d, x))
        rule('PERIOD.' + P, 'Date', lambda d: ('period', ('date', *d)))
        for w in ('during', 'in', 'on'): rule(TP, w + ' PERIOD.' + P, lambda x, w=w: ('during', x, w))
        rule(TP, 'between Clock and Clock', lambda a, b: ('during', ('period', ('hours', a, b)), 'during')); rule(TP, 'on a Day', lambda d: ('during', ('period', ('days', *d)), 'during'))
        rule(TP, 'outside ' + NP, lambda n: ('outside', n))
        for way in ('after', 'before'):
            rule(TP, 'within DUR %s POINT.%s' % (way, P), lambda d, x, w=way: ('window', 0, d, x, w)); rule(TP, 'at most DUR %s POINT.%s' % (way, P), lambda d, x, w=way: ('window', 0, d, x, w))
            rule(TP, 'at least DUR %s POINT.%s' % (way, P), lambda d, x, w=way: ('window', d, None, x, w)); rule(TP, 'exactly DUR %s POINT.%s' % (way, P), lambda d, x, w=way: ('window', d, d, x, w))
            rule(TP, 'DUR %s POINT.%s' % (way, P), lambda d, x, w=way: ('window', d, d, x, w)); rule(TP, '%s POINT.%s' % (way, P), lambda x, w=way: (w, x))
        rule(TP, 'between POINT.%s and POINT.%s' % (P, P), lambda x, y: ('between', x, y))
        rule(TP, 'from POINT.%s until POINT.%s' % (P, P), lambda x, y: ('throughout', ('from', x, y)))
        rule(TP, 'throughout PERIOD.' + P, lambda x: ('throughout', x)); rule(TP, 'at PLACE ' + NP, lambda e, n: ('at', ('edge', e, n)))
        for w in {'pos': ('some',), 'neg': ('any',), 'mix': ('some', 'any')}[p]: rule(TP, 'at %s moment during PERIOD.%s' % (w, P), lambda x, w=w: ('some', x, w))
        rule(TP, 'now', lambda: ('now',))
        if t == 'now' and p != 'mix':       # "before the thief enters the vault": each time that happens
            C = 'CLT.' + p; rule(TP, C); point = lambda n, v, q={'pos': 'every', 'neg': 'any'}[p]: ('pt', ('clause', q, n, v))
            for u in FIN:
                CL = 'NP.%s.pos.now VP.%s.pos.now' % (u, u)
                for way in ('after', 'before'):
                    rule(C, '%s %s' % (way, CL), lambda n, v, w=way, pt=point: (w, pt(n, v)))
                    for w, lo in (('within', False), ('at most', False), ('exactly', True), ('', True)): rule(C, ('%s DUR %s %s' % (w, way, CL)).strip(), lambda d, n, v, lo=lo, w=way, pt=point: ('window', d if lo else 0, d, pt(n, v), w))
        rule(TP, 'at PLACE', lambda e: ('at', ('edge', e, None)))

# ---------------- what happens or holds
#   ('event', verb, object) ('passive', verb, doer) ('state', pred, object, fixed) ('statepsv', pred, holder) ('occurs', time)
#   and around those: ('tp', vp, time) ('count', vp, c) ('frame', vp, c, time) ('total', vp, c, time) ('each', vp, noun, time) ('pp', vp, prep, thing)
#   ('perf', vp, tense): it has happened by then
#   ('adv', vp, word) ('size', vp, measure) ('and'/'or', vp, vp) ('not', vp)
#   ('nth', vp, k): for the k-th time, or -1 for the last
#   ('measure', amount or None, comparison, ('num', n, unit) or ('amt', amount, thing)): its size is more than ...
rule('NTH', 'for the Ord time', lambda k: k)
for art in ('once', 'twice'): rule('CNT', 'CMP ' + art, lambda c, k={'once': 1, 'twice': 2}[art]: (c, k))
rule('CNT', 'CMP One time', lambda c, k: (c, k)); rule('CNT', 'CMP Many times', lambda c, k: (c, k))
rule('ADV', 'already', lambda: 'already'); rule('ADV', 'then', lambda: 'then'); rule('ADV', 'always', lambda: 'always')
for t in TENSE:                # "(the guard that) opened the most doors", "is the tallest"
    V = 'DOER.' + t; many = ' the most N.pl.mix.' + t; most = lambda p: lambda v, n: ('mostof', (p, v, 'gap'), n, None); rule(V, '%s TP.mix.%s' % (V, t), lambda v, x: ('tp', v, x)); rule(V, BE[t]['sg'] + ' the Most', lambda m: ('bestof', m))
    rule(V, 'Vt.%s%s' % (verb_class('sg', t), many), most('event')); rule(V, 'Vs.%s%s' % (verb_class('sg', t), many), most('state')); rule(V, BE[t]['sg'] + ' Sprep' + many, most('state')); rule(V, '%s Vt.pp%s' % ('had' if t == 'past' else 'has', many), lambda v, n, t=t, f=most('event'): ('perf', f(v, n), t))
# "more doors than the thief (does)": ('compared', what is done, with a gap for the doors, (comparison, how many more), the noun, the other one, is there a 'does'?)
for t in TENSE:
    for p in POL:
        P = '%s.%s' % (p, t); OB = 'OB.' + P; TP = 'TP.' + P
        PR = 'PR.' + P; MORE = 'MANY.' + P
        for u in FIN:
            for end, does in (('', False), (' ' + DO[t][u], True), (' did' if t == 'now' else ' has', True)): rule('OTHER.' + P, 'NP.%s.%s%s' % (u, P, end), lambda x, does=does: (x, does))
        for w, op in (('more', '>'), ('fewer', '<')):
            rule(MORE, '%s N.pl.mix.%s than OTHER.%s' % (w, t, P), lambda n, x, op=op: lambda act: ('compared', act, (op, None), n, *x))
            for k, N in (('One', 'sg'), ('Many', 'pl')):          # "at least 1 more door", "at least 2 more doors"
                H = '%s %s N.%s.mix.%s than OTHER.%s' % (k, w, N, t, P); f = lambda o, k, n, x, op=op: lambda act: ('compared', act, by(o, ('num', k, None), op, None), n, *x); rule(MORE, H, lambda *a, f=f: f(None, *a)); rule(MORE, 'CMP ' + H, f)
        rule(MORE, 'the most N.pl.mix.' + t, lambda n: lambda act: ('mostof', act, n, None))
        for op in ('and', 'or'): rule('BOTH.' + P, 'VP.pr.%s %s VP.pr.%s' % (P, op, P), lambda x, y, op=op: (op, x, y))
        rule(PR, 'Adj', lambda a: ('state', a, None)); rule(PR, 'Sprep ' + OB, lambda s, o: ('state', s, o))
        for art in ('a', 'an'): rule(PR, art + ' Noun.sg', lambda n: ('state', ('isa', n[0]), None))
        rule(PR, 'QTY.' + P, lambda q: ('measure', None, *q)); rule(PR, 'More than THAN.' + P, lambda m, n: than(*m, n))
        rule(PR, 'More now than THEN.' + P, lambda m, n: ('tp', than(*m, n), ('now',)))
        for w, op in LIKE: rule(PR, '%s now than RHS.%s' % (w, P), lambda n, op=op: ('tp', ('measure', None, op, n), ('now',))); rule(PR, 'CMPA VALUE %s now than RHS.%s' % (w, P), lambda o, d, n, op=op: ('tp', ('measure', None, *by(o, d, op, n)), ('now',)))
        for be, u in (('was', 'sg'), ('were', 'pl')):
            rule('THEN.' + P, 'NP.%s.%s %s TA.%s' % (u, P, be, P), lambda n, x: ('was', n, x))          # "richer than the thief was just before the payment"
        for X in ('NP.sg.' + P, 'THEN.' + P): rule(PR, 'CMPA VALUE More than ' + X, lambda o, d, m, n: farther(m[0], o, d, m[1], n)); rule(PR, 'VALUE More than ' + X, lambda d, m, n: farther(m[0], None, d, m[1], n))
        rule(PR, 'Sprep ' + MORE, lambda s, m: m(('state', s, 'gap')))
        rule(PR, 'TOP.' + P, lambda n: ('best', n[1][1][1], n[2])); rule(PR, 'the Most', lambda m: ('bestof', m))          # "is the tallest guard"
        rule(PR, 'D', lambda d: ('state', ('same',), d)); rule(PR, 'D or D', lambda d, e: ('state', ('same',), ('either', d, e)))         # "that is not Ana"
        rule('GAP.pr.' + P, 'Sprep', lambda s: ('state', s, 'gap')); rule('GAP.pr.' + P, 'ADV Sprep', lambda a, s: ('adv', ('state', s, 'gap'), a))
        rule(PR, 'Vt.bare', lambda v: ('passive', v, None)); rule(PR, 'Vt.pp by ' + OB, lambda v, o: ('passive', v, o))
        for op in ('and', 'or'): rule(PR, 'Vt.pp %s Vt.pp by %s' % (op, OB), lambda v, w, o, op=op: ('shared', op, ('passive', v, 'gap'), ('passive', w, 'gap'), o))
        rule(PR, 'Vs.pp by ' + OB, lambda v, o: ('statepsv', v, o)); rule(PR, TP, lambda x: ('occurs', x, 'be'))
        D = 'DONE.' + P; G = 'DGAP.' + P        # what follows "has": "opened the door", and with a gap "the door that Ana has opened"
        rule(D, 'Vt.pp MANY.' + P, lambda v, m: m(('event', v, 'gap'))); rule(D, 'Vt.pp ' + OB, lambda v, o: ('event', v, o)); rule(D, 'Vi.pp', lambda v: ('event', v, None)); rule(D, 'been Vt.bare', lambda v: ('passive', v, None)); rule(D, 'been Vt.pp by ' + OB, lambda v, o: ('passive', v, o))
        for op in ('and', 'or'): rule(D, 'Vt.pp %s Vt.pp %s' % (op, OB), lambda v, w, o, op=op: ('shared', op, ('event', v, 'gap'), ('event', w, 'gap'), o)); rule(D, '%s %s %s' % (D, op, D), lambda x, y, op=op: (op, x, y))
        rule(G, 'Vt.pp', lambda v: ('event', v, 'gap')); rule(G, D + ' Prep', lambda v, r: ('pp', v, r, 'gap'))
        for S in (D, G): rule(S, '%s %s' % (S, TP), lambda v, x: ('tp', v, x)); rule(S, S + ' CNT', lambda v, k: ('count', v, k)); rule(S, '%s Prep %s' % (S, OB), lambda v, r, o: ('pp', v, r, o)); rule(S, '%s with SIZE.%s' % (S, P), lambda v, m: ('size', v, m))
        for f in FORMS if t == 'now' else FORMS[1:]:       # only 'must' and 'may' take the base form
            V = 'VP.%s.%s' % (f, P); G = 'GAP.%s.%s' % (f, P); c = verb_class(f, t)
            if f != 'pr':
                rule(V, 'Vt.%s %s' % (c, MORE), lambda v, m: m(('event', v, 'gap'))); rule(V, 'Vs.%s %s' % (c, MORE), lambda v, m: m(('state', v, 'gap'))); rule(V, 'ADV Vs.%s %s' % (c, MORE), lambda a, v, m: ('adv', m(('state', v, 'gap')), a))
                rule(V, 'Vt.%s %s' % (c, OB), lambda v, o: ('event', v, o)); rule(V, 'Vi.' + c, lambda v: ('event', v, None))
                for op in ('and', 'or'): rule(V, 'Vt.%s %s Vt.%s %s' % (c, op, c, OB), lambda v, w, o, op=op: ('shared', op, ('event', v, 'gap'), ('event', w, 'gap'), o))
                rule(V, 'Vs.%s %s' % (c, OB), lambda v, o: ('state', v, o)); rule(V, 'ADV Vs.%s %s' % (c, OB), lambda a, v, o: ('adv', ('state', v, o), a))
                for a, adv in (('', lambda v, k: ('state', v, k)), ('ADV ', lambda a, v, k: ('adv', ('state', v, k), a))):         # "knows who opened the vault"
                    rule(V, a + 'Vk.%s KNOWN.%s' % (c, p), adv)
                rule(V, 'Vb.%s that BELIEF.%s' % (c, P), lambda v, b: ('state', v, b)); rule(V, 'ADV Vb.%s that BELIEF.%s' % (c, P), lambda a, v, b: ('adv', ('state', v, b), a))
                for a, adv in (('', lambda v: v), ('ADV ', lambda a, v: ('adv', v, a))):            # "must then have a balance of 5 euros"
                    rule(V, a + 'MEAS.%s.%s' % (c, P), adv)
                M = 'MEAS.%s.%s' % (c, P); rule(M, 'Vm.%s QTY.%s' % (c, P), lambda a, q: ('measure', a, *q)); rule(M, '%s SIZE.%s' % (HAVE[c], P)); rule(V, 'Last.%s LONG' % c, lambda a, q: ('measure', a, *q))
                for w, op in (('more', '>'), ('less', '<')): rule(M, 'Vm.%s %s than %s' % (c, w, 'NP.sg.' + P), lambda a, n, op=op: than(a, op, n)); rule(M, 'Vm.%s CMPA VALUE %s than NP.sg.%s' % (c, w, P), lambda a, o, d, n, op=op: farther(a, o, d, op, n)); rule(M, 'Vm.%s VALUE %s than NP.sg.%s' % (c, w, P), lambda a, d, n, op=op: farther(a, None, d, op, n))
                rule(V, 'Occur.%s %s' % (c, TP), lambda w, x: ('occurs', x, w))
                rule(G, 'Vt.' + c, lambda v: ('event', v, 'gap')); rule(G, 'Vs.' + c, lambda v: ('state', v, 'gap')); rule(G, 'ADV Vs.' + c, lambda a, v: ('adv', ('state', v, 'gap'), a))
                rule(G, V + ' Prep', lambda v, r: ('pp', v, r, 'gap'))
            if f in ('base', *FIN):
                have = HAVE[verb_class(f, t)]
                for S, D in ((V, 'DONE.' + P), (G, 'DGAP.' + P)):
                    rule(S, '%s %s' % (have, D), lambda v, t=t: ('perf', v, t)); rule(S, have + ' already ' + D, lambda v, t=t: ('adv', ('perf', v, t), 'already'))
                    if f == 'base': rule(S, 'ADV have ' + D, lambda a, v, t=t: ('adv', ('perf', v, t), a))
                if t == 'past':         # "already opened the door": has opened it by then
                    rule(V, 'already Vt.past ' + OB, lambda v, o: ('adv', ('perf', ('event', v, o), 'past'), 'already')); rule(V, 'already Vi.past', lambda v: ('adv', ('perf', ('event', v, None), 'past'), 'already')); rule(G, 'already Vt.past', lambda v: ('adv', ('perf', ('event', v, 'gap'), 'past'), 'already'))
            be = 'be' if f == 'base' else BE[t].get(f, '') if f in FIN else '' if f == 'pr' else None
            if be is not None:
                rule(V, ('%s %s' % (be, PR)).strip()); rule(V, ('%s ADV %s' % (be, PR)).strip(), lambda a, v: ('adv', v, a))
                if f != 'pr':       # "must be answered or logged"
                    rule(V, '%s BOTH.%s' % (be, P))
                if f == 'base': rule(V, 'ADV be ' + PR, lambda a, v: ('adv', v, a))
            for S in (V, G):
                rule(S, '%s %s' % (S, TP), lambda v, x: ('tp', v, x)); rule(S, S + ' CNT', lambda v, k: ('count', v, k)); rule(S, S + ' NTH', lambda v, k: ('nth', v, k)); rule(S, '%s FRAME.%s' % (S, P), lambda v, k: ('frame', v, *k))
                rule(S, '%s %s CNT' % (S, TP), lambda v, x, k: ('total', v, k, x))
                for w, way in (('in total', 'total'), ('without a break', 'longest'), ('', None)):          # "awake for at least 2 h in total"
                    rule(S, '%s for CMPA DUR %s' % (S, w), lambda v, o, d, way=way: ('goes on', v, way, o, d)); rule(S, '%s for DUR %s' % (S, w), lambda v, d, way=way: ('goes on', v, way, None, d))
                rule(S, '%s Prep %s' % (S, OB), lambda v, r, o: ('pp', v, r, o)); rule(S, '%s with SIZE.%s' % (S, P), lambda v, m: ('size', v, m))
                rule(S, '%s CNT in total , %s' % (S, TP), lambda v, k, x: ('total', v, k, x)); rule(S, S + ' , CNT in that period', lambda v, k: ('period', v, k))
                rule(S, '%s , each Noun.sg %s' % (S, TP), lambda v, n, x: ('each', v, n[0], x))
                rule(S, '%s CNT in total , each Noun.sg %s' % (S, TP), lambda v, k, n, x: ('each', ('total', v, k, None), n[0], x))
            rule(V, '%s and %s' % (V, V), lambda x, y: ('and', x, y)); rule(V, '%s or %s' % (V, V), lambda x, y: ('or', x, y))
        rule('FRAME.' + P, 'CNT ' + TP, lambda k, x: (k, x))
    for u in FIN:
        have = HAVE[verb_class(u, t)]; rule('NOT.%s.%s' % (u, t), '%s not DONE.neg.%s' % (have, t), lambda v, t=t: ('not', ('perf', v, t)))
        rule('NOT.%s.%s' % (u, t), '%s not VP.do.neg.%s' % (DO[t][u], t), lambda v: ('not', v)); rule('NOT.%s.%s' % (u, t), '%s not VP.pr.neg.%s' % (BE[t][u], t), lambda v: ('not', v))
# what someone can know of what happened
for p in POL:
    rule('KNOWN.' + p, 'who VP.sg.mix.past', lambda v, p=p: ('knownwho', v, p))
    for u in FIN: rule('KNOWN.' + p, 'that NP.%s.%s.past VP.%s.%s.past' % (u, p, u, p), lambda n, v: ('knownthat', n, v))
# what someone believes: one plain fact, or one about each or one of several things
for S, D, DS, tag in (*[('BELIEF.%s.%s' % (p, t), 'NP.sg.%s.%s' % (p, t), 'NP.pl.%s.%s' % (p, t), ('that',)) for p in POL for t in TENSE], ('FACT', 'WHO', 'WHOS', ()), ('TOLD', 'WHICH', None, ('that',))):         # FACT: the same, as a line of a story or the word list, where each side can be a list. TOLD: what is believed there
    for (no, yes), t in itertools.product((('', True), ('not ', False)), TENSE if S.endswith('past') else ('now',)):         # "knew that the door was locked": at that moment
        end = lambda x, p, y=None, tag=tag, yes=yes: (*tag, x, p, y, yes)
        for X, u in ((D, 'sg'), (DS, 'pl')) if DS else ((D, 'sg'),):
            be = BE[t][u]; does = no and DO[t][u] + ' not '; c = 'base' if no else verb_class(u, t)
            rule(S, '%s %s %sAdj' % (X, be, no), end); rule(S, '%s %sVb.%s that %s' % (X, does, c, S if tag else 'TOLD'), end)
            for Y in (D, DS) if DS else (D,): rule(S, '%s %s %sSprep %s' % (X, be, no, Y), end); rule(S, '%s %sVs.%s %s' % (X, does, c, Y), end)

def given(x, a, n): return ('amount', x, a, n)          # "Ana has a height of 170 cm": in START, and refused elsewhere
for D, have, c in (('WHO', 'has', 's'), ('WHOS', 'have', 'base')):
    for art in ('a', 'an'): rule('FACT', '%s %s %s Amt of VALUE' % (D, have, art), given)
    rule('FACT', 'the Amt of %s is VALUE' % D, lambda a, x, n: given(x, a, n)); rule('FACT', '%s Vm.%s VALUE' % (D, c), given)
rule('FACT', "D 's Amt is VALUE", given)
for w in ('by', 'to'):          # what an event does: "raises the balance of the payee by the size of the payment"
    rule('CHANGE', 'the Amt of WHO %s VALUE' % w, lambda a, x, n, w=w: (a, x, w, n)); rule('CHANGE', 'the Amt of WHO %s the Amt of WHO' % w, lambda a, x, b, y, w=w: (a, x, w, ('amt', b, y)))

# ---------------- rules: what must be so
for t in TENSE: rule('CLAIM', 'BODY.%s .' % t)
rule('BODY.now', 'RULE'); rule('BODY.past', 'REPORT.past'); rule('BODY.now', 'REPORT.now', lambda s: ('present', s))
for S in ('RULE', 'REPORT.past', 'REPORT.now'):
    t = 'past' if S.endswith('past') else 'now'; P = 'pos.' + t; Q = ('mix' if S == 'RULE' else 'pos') + '.' + t
    rule(S, 'S.' + S); rule(S, '%s , and %s' % (S, S), lambda x, y: ('all', x, y)); rule(S, '%s and %s' % (S, S), lambda x, y: ('all', x, y))
    rule(S, '%s , or %s' % (S, S), lambda x, y: ('one', x, y)); rule(S, '%s or %s' % (S, S), lambda x, y: ('one', x, y))         # at least one of them
    rule(S, 'FRONT.%s , %s' % (t, S), lambda f, s: ('front', f, s))
    for art in ('a', 'an'):
        rule(S, 'there is %s N.sg.mix.%s during which %s' % (art, t, S), lambda n, s: ('therewhich', n, s)); rule(S, 'there is %s N.sg.mix.%s such that %s' % (art, t, S), lambda n, s: ('theresuch', n, s))
    if S == 'REPORT.now': continue
    for u in FIN:
        rule('FRONT.' + t, 'when NP.%s.%s VP.%s.%s' % (u, P, u, P), lambda n, v: ('when', n, v)); rule('FRONT.' + t, 'if NP.%s.%s VP.%s.%s' % (u, P, u, P), lambda n, v: ('if', n, v))
        rule('FRONT.' + t, 'if NP.%s.%s NOT.%s.%s' % (u, P, u, t), lambda n, v: ('if', n, v)); rule('FRONT.' + t, 'while NP.%s.%s VP.%s.%s' % (u, P, u, P), lambda n, v: ('while', n, v))
        rule('FRONT.' + t, 'while NP.%s.%s NOT.%s.%s' % (u, P, u, t), lambda n, v: ('while', n, v))
    if S == 'RULE': rule('FRONT.now', 'CLT.pos', lambda x: ('tp', x))
    rule('FRONT.' + t, 'TP.' + Q, lambda x: ('tp', x)); rule('FRONT.' + t, 'at every moment', lambda: ('moment',)); rule('FRONT.' + t, 'at any moment', lambda: ('moment',))
    for w in ('start', 'end'): rule('FRONT.' + t, 'when %s %s' % ('NP.sg.' + P, {'now': w + 's', 'past': w + 'ed'}[t]), lambda n, w=w: ('edge', w, n))
    rule('FRONT.' + t, 'for every N.sg.mix.' + t, lambda n: ('for', n))
for u in FIN:
    rule('S.RULE', 'NP.%s.pos.now must VP.base.pos.now' % u, lambda s, v: ('must', s, v, False)); rule('S.RULE', 'NP.%s.pos.now must each VP.base.pos.now' % u, lambda s, v: ('must', s, v, True))
    rule('S.RULE', 'NP.%s.pos.now must not VP.base.neg.now' % u, lambda s, v: ('mustnot', s, v)); rule('S.RULE', 'NP.%s.pos.now must never VP.base.neg.now' % u, lambda s, v: ('mustnot', s, v, 'never'))
    rule('S.RULE', 'there must be NP.%s.pos.now' % u, lambda n: ('there', n))
    rule('S.RULE', 'there must always be NP.%s.pos.now' % u, lambda n: ('front', ('moment',), ('there', n))); rule('S.RULE', 'there must be NP.%s.pos.now TP.pos.now' % u, lambda n, x: ('therewhen', x, ('there', n)))
    rule('S.RULE', 'only NP.%s.pos.now may VP.base.mix.now' % u, lambda n, v: ('only', n, v))
for n in ('no N.sg.mix.now', 'ONE.no.now'): rule('S.RULE', n + ' may VP.base.neg.now', lambda n, v: ('must', ('np', 'no', n), v, False))
for w, o in (('at most', '<='), ('less than', '<'), ('no more than', '<=')):
    for all_ in ('', 'all '): rule('S.RULE', '%s Dec %% of %sN.pl.mix.now may VP.base.neg.now' % (w, all_), lambda k, n, v, o=o: ('must', share(o, k, n), v, False))
rule('S.RULE', 'there must not be OB.neg.now', lambda n: ('not', ('there', n))); rule('S.RULE', 'there must never be OB.neg.now', lambda n: ('front', ('moment',), ('not', ('there', n)))); rule('S.RULE', 'there must not be OB.neg.now TP.neg.now', lambda n, x: ('therewhen', x, ('not', ('there', n))))
rule('SUMMED', 'AMT.pos.now and AMT.pos.now', lambda a, b: ('sum', a, b, 1)); rule('SUMMED', 'AMT.pos.now , SUMMED', lambda a, b: ('sum', a, b, 1))          # "the height of Ana and the height of the thief must together be ..."
rule('S.RULE', 'SUMMED must together be QTY.pos.now', lambda a, q: ('must', a, ('measure', None, *q), False)); rule('S.RULE', 'SUMMED must together be QTY.pos.now TP.pos.now', lambda a, q, x: ('must', a, ('tp', ('measure', None, *q), x), False))
rule('S.RULE', 'SUMMED must not together be QTY.neg.now', lambda a, q: ('mustnot', a, ('measure', None, *q))); rule('S.RULE', 'SUMMED must not together be QTY.neg.now TP.neg.now', lambda a, q, x: ('mustnot', a, ('tp', ('measure', None, *q), x)))
for w in ('together %s', '%s together'):
    for adv in ('always', 'already', 'then'): rule('S.RULE', 'SUMMED must %s be QTY.pos.now' % w % adv, lambda a, q, adv=adv: ('must', a, ('adv', ('measure', None, *q), adv), False))
    rule('S.RULE', 'SUMMED must %s be QTY.neg.now' % w % 'never', lambda a, q: ('mustnot', a, ('measure', None, *q), 'never'))
rule('MUST', 'must VP.base.pos.now', lambda v: (('must', v),)); rule('MUST', 'must not VP.base.neg.now', lambda v: (('mustnot', v),)); rule('MUST', 'must never VP.base.neg.now', lambda v: (('mustnot', v, 'never'),))
rule('MUSTS', 'MUST and MUST', lambda x, y: x + y); rule('MUSTS', 'MUST and MUSTS', lambda x, y: x + y)
for u in FIN:
    rule('S.RULE', 'NP.%s.pos.now MUSTS' % u, lambda s, ps: ('musts', s, ps)); rule('S.RULE', 'NP.%s.pos.now MUSTS TP.pos.now' % u, lambda s, ps, x: ('musts', s, tuple((p[0], ('tp', p[1], x), *p[2:]) for p in ps), x))       # the time goes with all of them
# "unless": the rule is lifted when this is so
for u in FIN: rule('COND', 'NP.%s.pos.now VP.%s.pos.now' % (u, u), lambda n, v: ('cond', n, v)); rule('COND', 'NP.%s.pos.now NOT.%s.now' % (u, u), lambda n, v: ('cond', n, v))
for op in ('and', 'or'): rule('COND', 'COND %s COND' % op, lambda x, y, op=op: (op, x, y))
rule('RULE', 'RULE unless COND', lambda s, x: ('unless', s, x)); rule('RULE', 'RULE , unless COND', lambda s, x: ('unless', s, x)); rule('RULE', 'unless COND , RULE', lambda x, s: ('unless', s, x, 'front'))
for two in ('2', 'two'): rule('S.RULE', 'every %s Noun.pl Of the same Noun.sg must be at least DUR apart' % two, lambda n, r, m, d: ('apart', n[0], r, m[0], d)); rule('S.RULE', 'every %s Noun.pl By the same Noun.sg must be at least DUR apart' % two, lambda n, r, m, d: ('apart', n[0], r, m[0], d))

# ---------------- reports: what was so
for t in TENSE:
    for u in FIN:
        S = 'S.REPORT.' + t
        rule(S, 'NP.%s.pos.%s VP.%s.pos.%s' % (u, t, u, t), lambda s, v: ('did', s, v, False)); rule(S, 'NP.%s.pos.%s NOT.%s.%s' % (u, t, u, t), lambda s, v: ('didnot', s, v[1]))
        if u == 'sg': rule(S, 'no N.sg.mix.%s VP.sg.neg.%s' % (t, t), lambda n, v: ('did', ('np', 'no', n), v, False))
        rule(S, 'NP.%s.pos.%s each VP.%s.pos.%s' % (u, t, u, t), lambda s, v: ('did', s, v, True))
        rule(S, 'there %s NP.%s.pos.%s' % (BE[t][u], u, t), lambda n: ('there', n, 'so'))
        rule(S, 'there %s always NP.%s.pos.%s' % (BE[t][u], u, t), lambda n: ('front', ('moment',), ('there', n, 'so'))); rule(S, 'there %s NP.%s.pos.%s TP.pos.%s' % (BE[t][u], u, t, t), lambda n, x: ('therewhen', x, ('there', n, 'so')))
        if t == 'past': rule(S, 'there %s not OB.neg.past' % BE[t][u], lambda n: ('not', ('there', n))); rule(S, 'there %s never OB.neg.past' % BE[t][u], lambda n: ('front', ('moment',), ('not', ('there', n)))); rule(S, 'there %s not OB.neg.past TP.neg.past' % BE[t][u], lambda n, x: ('therewhen', x, ('not', ('there', n))))

# ---------------- questions
rule('QUESTION', 'Q ?')
for w, t in (('is', 'now'), ('was', 'past')):
    for f in ('average', 'total'):
        for all_ in ('', 'all '):
            for tp in ('', ' TP.mix.' + t): rule('Q', 'what %s the %s Amt of %sN.pl.mix.%s%s' % (w, f, all_, t, tp), lambda a, n, *x, f=f: ('askamount', ('agg', f, a, n, 'ask'), *x))
for t in TENSE:
    P = 'mix.' + t
    for u in FIN:
        W = 'WH.%s.%s' % (u, t)
        rule(W, 'Which N.%s.mix.%s' % (u, t), lambda _, n: ('which', n))
        rule('Q', '%s VP.%s.%s' % (W, u, P), lambda w, v: ('askwho', w, v)); rule('Q', '%s NOT.%s.%s' % (W, u, t), lambda w, v: ('askwho', w, v))
        for s in FIN:
            rule('Q', '%s %s NP.%s.%s GAP.do.%s' % (W, DO[t][s], s, P, P), lambda w, s, v: ('askwhom', w, s, v)); rule('Q', '%s %s NP.%s.%s not GAP.do.neg.%s' % (W, DO[t][s], s, P, t), lambda w, s, v: ('askwhom', w, s, ('not', v)))
            have = HAVE[verb_class(s, t)]; rule('Q', '%s %s NP.%s.%s DGAP.%s' % (W, have, s, P, P), lambda w, s, v, t=t: ('askwhom', w, s, ('perf', v, t))); rule('Q', '%s %s NP.%s.%s DGAP.%s TP.%s' % (W, have, s, P, P, P), lambda w, s, v, x, t=t: ('askwhom', w, s, ('tp', ('perf', v, t), x)))
            rule('Q', '%s %s NP.%s.%s GAP.pr.%s' % (W, BE[t][s], s, P, P), lambda w, s, v: ('askwhom', w, s, v)); rule('Q', '%s %s NP.%s.%s not GAP.pr.neg.%s' % (W, BE[t][s], s, P, t), lambda w, s, v: ('askwhom', w, s, ('not', v)))      # "which room is Ana in now"
        have = HAVE[verb_class(u, t)]
        for a in ('', 'already '): rule('Q', '%s NP.%s.%s %sDONE.%s' % (have, u, P, a, P), lambda s, v, t=t: ('ask', s, ('perf', v, t))); rule('Q', '%s NP.%s.%s %sDONE.%s TP.%s' % (have, u, P, a, P, P), lambda s, v, x, t=t: ('ask', s, ('tp', ('perf', v, t), x)))
        rule('Q', '%s NP.%s.%s VP.do.%s' % (DO[t][u], u, P, P), lambda s, v: ('ask', s, v)); rule('Q', '%s NP.%s.%s VP.pr.%s' % (BE[t][u], u, P, P), lambda s, v: ('ask', s, v))
        rule('Q', 'when %s NP.%s.%s VP.do.%s' % (DO[t][u], u, P, P), lambda s, v: ('askwhen', s, v)); rule('Q', 'when %s NP.%s.%s VP.pr.%s' % (BE[t][u], u, P, P), lambda s, v: ('askwhen', s, v))
    for n in TENSE:             # "what is the size of the first request that failed?"
        NP = 'NP.sg.pos.' + n; rule('Q', 'what %s the Amt of %s' % (BE[t]['sg'], NP), lambda a, d: ('askamount', ('amt', a, d))); rule('Q', 'what %s the Amt of %s TP.%s' % (BE[t]['sg'], NP, P), lambda a, d, x: ('askamount', ('amt', a, d), x))
        rule('Q', 'how long %s %s Last.base' % (DO[t]['sg'], NP), lambda d, a: ('askamount', ('amt', a, d))); rule('Q', 'how long %s %s' % (BE[t]['sg'], NP), lambda d: ('askamount', ('amt', 'lasts', d)))
    for u, s in itertools.product(FIN, FIN):        # "how much taller is Ana than the thief?"
        for w, m in (('More', ()), *((w, ((None, op),)) for w, op in LIKE)):
            H = 'how much %s %s NP.%s.pos.%s ' % (w, BE[t][u], u, t); n_ = lambda f, m=m: lambda *a: f(*m, *asked(a))
            rule('Q', H + 'than NP.%s.pos.%s' % (s, t), n_(lambda m, x, y: ('askmore', m, x, y))); rule('Q', H + 'than NP.%s.pos.%s TP.%s' % (s, t, P), n_(lambda m, x, y, p: ('askmore', m, x, y, p)))
            if u == s: rule('Q', H + 'TA.pos.%s than TA.pos.%s' % (t, t), n_(lambda m, x, p, q: ('askmore', m, ('amtat', ('amt', m[0], x), p), ('amtat', ('amt', m[0], x), q))))
    rule('Q', 'what %s COMB.%s' % (BE[t]['sg'], P), lambda a: ('askamount', asked(a))); rule('Q', 'what %s COMB.%s TP.%s' % (BE[t]['sg'], P, P), lambda a, x: ('askamount', asked(a), x))
    rule('Q', "what %s D 's Amt" % BE[t]['sg'], lambda d, a: ('askamount', ('amt', a, d))); rule('Q', "what %s D 's Amt TP.%s" % (BE[t]['sg'], P), lambda d, a, x: ('askamount', ('amt', a, d), x))
    rule('WH.sg.' + t, 'who', lambda: ('which', ('n', 'person', (), None, 0))); rule('WH.sg.' + t, 'what', lambda: ('which', ('n', 'thing', (), None, 0)))
    rule('WH.pl.' + t, 'how many N.pl.mix.' + t, lambda n: ('howmany', n))
    for all_ in ('', 'all '): rule('WH.pl.' + t, 'what percentage of ' + all_ + 'N.pl.mix.' + t, lambda n: ('share', n))
    s = 'each N.sg.mix.' + t            # "how many doors did each guard open?", "how many guards are in each room now?"
    H = 'how many N.pl.mix.%s ' % t; one = lambda n, m, v: ('askeach', n, m, 'whom', v); who = lambda make: lambda n, v, m, *x: ('askeach', n, m, 'who', ('tp', make(v), *x) if x else make(v))
    rule('Q', H + '%s %s GAP.do.%s' % (DO[t]['sg'], s, P), one); rule('Q', H + '%s %s GAP.pr.%s' % (BE[t]['sg'], s, P), one)
    for X, make in (('Vt.%s ' % verb_class('pl', t), lambda v: ('event', v, 'gap')), ('Vs.%s ' % verb_class('pl', t), lambda v: ('state', v, 'gap')), (BE[t]['pl'] + ' Sprep ', lambda v: ('state', v, 'gap'))): rule('Q', H + X + s, who(make)); rule('Q', H + X + s + ' TP.' + P, who(make))
    for u in FIN: rule('Q', 'how long %s NP.%s.%s VP.do.%s' % (DO[t][u], u, P, P), lambda s, v: ('asklong', s, v)); rule('Q', 'how long %s NP.%s.%s VP.pr.%s' % (BE[t][u], u, P, P), lambda s, v: ('asklong', s, v))

# ---------------- lines of a story: one thing that happens, or one plain fact
LISTS = {'DS': 'D', 'WHOS': 'WHO'}         # "Ana, the thief and the baker": in START and in a scene, each of them. Chart.many() reads them, so a long list isn't a deep tree
for D, c in (('D', 's'), ('EV', 's'), ('DS', 'base')):
    for O in ('D', 'EV', 'DS'): rule('LINE', '%s Vt.%s %s PPS' % (D, c, O), lambda s, v, o, x: ('happens', s, v, o, x)); rule('LINE', '%s Vt.%s %s' % (D, c, O), lambda s, v, o: ('happens', s, v, o, ()))
    rule('LINE', '%s Vi.%s PPS' % (D, c), lambda s, v, x: ('happens', s, v, None, x)); rule('LINE', '%s Vi.%s' % (D, c), lambda s, v: ('happens', s, v, None, ()))
for O in ('D', 'EV', 'DS'): rule('PPS', 'Prep ' + O, lambda p, d: ((p, d),)); rule('PPS', 'PPS Prep ' + O, lambda x, p, d: x + ((p, d),))         # a list after an event's verb is read only to say why not
for art in ('a', 'an'): rule('PPS', 'with %s Amt of VALUE' % art, lambda a, n: ((('amt', a), n),)); rule('PPS', 'PPS with %s Amt of VALUE' % art, lambda x, a, n: x + ((('amt', a), n),))
rule('LINE', 'FACT', lambda f: ('fact', f))
# "the opening of the vault by the thief", "the last opening": something that happened earlier in the story
rule('ROLES', 'ROLES ROLES1', lambda x, y: x + y); rule('ROLES', 'ROLES1')
for prep in ('Prep', 'Of', 'By'): rule('ROLES1', prep + ' D', lambda p, d: ((p, d),))
for left, k in (('the', lambda *a: (None, *a)), ('the Ord', lambda *a: a)): rule('EV', left + ' Noun.sg', lambda *a, k=k: ('past', *k(*a), ())); rule('EV', left + ' Noun.sg ROLES', lambda *a, k=k: ('past', *k(*a)))
for W in ('WHO', 'WHICH'): rule(W, 'D'); rule(W, 'the Role', lambda r: ('ref', r, 0))
rule('WHO', 'EV'); rule('WHICH', 'every Noun.sg', lambda n: ('every', n[0]))
for q in ('every', 'any', 'no'): rule('WHO', q + ' Noun.sg', lambda n, q=q: (q, n[0]))
