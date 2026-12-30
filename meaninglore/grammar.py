"""The loose grammar. It is meant to find every way to group a sentence, not only the intended one; types and checks come later.

A rule is (left side, right side, action). On the right side, lower-case items are the words themselves and the rest are symbols.
Words aren't passed to the action. Symbols carry features after dots:
  verb form   base ("must be"), do ("did answer"), sg, pl, pr (what follows "is not")
  polarity    pos, neg (under "not": "any" and no other quantifier), mix (inside a description under "not": both)
  tense       now, past
Actions build a syntax tree out of tuples, described where meaning.py reads them."""
RULES = []
def rule(left, right, action=lambda *a: a[0] if a else None): RULES.append((left, tuple(right.split()), action))
FIN = ('sg', 'pl'); FORMS = ('base', 'do', 'sg', 'pl', 'pr'); POL = ('pos', 'neg', 'mix'); TENSE = ('now', 'past')
DO = {'now': {'sg': 'does', 'pl': 'do'}, 'past': {'sg': 'did', 'pl': 'did'}}
BE = {'now': {'sg': 'is', 'pl': 'are'}, 'past': {'sg': 'was', 'pl': 'were'}}
def verb_class(f, t): return 'base' if f in ('base', 'do') or f == 'pl' and t == 'now' else 's' if t == 'now' else 'past'
def mod(n, m): return ('n', n[1], n[2] + (m,), n[3], n[4])

# ---------------- things
rule('D', 'the Noun.sg', lambda n: ('ref', *n)); rule('D', 'Name', lambda n: ('name', *n)); rule('D', 'Label', lambda l: ('lab', l)); rule('D', 'It')
rule('D', 'the Role of D', lambda r, d: ('of', r, d)); rule('D', 'the Noun.sg of D', lambda n, d: ('of', n[0], d))
rule('D', "D 's Role", lambda d, r: ('of', r, d)); rule('D', "D 's Noun.sg", lambda d, n: ('of', n[0], d))
rule('D', 'Its Role', lambda i, r: ('of', r, i)); rule('D', 'Its Noun.sg', lambda i, n: ('of', n[0], i))
ONES = {'every': ('everyone', 'everybody'), 'a': ('someone', 'somebody'), 'any': ('anyone', 'anybody'), 'no': ('nobody',)}      # said of the kind 'person'
rule('CMP', 'exactly', lambda: '='); rule('CMP', 'at least', lambda: '>='); rule('CMP', 'at most', lambda: '<='); rule('CMP', 'more than', lambda: '>'); rule('CMP', 'fewer than', lambda: '<')
for t in TENSE:
    for p in POL:
        P = '%s.%s' % (p, t); inner = 'mix'; I = '%s.%s' % (inner, t)
        for u in FIN:
            rule('NP.%s.%s' % (u, P), 'QP.%s.%s' % (u, P))
        rule('NP.sg.' + P, 'D')
        a, b = ('sg', 'pl') if p == 'pos' else ('sg', 'sg')
        if p != 'neg':
            rule('NP.sg.' + P, 'every N.sg.' + I, lambda n: ('np', 'every', n))
            for art in ('a', 'an'): rule('NP.sg.' + P, art + ' N.sg.' + I, lambda n: ('np', 'a', n))
            rule('NP.sg.' + P, 'no N.sg.' + I, lambda n: ('np', 'no', n))
            rule('NP.sg.' + P, 'CMP One N.sg.' + I, lambda c, k, n: ('np', (c, k), n)); rule('NP.pl.' + P, 'CMP Many N.pl.' + I, lambda c, k, n: ('np', (c, k), n))
            for w in ('NP.sg.', 'NP.pl.'):
                rule('NP.pl.' + P, 'NP.sg.%s and %s%s' % (P, w, P), lambda x, y: ('both', x, y))
                rule(w + P, 'NP.sg.%s or %s%s' % (P, w, P), lambda x, y: ('either', x, y))
        else:
            rule('NP.sg.' + P, 'NP.sg.%s or NP.sg.%s' % (P, P), lambda x, y: ('either', x, y)); rule('NP.pl.' + P, 'NP.sg.%s and NP.sg.%s' % (P, P), lambda x, y: ('both', x, y))
        # Refused wordings are still readings: "must not log any request during a maintenance" mustn't quietly become "[any request during a maintenance]"
        if p == 'neg':
            for w, q in (('every', 'every'), ('a', 'a'), ('an', 'a'), ('no', 'no')): rule('NP.sg.' + P, w + ' N.sg.' + I, lambda n, q=q: ('np', q, n, 'neg'))
            rule('NP.sg.' + P, 'CMP One N.sg.' + I, lambda c, k, n: ('np', (c, k), n, 'neg')); rule('NP.pl.' + P, 'CMP Many N.pl.' + I, lambda c, k, n: ('np', (c, k), n, 'neg') if c != '>' else ('np', (c, k), n))
        if p == 'pos': rule('NP.sg.' + P, 'any N.sg.' + I, lambda n: ('np', 'any', n, 'pos')); rule('NP.pl.' + P, 'any N.pl.' + I, lambda n: ('np', 'any', n, 'pos'))
        if p != 'pos':
            rule('NP.sg.' + P, 'any N.sg.' + I, lambda n: ('np', 'any', n)); rule('NP.pl.' + P, 'any N.pl.' + I, lambda n: ('np', 'any', n))
        for u in FIN: rule('OB.' + P, 'NP.%s.%s' % (u, P))
        for q in (('every', 'a', 'no') if p == 'pos' else ('any',) if p == 'neg' else tuple(ONES)): rule('NP.sg.' + P, 'ONE.%s.%s' % (q, t), lambda n, q=q: ('np', q, n))

# ---------------- descriptions: "request that arrives during a maintenance", "key in the box", "answer by the server"
for t in TENSE:
    for p in ('mix',):      # inside a description both 'a' and 'any' are fine: "every request that arrives during any maintenance"
        P = '%s.%s' % (p, t)
        for u in FIN:
            N = 'N.%s.%s' % (u, P)
            rule(N, 'Noun.' + u, lambda n: ('n', n[0], (), None, n[1])); rule(N, 'Noun.%s Label' % u, lambda n, l: ('n', n[0], (), l, n[1]))
            rule(N, 'Fadj ' + N, lambda a, n: mod(n, ('is', a, True))); rule(N, 'Adj ' + N, lambda a, n: mod(n, ('is', a, False)))
            rule(N, '%s RC.%s.%s' % (N, u, P), mod); rule(N, '%s TP.%s' % (N, P), lambda n, x: mod(n, ('tp', x)))
            for prep in ('Prep', 'Of', 'By'): rule(N, '%s %s OB.%s' % (N, prep, P), lambda n, r, o: mod(n, ('pp', r, o)))
            for prep in ('Of', 'By', 'Prep'): rule(N, '%s %s the same Noun.sg' % (N, prep), lambda n, r, m: mod(n, ('same', r, m[0])))
            for art in ('a', 'an'): rule(N, '%s without %s N.sg.%s' % (N, art, P), lambda n, m: mod(n, ('without', ('np', 'any', m))))
            for w in ('that', 'who'):
                rule('RC.%s.%s' % (u, P), '%s VP.%s.%s' % (w, u, P), lambda v, w=w: ('rel', v, w))
                rule('RC.%s.%s' % (u, P), '%s NOT.%s.%s' % (w, u, t), lambda v, w=w: ('rel', v, w))
            for v in FIN:
                rule('RC.%s.%s' % (u, P), 'that NP.%s.%s GAP.%s.%s' % (v, P, v, P), lambda s, v: ('relobj', s, v))
                rule('RC.%s.%s' % (u, P), 'that NP.%s.%s %s not GAP.do.neg.%s' % (v, P, DO[t][v], t), lambda s, v: ('relobj', s, ('not', v)))
            rule('RC.%s.%s' % (u, P), 'such that NP.sg.%s VP.%s.%s' % (P, u, P), lambda s, v: ('suchthat', s, v))

for t in TENSE:
    for q in ONES:
        N = 'ONE.%s.%s' % (q, t); rule(N, 'One.' + q, lambda i: ('n', 'person', (), None, i))
        rule(N, '%s RC.sg.mix.%s' % (N, t), mod); rule(N, '%s TP.mix.%s' % (N, t), lambda n, x: mod(n, ('tp', x)))
        for prep in ('Prep',): rule(N, '%s %s OB.mix.%s' % (N, prep, t), lambda n, r, o: mod(n, ('pp', r, o)))

for u in FIN: rule('RC.%s.mix.now' % u, 'RC.%s.mix.past' % u)       # "every request that failed must be logged"

# ---------------- time
rule('DUR', 'Num Unit', lambda n, u: n * u); rule('DUR', 'One Unit', lambda n, u: n * u)
rule('PLACE', 'the start of', lambda: 'start'); rule('PLACE', 'the end of', lambda: 'end')
for t in TENSE:
    for p in POL:
        P = '%s.%s' % (p, t); NP = 'NP.sg.' + P; TP = 'TP.' + P
        rule('POINT.' + P, NP, lambda n: ('pt', n)); rule('POINT.' + P, 'PLACE ' + NP, lambda e, n: ('edge', e, n)); rule('POINT.' + P, 'Date', lambda d: ('date', d))
        rule('POINT.' + P, 'the Noun.sg ' + TP, lambda n, x: ('pt', ('described', n, x)))
        rule('PERIOD.' + P, NP, lambda n: ('period', n)); rule('PERIOD.' + P, 'the DUR after POINT.' + P, lambda d, x: ('next', d, x))
        rule('PERIOD.' + P, 'Date', lambda d: ('period', ('date', d)))
        for w in ('during', 'in', 'on'): rule(TP, w + ' PERIOD.' + P, lambda x, w=w: ('during', x, w))
        rule(TP, 'outside ' + NP, lambda n: ('outside', n))
        for way in ('after', 'before'):
            rule(TP, 'within DUR %s POINT.%s' % (way, P), lambda d, x, w=way: ('window', 0, d, x, w)); rule(TP, 'at most DUR %s POINT.%s' % (way, P), lambda d, x, w=way: ('window', 0, d, x, w))
            rule(TP, 'at least DUR %s POINT.%s' % (way, P), lambda d, x, w=way: ('window', d, None, x, w)); rule(TP, 'exactly DUR %s POINT.%s' % (way, P), lambda d, x, w=way: ('window', d, d, x, w))
            rule(TP, 'DUR %s POINT.%s' % (way, P), lambda d, x, w=way: ('window', d, d, x, w)); rule(TP, '%s POINT.%s' % (way, P), lambda x, w=way: (w, x))
        rule(TP, 'between POINT.%s and POINT.%s' % (P, P), lambda x, y: ('between', x, y))
        rule(TP, 'from POINT.%s until POINT.%s' % (P, P), lambda x, y: ('throughout', ('from', x, y)))
        rule(TP, 'throughout PERIOD.' + P, lambda x: ('throughout', x)); rule(TP, 'at PLACE ' + NP, lambda e, n: ('at', ('edge', e, n)))
        for w in {'pos': ('some',), 'neg': ('any',), 'mix': ('some', 'any')}[p]: rule(TP, 'at %s moment during PERIOD.%s' % (w, P), lambda x: ('some', x))
        rule(TP, 'now', lambda: ('now',))
        rule(TP, 'at PLACE', lambda e: ('at', ('edge', e, None)))

# ---------------- what happens or holds
#   ('event', verb, object) ('passive', verb, doer) ('state', pred, object, fixed) ('statepsv', pred, holder) ('occurs', time)
#   and around those: ('tp', vp, time) ('count', vp, c) ('frame', vp, c, time) ('total', vp, c, time) ('each', vp, noun, time) ('pp', vp, prep, thing)
#   ('adv', word, vp) ('and'/'or', vp, vp) ('not', vp)
for art in ('once', 'twice'): rule('CNT', 'CMP ' + art, lambda c, k={'once': 1, 'twice': 2}[art]: (c, k))
rule('CNT', 'CMP One time', lambda c, k: (c, k)); rule('CNT', 'CMP Many times', lambda c, k: (c, k))
rule('ADV', 'already', lambda: 'already'); rule('ADV', 'then', lambda: 'then'); rule('ADV', 'always', lambda: 'always')
for t in TENSE:
    for p in POL:
        P = '%s.%s' % (p, t); OB = 'OB.' + P; TP = 'TP.' + P
        PR = 'PR.' + P
        for op in ('and', 'or'): rule('BOTH.' + P, 'VP.pr.%s %s VP.pr.%s' % (P, op, P), lambda x, y, op=op: (op, x, y))
        rule(PR, 'Adj', lambda a: ('state', a, None, False)); rule(PR, 'Fadj', lambda a: ('state', a, None, True)); rule(PR, 'Sprep ' + OB, lambda s, o: ('state', s, o, False))
        for art in ('a', 'an'): rule(PR, art + ' Noun.sg', lambda n: ('state', ('isa', n[0]), None, True))
        rule(PR, 'Vt.pp', lambda v: ('passive', v, None)); rule(PR, 'Vt.pp by ' + OB, lambda v, o: ('passive', v, o))
        for op in ('and', 'or'): rule(PR, 'Vt.pp %s Vt.pp by %s' % (op, OB), lambda v, w, o, op=op: ('shared', op, ('passive', v, 'gap'), ('passive', w, 'gap'), o))
        rule(PR, 'Vs.pp by ' + OB, lambda v, o: ('statepsv', v, o)); rule(PR, TP, lambda x: ('occurs', x, 'be'))
        for f in FORMS:
            V = 'VP.%s.%s' % (f, P); G = 'GAP.%s.%s' % (f, P); c = verb_class(f, t)
            if f != 'pr':
                for S, obj in ((V, OB), (G, None)):
                    if obj:
                        rule(S, 'Vt.%s %s' % (c, obj), lambda v, o: ('event', v, o)); rule(S, 'Vi.' + c, lambda v: ('event', v, None))
                        for op in ('and', 'or'): rule(S, 'Vt.%s %s Vt.%s %s' % (c, op, c, obj), lambda v, w, o, op=op: ('shared', op, ('event', v, 'gap'), ('event', w, 'gap'), o))
                        rule(S, 'Vs.%s %s' % (c, obj), lambda v, o: ('state', v, o, None)); rule(S, 'ADV Vs.%s %s' % (c, obj), lambda a, v, o: ('adv', a, ('state', v, o, None)))
                        rule(S, 'Vb.%s that BELIEF' % c, lambda v, b: ('state', v, b, False)); rule(S, 'ADV Vb.%s that BELIEF' % c, lambda a, v, b: ('adv', a, ('state', v, b, False)))
                        rule(S, 'Occur.%s %s' % (c, TP), lambda w, x: ('occurs', x, w))
                    else:
                        rule(S, 'Vt.' + c, lambda v: ('event', v, 'gap')); rule(S, 'Vs.' + c, lambda v: ('state', v, 'gap', None)); rule(S, 'ADV Vs.' + c, lambda a, v: ('adv', a, ('state', v, 'gap', None)))
                        for prep in ('Prep',): rule(S, '%s %s' % (V, prep), lambda v, r: ('pp', v, r, 'gap'))
            be = 'be' if f == 'base' else BE[t].get(f, '') if f in FIN else '' if f == 'pr' else None
            if be is not None:
                rule(V, ('%s %s' % (be, PR)).strip()); rule(V, ('%s ADV %s' % (be, PR)).strip(), lambda a, v: ('adv', a, v))
                if f != 'pr':       # "must be answered or logged"
                    rule(V, '%s BOTH.%s' % (be, P))
                if f == 'base': rule(V, 'ADV be ' + PR, lambda a, v: ('adv', a, v))
            for S in (V, G):
                rule(S, '%s %s' % (S, TP), lambda v, x: ('tp', v, x)); rule(S, S + ' CNT', lambda v, k: ('count', v, k)); rule(S, '%s FRAME.%s' % (S, P), lambda v, k: ('frame', v, *k))
                rule(S, '%s %s CNT' % (S, TP), lambda v, x, k: ('total', v, k, x))
                rule(S, '%s Prep %s' % (S, OB), lambda v, r, o: ('pp', v, r, o))
                rule(S, '%s CNT in total , %s' % (S, TP), lambda v, k, x: ('total', v, k, x)); rule(S, S + ' , CNT in that period', lambda v, k: ('period', v, k))
                rule(S, '%s , each Noun.sg %s' % (S, TP), lambda v, n, x: ('each', v, n[0], x))
                rule(S, '%s CNT in total , each Noun.sg %s' % (S, TP), lambda v, k, n, x: ('each', ('total', v, k, None), n[0], x))
            rule(V, '%s and %s' % (V, V), lambda x, y: ('and', x, y)); rule(V, '%s or %s' % (V, V), lambda x, y: ('or', x, y))
        rule('FRAME.' + P, 'CNT ' + TP, lambda k, x: (k, x))
    for u in FIN:
        rule('NOT.%s.%s' % (u, t), '%s not VP.do.neg.%s' % (DO[t][u], t), lambda v: ('not', v)); rule('NOT.%s.%s' % (u, t), '%s not VP.pr.neg.%s' % (BE[t][u], t), lambda v: ('not', v))
# what someone believes: one plain fact, with nothing quantified in it
for w, yes in (('', True), ('not', False)):
    neg = lambda x, y=yes: ('that', *x, y)
    rule('BELIEF', 'D is %s Adj' % w, lambda d, a, n=neg: n((d, a, None, False))); rule('BELIEF', 'D is %s Fadj' % w, lambda d, a, n=neg: n((d, a, None, True)))
    rule('BELIEF', 'D is %s Sprep D' % w, lambda d, a, o, n=neg: n((d, a, o, False)))
rule('BELIEF', 'D Vs.s D', lambda d, v, o: ('that', d, v, o, None, True)); rule('BELIEF', 'D does not Vs.base D', lambda d, v, o: ('that', d, v, o, None, False))
rule('BELIEF', 'D Vb.s that BELIEF', lambda d, v, b: ('that', d, v, b, False, True)); rule('BELIEF', 'D does not Vb.base that BELIEF', lambda d, v, b: ('that', d, v, b, False, False))

# ---------------- rules: what must be so
rule('CLAIM', 'BODY.now .', lambda b: ('claim', b)); rule('CLAIM', 'BODY.past .', lambda b: ('claim', b))
rule('BODY.now', 'RULE'); rule('BODY.past', 'REPORT.past'); rule('BODY.now', 'REPORT.now', lambda s: ('present', s))
for S in ('RULE', 'REPORT.past', 'REPORT.now'):
    t = 'past' if S.endswith('past') else 'now'; P = 'pos.' + t; Q = ('mix' if S == 'RULE' else 'pos') + '.' + t
    rule(S, 'S.' + S); rule(S, '%s , and %s' % (S, S), lambda x, y: ('all', x, y)); rule(S, '%s and %s' % (S, S), lambda x, y: ('all', x, y))
    rule(S, 'FRONT.%s , %s' % (t, S), lambda f, s: ('front', f, s))
    for art in ('a', 'an'):
        rule(S, 'there is %s N.sg.mix.%s during which %s' % (art, t, S), lambda n, s: ('therewhich', n, s)); rule(S, 'there is %s N.sg.mix.%s such that %s' % (art, t, S), lambda n, s: ('theresuch', n, s))
    if S == 'REPORT.now': continue
    for u in FIN:
        rule('FRONT.' + t, 'when NP.%s.%s VP.%s.%s' % (u, P, u, P), lambda n, v: ('when', n, v)); rule('FRONT.' + t, 'if NP.%s.%s VP.%s.%s' % (u, P, u, P), lambda n, v: ('if', n, v))
        rule('FRONT.' + t, 'if NP.%s.%s NOT.%s.%s' % (u, P, u, t), lambda n, v: ('if', n, v)); rule('FRONT.' + t, 'while NP.%s.%s VP.%s.%s' % (u, P, u, P), lambda n, v: ('while', n, v))
        rule('FRONT.' + t, 'while NP.%s.%s NOT.%s.%s' % (u, P, u, t), lambda n, v: ('while', n, v))
    rule('FRONT.' + t, 'TP.' + Q, lambda x: ('tp', x)); rule('FRONT.' + t, 'at every moment', lambda: ('moment',)); rule('FRONT.' + t, 'at any moment', lambda: ('moment',))
    for n in ('sg',):
        for w in ('start', 'end'): rule('FRONT.' + t, 'when %s %s' % ('NP.sg.' + P, {'now': w + 's', 'past': w + 'ed'}[t]), lambda n, w=w: ('edge', w, n))
    rule('FRONT.' + t, 'for every N.sg.mix.' + t, lambda n: ('for', n))
for u in FIN:
    rule('S.RULE', 'NP.%s.pos.now must VP.base.pos.now' % u, lambda s, v: ('must', s, v, False)); rule('S.RULE', 'NP.%s.pos.now must each VP.base.pos.now' % u, lambda s, v: ('must', s, v, True))
    rule('S.RULE', 'NP.%s.pos.now must not VP.base.neg.now' % u, lambda s, v: ('mustnot', s, v)); rule('S.RULE', 'NP.%s.pos.now must never VP.base.neg.now' % u, lambda s, v: ('mustnot', s, v, 'never'))
    rule('S.RULE', 'there must be NP.%s.pos.now' % u, lambda n: ('there', n))
    rule('S.RULE', 'only NP.%s.pos.now may VP.base.mix.now' % u, lambda n, v: ('only', n, v))
for n in ('no N.sg.mix.now', 'ONE.no.now'): rule('S.RULE', n + ' may VP.base.neg.now', lambda n, v: ('must', ('np', 'no', n), v, False))
rule('S.RULE', 'there must not be OB.neg.now', lambda n: ('not', ('there', n)))
for two in ('2', 'two'): rule('S.RULE', 'every %s Noun.pl Of the same Noun.sg must be at least DUR apart' % two, lambda n, r, m, d: ('apart', n[0], r, m[0], d)); rule('S.RULE', 'every %s Noun.pl By the same Noun.sg must be at least DUR apart' % two, lambda n, r, m, d: ('apart', n[0], r, m[0], d))

# ---------------- reports: what was so
for t in TENSE:
    for u in FIN:
        S = 'S.REPORT.' + t
        rule(S, 'NP.%s.pos.%s VP.%s.pos.%s' % (u, t, u, t), lambda s, v: ('did', s, v, False)); rule(S, 'NP.%s.pos.%s NOT.%s.%s' % (u, t, u, t), lambda s, v: ('didnot', s, v[1]))
        if u == 'sg': rule(S, 'no N.sg.mix.%s VP.sg.neg.%s' % (t, t), lambda n, v: ('did', ('np', 'no', n), v, False))
        rule(S, 'NP.%s.pos.%s each VP.%s.pos.%s' % (u, t, u, t), lambda s, v: ('did', s, v, True))
        rule(S, 'there %s NP.%s.pos.%s' % (BE[t][u], u, t), lambda n: ('there', n))
        if t == 'past': rule(S, 'there %s not OB.neg.past' % BE[t][u], lambda n: ('not', ('there', n)))

# ---------------- questions
rule('QUESTION', 'Q ?', lambda q: ('question', q))
for t in TENSE:
    P = 'mix.' + t
    for u in FIN:
        W = 'WH.%s.%s' % (u, t)
        rule(W, 'Which N.%s.mix.%s' % (u, t), lambda _, n: ('which', n))
        rule('Q', '%s VP.%s.%s' % (W, u, P), lambda w, v: ('askwho', w, v)); rule('Q', '%s NOT.%s.%s' % (W, u, t), lambda w, v: ('askwho', w, v))
        for s in FIN:
            rule('Q', '%s %s NP.%s.%s GAP.do.%s' % (W, DO[t][s], s, P, P), lambda w, s, v: ('askwhom', w, s, v)); rule('Q', '%s %s NP.%s.%s not GAP.do.neg.%s' % (W, DO[t][s], s, P, t), lambda w, s, v: ('askwhom', w, s, ('not', v)))
        rule('Q', '%s NP.%s.%s VP.do.%s' % (DO[t][u], u, P, P), lambda s, v: ('ask', s, v)); rule('Q', '%s NP.%s.%s VP.pr.%s' % (BE[t][u], u, P, P), lambda s, v: ('ask', s, v))
        rule('Q', 'when %s NP.%s.%s VP.do.%s' % (DO[t][u], u, P, P), lambda s, v: ('askwhen', s, v)); rule('Q', 'when %s NP.%s.%s VP.pr.%s' % (BE[t][u], u, P, P), lambda s, v: ('askwhen', s, v))
    rule('WH.sg.' + t, 'who', lambda: ('which', ('n', 'person', (), None, 0))); rule('WH.sg.' + t, 'what', lambda: ('which', ('n', 'thing', (), None, 0)))
    rule('WH.pl.' + t, 'how many N.pl.mix.' + t, lambda n: ('howmany', n))

# ---------------- lines of a story: one thing that happens, or one plain fact
rule('LINE', 'D Vt.s D PPS', lambda s, v, o, x: ('happens', s, v, o, x)); rule('LINE', 'D Vi.s PPS', lambda s, v, x: ('happens', s, v, None, x))
rule('LINE', 'D Vt.s D', lambda s, v, o: ('happens', s, v, o, ())); rule('LINE', 'D Vi.s', lambda s, v: ('happens', s, v, None, ()))
rule('PPS', 'Prep D', lambda p, d: ((p, d),)); rule('PPS', 'PPS Prep D', lambda x, p, d: x + ((p, d),)); rule('LINE', 'FACT', lambda f: ('fact', f))
for w, yes in (('', True), ('not', False)):
    rule('FACT', 'WHO is %s Adj' % w, lambda d, a, y=yes: (d, a, None, False, y)); rule('FACT', 'WHO is %s Fadj' % w, lambda d, a, y=yes: (d, a, None, True, y)); rule('FACT', 'WHO is %s Sprep WHO' % w, lambda d, a, o, y=yes: (d, a, o, False, y))
rule('FACT', 'WHO Vs.s WHO', lambda d, v, o: (d, v, o, None, True)); rule('FACT', 'WHO does not Vs.base WHO', lambda d, v, o: (d, v, o, None, False))
rule('FACT', 'WHO Vb.s that BELIEF', lambda d, v, b: (d, v, b, False, True)); rule('FACT', 'WHO does not Vb.base that BELIEF', lambda d, v, b: (d, v, b, False, False))
rule('WHO', 'D'); rule('WHO', 'the Role', lambda r: ('ref', r, 0))
for q in ('every', 'any', 'no'): rule('WHO', q + ' Noun.sg', lambda n, q=q: (q, n[0]))
