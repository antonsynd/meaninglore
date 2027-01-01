"""Sentences made at random from the grammar, to look for crashes and for brackets that don't do what they say.

For each sentence: reading it either works or gives a reason. Every bracketing that a refusal offers is read back and has to give
exactly that reading. Every accepted formula is judged by the plain evaluator on random histories and by the solver on its own
examples; the two have to agree. And whatever comes first in the sentence has to be the widest.      python3 tests/test_fuzz.py [seconds per process] [seed]"""
import sys, os, random, time, collections, multiprocessing, traceback
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from meaninglore import Document, Refused, readings
from meaninglore.reading import INDEX, CLASSES
from meaninglore.grammar import RULES, ONES, HAVE
from meaninglore.model import Event
from meaninglore.resolve import canon
from meaninglore import meaning, reading
from meaninglore.say import Say
from meaninglore.words import an, exact
from words import LOGS, HOUSE, CPUS, show
HOUSE = HOUSE.replace('EVENTS\n', 'EVENTS\ncharacter checks door | noun check\n  starts the character knows that the door is locked\ncharacter asks character2 (character) | noun question\n  starts the character knows that the character2 is not awake\n  starts the character2 knows that the character knows that Ana is awake\n')
SLOW = HOUSE        # what is done to a door takes time, and counts from its end
for x in ('opening', 'locking', 'unlocking'): SLOW = SLOW.replace('noun %s\n' % x, 'noun %s | lasting\n' % x)
DEPTH = {}
def depths():                   # how deep the shallowest tree of each symbol is
    for s in CLASSES: DEPTH[s] = 0
    change = True
    while change:
        change = False
        for l, r, _ in RULES:
            d = 1 + max((DEPTH.get(x, 99) if x in INDEX or x in CLASSES else 0) for x in r)
            if d < DEPTH.get(l, 99): DEPTH[l] = d; change = True
depths()
def word(rng, w, c):
    if c == 'Label': return rng.choice('XY')
    if c in ('It', 'Its', 'Of', 'By'): return c.lower()
    if c == 'Num' or c == 'Many': return rng.choice('23')
    if c == 'One': return '1'
    if c in ('Dec', 'Frac', 'Ord'): return rng.choice({'Dec': ('2', '5', '50', '1.5'), 'Frac': ('1.5', '0.5'), 'Ord': ('first', 'second', 'last')}[c])
    if c == 'Which': return 'which'
    if c == 'Date': return '2026-01-0%d' % rng.randint(1, 9)
    if c.startswith('One.'): return ONES[c[4:]][0]
    if c.startswith('Occur.'): return {'base': 'happen', 's': 'happens', 'past': 'happened'}.get(c[6:], 'happen')
    ks = list(w.forms.get(c, ())); return ' '.join(rng.choice(ks)) if ks else None
def make(rng, w, s, left):
    if s in CLASSES and (s not in INDEX):
        x = word(rng, w, s)
        if x is None: raise LookupError(s)
        return x
    if s not in INDEX: return s
    rs = [RULES[i][1] for i in INDEX[s] if RULES[i][1] != ()]; ok = [r for r in rs if max((DEPTH[x] if x in INDEX else 0) for x in r) < max(left, DEPTH[s])]
    return ' '.join(make(rng, w, x, left - 1) for x in rng.choice(ok))
def sentence(rng, w):
    s = make(rng, w, rng.choice(['CLAIM'] * 5 + ['QUESTION']), rng.randint(5, 9)); s = s.replace(' ,', ',').replace(' .', '.').replace(' ?', '?').replace(" 's", "'s"); return s[0].upper() + s[1:]
class Typed:
    """Sentences whose words fit each other, so that most of them get past the word list"""
    def __init__(self, rng, w): self.r, self.w = rng, w; self.seen = []
    def pick(self, *xs): return self.r.choice(xs)
    def chance(self, p): return self.r.random() < p
    def kind(self, ks):
        subs = [k for k in self.w.kinds if any(self.w.is_a(k, a) for a in ks) and tuple(k.split()) in self.w.forms['Noun.sg'] and k != 'thing']; return self.r.choice(subs)
    def det(self, neg): return 'any' if neg and self.chance(.8) else self.pick('every', 'every', 'a', 'a', 'a', 'no', 'at least 2', 'exactly 1', 'at most 1', 'the')
    def np(self, ks, neg=False, d=1, det=None):
        names = [n for n, a in self.w.names.items() if self.w.fits(a, ks)]
        if names and not det and self.chance(.3): return self.r.choice(names)
        if det is None and self.seen and self.chance(.2): return self.pick('it', 'the ' + self.r.choice(self.seen))
        k = self.kind(ks)
        if det is None and self.chance(.05) and (most := [w for a in self.amounts(k) for _, w in a.most]): self.seen.append(k); return 'the %s %s%s' % (self.r.choice(most), k, self.described(k, d) if d and self.chance(.2) else '')
        det = det or self.det(neg)
        if det == 'the': return 'the ' + (self.r.choice(self.seen) if self.seen else k)
        self.seen.append(k); n = k if not det.endswith('2') else self.plural(k)
        if det == 'a': det = an(k).split()[0]
        if det == 'the first' and self.chance(.3): det = 'the second'
        return '%s %s%s' % (det, n, self.described(k, d) if d and self.chance(.35) else '')
    def noun_pl(self, k): d = self.described(k, 0) if self.chance(.6) else ''; return self.plural(k) + ('' if d.startswith(' that') else d)         # 'that opens' is for one
    def described(self, k, d):
        if self.chance(.2) and (m := self.size(k, d)): return ' that ' + self.pick('is ', 'is not ') + m
        if self.w.is_a(k, 'event'):
            if self.chance(.6): return ' ' + self.when(d - 1)
            rs = self.w.event_roles.get(k, {}); r = self.r.choice(list(rs)) if rs else None; return ' %s %s' % (r, self.np(rs[r], self.chance(.3), d - 1)) if r in ('by', 'of', 'to', 'with', 'in') else ''
        x = self.r.random()
        if x < .4: return ' that ' + self.vp(k, 's', self.chance(.3), d - 1)
        facts = [(p, a, b) for p, sg in [*self.w.fixed.items(), *self.w.states.items()] for a, b in sg if b and b != 'claim' and self.w.fits((k,), a)]
        if x < .6 and any(f[0] == 'have' for f in facts): return ' with ' + self.np(next(f[2] for f in facts if f[0] == 'have'), False, d - 1)
        vs = [v for v in self.w.verbs.values() if 'of' in v.roles and 'by' in v.roles and self.w.fits((k,), v.roles['of'])]
        if vs: v = self.r.choice(vs); return ' that %s %s' % (self.np(v.roles['by'], False, 0), self.form(v.base, self.pick('s', 'past')))
        return ''
    def form(self, b, f):
        for c in ('Vt.', 'Vi.', 'Vs.'):
            for ws, vs in self.w.forms.get(c + f, {}).items():
                if b in vs: return ' '.join(ws)
    # ---- amounts, shares, clauses in a time phrase
    def limit(self): return self.pick('', 'exactly ', 'at least ', 'at most ', 'more than ', 'less than ')
    def value(self, a): return self.pick('1', '2', '5', '1.5') + (' ' + self.w.units[a.dim][1] if a.dim and a.dim != 'time' else ' ms' if a.dim else '')
    def amounts(self, k): return [a for a in self.w.amounts.values() if self.w.fits((k,), a.kinds)]
    def size(self, k, d=1):         # what can follow "is"
        good = [a for a in self.amounts(k) if a.words]
        if not good: return None
        a = self.r.choice(good); more = self.r.choice(a.words); x = self.r.random()
        adv, tp = self.timed(a)
        if x < .05: return adv + 'the %s %s' % (self.r.choice(a.most)[1], self.pick(k, self.kind(a.kinds))) + tp
        if x < .3: return '%s%s than %s%s' % (adv, more, self.value(a), tp)
        if x < .6: return adv + (self.pick('at least ', 'more than ') + self.value(a) + ' ' if self.chance(.2) else '') + more + ' than ' + self.worked_out(a) + tp
        return adv + (self.pick('at least ', 'exactly ', 'more than ') + self.value(a) + ' ' if self.chance(.3) else '') + more + ' than ' + (self.np(a.kinds, False, 0) if x < .85 else 'the %s %s of all %s' % (self.pick('average', 'total'), a.name, self.plural(self.kind(a.kinds)))) + tp
    def worked_out(self, a):        # "twice the height of Ana", "the height of Ana plus 5 cm", "at the end of every story night"
        one = lambda: 'the %s of %s' % (a.name, self.np(a.kinds, False, 0)); x = self.r.random()
        if a.changes and x < .4: y = self.pick('just before ', 'just after ', 'at the end of ', 'at the start of '); return self.pick('', one() + ' ') + y + self.np(('event',) if y[0] == 'j' else ('lasting event',), False, 0, self.pick('the first', 'the last', 'the first', None))
        return self.pick('twice ', 'half ', '1.5 times ', '50% of ') + one() if x < .7 else one() + self.pick(' plus ', ' minus ') + self.pick(self.value(a), one())
    def timed(self, a):             # when an amount that changes is so: (what goes before it, what goes after it)
        if not a.changes or self.chance(.05): return '', ''
        return (self.pick('always ', 'already ', 'then '), '') if self.chance(.6) else ('', ' %s %s' % (self.pick('at the end of', 'throughout', 'at the start of'), self.np(('lasting event',), False, 0)))
    def plural(self, k): return ' '.join(next(p for p, v in self.w.forms['Noun.pl'].items() if k in v))
    def share(self):
        k = self.r.choice([k for k in self.w.kinds if tuple(k.split()) in self.w.forms['Noun.sg'] and k != 'thing' and k not in ('person', 'place', 'event', 'lasting event')])
        few = self.chance(.4); return k, '%s %s%% of %s%s %s ' % ('at most' if few else self.pick('at least', 'more than', 'exactly'), self.pick('50', '20', '99.5', '100'), self.pick('', 'all '), self.plural(k), 'may' if few else 'must'), few
    def clause(self, neg=False):
        vs = [v for v in self.w.verbs.values() if v.subject == 'by' and not self.w.is_a(v.kind, 'lasting event')]; v = self.r.choice(vs)
        s = '%s %s' % (self.np(v.roles['by'], neg, 0, None if self.chance(.3) else 'any' if neg else 'a'), self.form(v.base, 's')) + (' ' + self.np(v.roles['of'], neg, 0, None if self.chance(.3) else 'any' if neg else 'a') if 'of' in v.roles else '')
        return self.pick('before ', 'within 10 s after ', 'within 10 s after ', 'at most 3 s before ', 'after ') + s + (' for the %s time' % self.pick('first', 'second', 'last') if self.chance(.3) else '')
    def condition(self):
        k = self.kind(('person',)); x = self.r.random()
        if x < .3 and (ks := [k for k in self.w.kinds if tuple(k.split()) in self.w.forms['Noun.sg'] and any(a.words for a in self.amounts(k))]): k = self.r.choice(ks); return '%s is %s' % (self.np((k,), False, 0, self.pick(None, 'the')), self.size(k, 0))
        return '%s %s' % (self.np((k,), False, 0, self.pick(None, 'the')), self.vp(k, 's', False, 0))
    def when(self, d=1, neg=False):
        ev = [k for k in self.w.kinds if self.w.is_a(k, 'event') and k not in ('event', 'lasting event')]; long = [k for k in ev if self.w.is_a(k, 'lasting event')]
        if self.w.zone and self.chance(.15): return self.pick('on a Friday', 'on a weekday', 'between 9:00 and 17:00', 'between 22:00 and 6:00')
        if self.chance(.12): return self.clause(neg)
        if self.chance(.45): return self.pick('during', 'during', 'during', 'outside', 'throughout') + ' ' + self.np(long, neg, d)
        x = self.np([k for k in ev if k not in long] if self.chance(.6) else long, neg, d, self.pick('the', 'a', 'any' if neg else 'a', 'the first', 'the last')); k = x.split(' ', 1)[1]
        if any(k.startswith(l) for l in long): x = self.pick('the start of ', 'the end of ') + x
        return self.pick('within 10 s after ', 'within 10 s after ', 'after ', 'before ', 'at least 200 ms after ', 'at most 3 s before ') + x
    def count(self): return self.pick('exactly once', 'at least twice', 'at most 2 times', 'more than once', 'fewer than 3 times')
    def vp(self, k, f, neg=False, d=1):
        w = self.w; st = [(p, a, b) for p, sg in [*w.states.items(), *w.fixed.items()] for a, b in sg if b != 'claim' and w.fits((k,), a)]; vs = [v for v in w.verbs.values() if v.subject in v.roles and w.fits((k,), v.roles[v.subject])]
        psv = [v for v in w.verbs.values() if v.subject == 'by' and 'of' in v.roles and w.fits((k,), v.roles['of'])]; x = self.r.random(); be = {'base': 'be', 's': 'is', 'past': 'was'}[f]
        if self.chance(.12) and (m := self.size(k, d)): return '%s %s' % (be, m)
        if self.chance(.08) and self.amounts(k): a = self.r.choice(self.amounts(k)); adv, tp = self.timed(a); return '%s%s %s %s of %s%s%s' % (adv, HAVE[f], *an(a.name).split(' ', 1), self.limit(), self.value(a), tp)
        if self.w.shape.get('believe') and self.w.is_a(k, 'character') and self.chance(.1): return self.pick('', 'always ', 'already ', 'never ' * (f == 'base')) + self.w.shape[self.pick('believe', 'know', 'know')][f] + ' that ' + self.pick('', '', 'Ana knows that ', 'the thief believes that ') + self.pick(self.np(('door',), neg, 0) + self.pick(' is', ' is not') + ' locked', self.np(('character',), neg, 0) + self.pick(' is', ' is not') + ' awake') + self.pick('', ' now', ' at the end of the first story night', ' at the end of every story night')
        if (ms := [v for v in vs if 'of' in v.roles and v.subject != 'of'] + [s for s in st if s[1] is not None]) and self.chance(.08):        # "opens more doors than the thief does", "knows the most clues"
            v = self.r.choice(ms); ev = v in vs; p = v.base if ev else v[0]; pp = not self.form(p, f)
            verb = (be + ' ' + p) if pp else self.form(p, f); what = self.plural(self.kind(v.roles['of'] if ev else v[1]))
            return verb + ' ' + self.pick('more ', 'fewer ', 'at least 2 more ') + what + ' than ' + self.np((k,), neg, 0) + self.pick('', {'base': ' does', 's': ' does', 'past': ' did'}[f] if not pp else '') + ('' if ev and self.chance(.6) else self.pick(' now', ' at the end of the first ' + self.kind(('lasting event',))) if not ev else ' during ' + self.np(('lasting event',), neg, 0, self.pick('the first', 'every')))
        if (vs or psv) and self.chance(.1):       # "has already opened a door"
            v = self.r.choice(vs + psv); verb = self.form(v.base, 'pp'); did = v in vs; s = '%s %s%s%s' % (HAVE[f], self.pick('', '', 'already ', 'not ' * (f != 'base')), '' if did else 'been ', verb)
            return ('already ' if f == 'base' and self.chance(.3) else '') + s + (' ' + self.np(v.roles['of'], neg, 0) if did and 'of' in v.roles and v.subject != 'of' else ' by ' + self.np(v.roles['by'], neg, 0) if not did else '') + (self.tail(v, neg, 0) if self.chance(.3) else '') + self.pick('', '', ' now', ' at the end of ' + self.np(('lasting event',), neg, 0))
        if st and (x < .35 or not vs and not psv):
            p, a, b = self.r.choice(st); adv = self.pick('', '', 'already ', 'then ', 'always '); verb = self.form(p, f) if self.w.shape.get(p) else None
            s = '%s%s' % (adv, verb) if verb else '%s %s%s' % (be, adv, p)
            if not adv and self.chance(.3): return '%s%s %s%s%s during %s' % (s, ' ' + self.np(b, neg, 0, self.pick('the first', 'the')) if b and not (names := [n for n, a in self.w.names.items() if self.w.fits(a, b)]) else ' ' + self.r.choice(names) if b else '', self.pick('for at least ', 'for more than ', 'for at most '), self.pick('1 s', '2 s', '5 ms'), self.pick(' in total', ' without a break'), self.np(('lasting event',), neg, 0, self.pick('the first', 'every')))
            return s + (' ' + self.np(b, neg, d) if b else '') + (' ' + self.pick('throughout ', 'at the end of ', 'during ') + self.np(('lasting event',), neg, 0) if not adv and self.chance(.5) else '')
        if psv and (x < .55 or not vs): v = self.r.choice(psv); return '%s %s%s%s' % (be, self.form(v.base, 'pp'), ' by ' + self.np(v.roles['by'], neg, d) if self.chance(.6) else '', self.tail(v, neg, d))
        if not vs: return be + ' ' + an(self.kind((k,)))
        v = self.r.choice(vs); return self.form(v.base, f) + (' ' + self.np(v.roles['of'], neg, d) if 'of' in v.roles and v.subject != 'of' else '') + self.tail(v, neg, d)
    def tail(self, v, neg, d):
        s = ''.join(' %s %s' % (r, self.np(ks, neg, 0)) for r, ks in v.roles.items() if r not in ('by', 'of') and self.chance(.7)); x = self.r.random()
        if d and x < .5: s += ' ' + self.when(1 if self.chance(.3) else 0, neg)
        if d and self.chance(.2): s += ' ' + self.count()
        elif self.chance(.08): s += ' for the %s time' % self.pick('first', 'second', 'last')
        return s
    def body(self, d=1):
        w = self.w; ks = [k for k in w.kinds if tuple(k.split()) in w.forms['Noun.sg'] and k != 'thing' and not w.is_a(k, 'event') and k not in ('person', 'place')]; k = self.r.choice(ks); x = self.r.random()
        if x < .12: e = self.kind([v.kind for v in w.verbs.values()]); return self.np((e,), False, d, self.pick('every', 'no')).replace('no ', 'every ', 1) + self.pick(' must happen ', ' must come ', ' must be ') + self.when(d)
        if x < .03: return 'the number of %s must %sbe %s%s' % (self.noun_pl(k), self.pick('', 'always ', 'always '), self.pick('at least ', 'at most ', 'more than '), self.pick('1', '2', 'the number of ' + self.noun_pl(self.kind(('thing',)))))
        if x < .2: return self.pick('there must be ', 'there must be ', 'there must always be ') + self.np((k,), False, 1, self.pick('a', 'at least 2', 'exactly 1', 'at most 1')) + (' at the end of ' + self.np(('lasting event',), False, 0, self.pick('the first', 'every')) if self.chance(.1) else '')
        if x < .3: return 'no ' + k + (self.described(k, d) if self.chance(.3) else '') + ' may ' + self.vp(k, 'base', True, d)
        if x < .36: return 'only %s may %s' % (self.np((k,), False, 0, self.pick(None, 'a')), self.vp(k, 'base', self.chance(.5), d))
        s = self.np((k,), False, d, self.pick('every', 'every', 'the', None, None))
        for n, a in w.names.items():
            if s == n: k = a[0]
        if x < .4: return s + ' must ' + self.vp(k, 'base', False, d) + ' and must not ' + self.vp(k, 'base', True, d)
        if x < .55: return s + self.pick(' must not ', ' must never ') + self.vp(k, 'base', True, d)
        if x < .7: return s + ' ' + self.vp(k, 'past', False, d)
        return s + ' must ' + self.vp(k, 'base', False, d)
    def knows(self):                # what someone knows of what happened, with a door to talk about
        who = self.pick('Ana', 'the thief', 'every guard', 'at least 2 characters', 'a guard'); by = self.pick('who', 'who', 'that Ana', 'that the baker', 'that the thief', 'that a guard', 'that Ana or the thief', 'that someone', 'that a character', 'that anyone'); no = by == 'that anyone' or self.chance(.3) and by not in ('who', 'that someone', 'that a character') and 'Ana or' not in by
        what = ' %sknow %s opened the door%s'; tail = self.pick('', '', '', ' after ' + self.pick('the first gift', 'the last departure') if by == 'who' else '')
        return self.pick('When a character %s a door, ' % self.pick('opens', 'locks', 'unlocks') + (who + ' must' + ' not' * no if who != 'a guard' else 'there must be a guard that') + what.replace('know', 'know' if who != 'a guard' else 'knows') % (self.pick('already ', 'then '), by, tail),
            'for every door, ' + (who if who != 'a guard' else 'Ana') + (' must never' if no else ' must always') + what % ('', by, tail),
            'for every door, at the end of every story night, ' + (who if who != 'a guard' else 'Ana') + ' must' + ' not' * no + what % ('', by, tail)) + '.'
    def sentence(self):
        x = self.r.random(); w = self.w; self.seen = []
        if self.chance(.04) and ('opening',) in [b for _, b in w.states.get('know', ())]: s = self.knows(); return s[0].upper() + s[1:]
        k = self.r.choice([k for k in w.kinds if tuple(k.split()) in w.forms['Noun.sg'] and k != 'thing' and not w.is_a(k, 'event') and k not in ('person', 'place')])
        if x < .02: a = self.r.choice(list(w.amounts.values())); return 'What %s the %s %s of all %s%s?' % (*(('was', 'average') if self.chance(.5) else ('is', 'total')), a.name, self.plural(self.kind(a.kinds)), self.pick(' now', ' at the end of the last story night') if a.changes else '')
        if x < .03: k = self.share()[0]; return 'What percentage of %s %s?' % (self.plural(k), self.vp(k, 'past', False, 1))
        if x < .04: k = self.r.choice(list(w.names)); return 'How long was %s %s?' % (k, self.vp(w.names[k][0], 's', False, 0).split(' ', 1)[-1])
        if x < .08:
            s = self.pick('which %s ' % k, 'how many %s ' % self.plural(k)) + self.vp(k, 'past', False, 1) + '?'
        elif x < .42: s = self.body() + ('%s %s ' % (self.pick('', ','), self.pick('or', 'or', 'and')) + self.body(0) if self.chance(.15) else '') + '.'
        elif x < .46: k, s, few = self.share(); s += self.vp(k, 'base', few, 1) + '.'
        elif x < .54: s = self.body(self.pick(0, 1)); s = self.pick('%s unless %s.' % (s, self.condition()), 'unless %s, %s.' % (self.condition(), s))
        elif x < .8: s = '%s %s %s, %s.' % (self.pick('when', 'when', 'when', 'if', 'while'), self.np((k,), False, 0, self.pick('a', 'a', None)), self.vp(k, 's', False, 0), self.body(1))
        elif x < .85: s = 'at %s, %s.' % (self.pick('every moment', 'the end of every ' + self.kind(('lasting event',))), self.body())
        elif x < .9: s = 'there is a %s %s %s.' % (self.kind(('lasting event',)), self.pick('X such that', 'during which'), self.body())
        else: s = '%s, %s.' % (self.when(0), self.body(0))
        return s[0].upper() + s[1:]
VARS = {}
class Noted(meaning.Meaning):   # remembers where in the sentence each variable came from
    def var(self, *a, **k): v = meaning.Meaning.var(self, *a, **k); VARS[v] = self.vars[v]; return v
reading.Meaning = Noted
def one_thing(f):               # "the first outage" is one thing, like a name, so its place doesn't matter
    inner = lambda g: isinstance(g, tuple) and (g[:1] == ('q',) and g[3] == f[3] and VARS[g[2]].hidden or any(map(inner, g)))
    return f[1] in ('all', 'ex') and inner(f[4])
def turned_round(f, outer=()):
    """Quantifiers that are wider than one that comes before them, where the order matters"""
    if not isinstance(f, tuple) or not f or f[0] == 'q' and any(g[0] == 'overlap' or g[0] == 'not' and g[1][0] == 'overlap' for g in f[4:]): return []       # 'outside every ...' is about one event wherever it stands
    out = []
    if f[0] == 'q' and not VARS[f[2]].hidden and VARS[f[2]].pos:
        v = VARS[f[2]]; one = one_thing(f); out = [(o.noun, v.noun) for q, o in outer if not one and o.pos > v.pos and (q != f[1] or q not in ('all', 'ex'))]; outer += ((f[1], v),) * (not one)
    return out + [x for g in f for x in turned_round(g, outer)]
def history(rng, doc, many=7):
    w = doc.words; things = {}; n = rng.randint(0, 2)
    for k in w.kinds:
        if k in ('thing', 'person', 'place', 'claim') or w.is_a(k, 'event'): continue
        for i in range(rng.randint(0, n)): things['%s %d' % (k, i)] = (k,)
    def pick(ks, evs): return rng.choice([x for x, a in [*w.names.items(), *things.items()] if w.fits(a, ks)] + [e.id for e in evs if w.fits((e.kind,), ks)] or [None])
    evs = []
    for i in range(rng.randint(0, many)):
        k = rng.choice([k for k in w.kinds if w.is_a(k, 'event') and k not in ('event', 'lasting event')]); t = rng.choice([0, 100, 200, 5000, 3600000]) + i; roles = {r: pick(ks, evs) for r, ks in w.event_roles.get(k, {}).items()}
        if None in roles.values(): continue
        evs.append(Event('%s %d' % (k, i), k, (t, 0), (t + (rng.choice([3, 200]) if w.is_a(k, 'lasting event') else 0), 0), i, **roles))
    def facts(table):
        out = []
        for p, sigs in table.items():
            for a, b in sigs:
                if b == 'claim': out += [(p, pick(a, evs), rng.choice([c, c, c, ('that', 'know', 'Ana', c, True)])) for _ in range(rng.randint(0, 3)) for c in [('that', *rng.choice([('locked', pick(('door',), evs)), ('awake', pick(('character',), evs))]), None, rng.random() < .7)] if c[2]]; continue
                for _ in range(rng.randint(0, 2)):
                    x, y = pick(a, evs), b and pick(b, evs)
                    if x and (y or not b): out.append((p, x, y))
        return out
    sizes = {(a.name, x): rng.choice((0, 1, 2, 2, 5, 200, exact('1.5'))) for a in w.amounts.values() for x, k in [*((x, k) for x, k in [*w.names.items(), *things.items()]), *((e.id, (e.kind,)) for e in evs)] if w.fits(k, a.kinds)}
    doc.begin = facts(w.states); return doc.run(evs, things, facts(w.fixed), sizes)
def work(args):
    seed, seconds, solver = args; rng = random.Random(seed); end = time.time() + seconds; n = collections.Counter(); bad = []; docs = [Document(LOGS), Document(HOUSE), Document(SLOW)]; seen = set()
    if solver: import z3; from meaninglore import solve
    while time.time() < end:
        d = rng.choice(docs); w = d.words
        try: s = Typed(rng, w).sentence() if rng.random() < .85 else sentence(rng, w)
        except (LookupError, StopIteration): continue
        if s in seen or len(s.split()) > 40: continue
        seen.add(s); n['sentences'] += 1; start = 'QUESTION' if s.endswith('?') else 'CLAIM'
        try: rs, _ = readings(w, s, start)
        except Refused as e:
            n['refused'] += 1
            continue
        except RecursionError: raise
        except Exception: bad.append((s, traceback.format_exc()[-600:])); continue
        try:
            if len(rs) > 1:
                n['several readings'] += 1
                for r in rs:
                    if r.its or not r.plain: n['readings brackets cannot show'] += not r.plain; continue
                    n['bracketings'] += 1; back, _ = readings(w, r.text, start)
                    if len(back) != 1 or canon(back[0].formula) != canon(r.formula): bad.append((s, 'brackets', r.text, len(back)))
                continue
            if rs[0].opens: n['refused'] += 1; continue
            f = rs[0].formula; t = [] if 'nless ' in s or any(x in s for x in (' that has ', ' that have ', ' that had ', 'already ')) else turned_round(f)          # what lifts a rule doesn't depend on whom the rule is about, and "that has opened every door" waits for the action
            if t: bad.append((s, 'the order of the sentence is not the order of the formula', t))
            n['accepted'] += 1; Say(w).of(f); n['of them about amounts that change'] += any(x in repr(f) for x in ("'purse'", "'warmth'")); n['of them about what has happened by then'] += "'over'" in repr(f); n['of them about how long in total'] += "'moment', ('and', ('inside'" in repr(f) and "'lasts'" in repr(f); n['of them about clocks'] += "'hours'" in repr(f) or "'days'" in repr(f); n['of them about how many'] += "'count'" in repr(f); n['of them about a difference'] += "'plus'" in repr(f)
            if start == 'QUESTION':
                for _ in range(3): d.history = history(rng, d); d.answer(rs[0])
                continue
            hs = [history(rng, d) for _ in range(12)]; vs = [h.true(f) for h in hs]; n['judged both ways'] += len(set(vs)) == 2
            if solver and rng.random() < .3 and '2026' not in s and "'hours'" not in repr(f) and "'days'" not in repr(f):
                d.begin = []
                x = solve.World(d, [f], 1); z = solve.solver(3); z.set('random_seed', rng.randrange(1000)); z.add(x.wf['they'] + x.wf['we']); said = x.true(f)
                for _ in range(3):          # any history of the solver's, whatever it says about the sentence
                    z.push(); z.add([v if v.sort() == z3.BoolSort() else v > rng.choice([0, 0, 100]) for v in rng.sample(x.vars['they'], min(3, len(x.vars['they'])))])
                    tie = [solve.And(p, q, a == b) for (p, a), (q, b) in [rng.sample(x.points, 2)] if rng.random() < .5] if len(x.points) > 1 else []; z.add(tie)         # two things that fall together
                    if str(z.check()) != 'sat': z.pop(); n['solver histories refused'] += 1; continue
                    m = z.model(); n['solver histories'] += 1; n['of them with two things at once'] += bool(tie); h = x.history(m)
                    if z3.is_true(m.eval(said, model_completion=True)) != h.true(f): bad.append((s, 'the solver misjudges a history', *solve.tell(d, h)))
                for want in (True, False):
                    g = f if want else ('not', f); x = solve.World(d, [f], 1); z = solve.solver(3); z.add(x.wf['they'] + x.wf['we'] + [x.true(g)]); a = str(z.check()); n['solver ' + a] += 1
                    if a == 'sat' and x.history(z.model()).true(f) != want: bad.append((s, 'the solver and the evaluator disagree', want, *solve.tell(d, x.history(z.model()))))
        except Exception: bad.append((s, traceback.format_exc()[-600:]))
    return n, bad
if __name__ == '__main__':
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 40; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    try: import z3; solver = True
    except ImportError: solver = False; print('z3-solver is not installed, so the solver part is skipped')
    with multiprocessing.get_context('fork').Pool(CPUS) as pool: out = pool.map(work, [(seed * 100 + i, secs, solver) for i in range(CPUS)])
    n = sum((x[0] for x in out), collections.Counter()); bad = [b for x in out for b in x[1]]
    for k, v in n.items(): v and print('%7d %s' % (v, k))
    print(len(bad), 'problems'); show(bad, lambda b: b[-1] if len(b) == 2 else b[1], 4)
    sys.exit(bool(bad))
