"""Random tiny stories for `clash`: what it says is compared with trying every answer of Ana to what the thief does.

A clash has to be one: against the history it shows, nothing that Ana can do keeps the rules. "None" and "stuck" have to be so for every history of
the thief's that is tried here, also those that have to wait for something of Ana's. "Unknown" is never wrong, but it is counted, and too many of them fail the test.
What can happen is worked out here (possible), and whether a rule is kept by the plain evaluator, so nothing is shared with the solver.
                                                                  python3 tests/test_clash.py [seconds per process] [seed]"""
import sys, os, re, random, time, itertools, collections, multiprocessing, traceback
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
try: import z3
except ImportError: print('z3-solver is not installed, so this test is skipped'); sys.exit(0)
from meaninglore import Document, solve
from meaninglore.model import Event
from meaninglore.words import plural
from words import CPUS, show
MANY = .35                      # the share of "unknown" that is allowed
DOOR = 'the oak door'
ACTS = {                        # what one can do: (verb, noun, what it can need, what it does)
    'opens': ('open', 'opening', ('', '', 'the door is not locked', 'the door is locked'), ()), 'locks': ('lock', 'locking', ('', 'the door is not locked'), ('starts the door is locked',)), 'unlocks': ('unlock', 'unlocking', ('', 'the door is locked'), ('ends the door is locked',)),
    'sings': ('sing', 'song', ('',), ()), 'earns': ('earn', 'income', ('',), ('raises the purse of the %s by 1 euro',)), 'pays': ('pay', 'payment', ('',), ('lowers the purse of the %s by 1 euro',)), 'loses': ('lose', 'loss', ('',), ('sets the purse of the %s to 0 euros',)),
    'studies': ('study', 'study', ('',), ('starts the %s knows every opening',)), 'prepares': ('prepare', 'preparation', ('', '', 'the door is not locked'), ()), 'guards': ('guard', 'watch', ('',), ('starts the door is locked',)),
    'spoils': ('spoil', 'spoilage', ('', 'the preparation is ready'), ()), 'judges': ('judge', 'judgement', ('', 'the preparation is ready'), ())}
THINGS = ('opens', 'locks', 'unlocks', 'prepares', 'guards')          # what is done to the door
LASTS, ABOUT = ('prepares', 'guards', 'judges'), ('spoils', 'judges')           # what takes time: it needs something at its start, and does something at its end. What is done to a preparation
ASKED = {'spoilt': ('Ana must prepare the oak door.',), 'paid': ('Ana must pay.', 'Ana must pay.', 'Ana must pay exactly once.'), 'shut': ('Ana must unlock the oak door.', 'The oak door must not be locked now.')}
READY = 'the preparation is ready'
def ev(t, a, who, end=None, of=None): return t, a, who, t + (a in LASTS) if end is None else end, of           # an event. of: the preparation that it is about
def what(a): return ' ' + DOOR if a in THINGS else ' a preparation' if a in ABOUT else ''
def do(a): return ACTS[a][0] + what(a)
def third(a): return a + what(a)
def after(a): return 'the end of ' * (a in LASTS) + 'the ' + ACTS[a][1]
class Story:
    def __init__(self, rng):
        self.r = r = rng; acts = r.sample([a for a in ACTS if a not in ('studies', *ABOUT)], r.choice((2, 3, 3))); acts += ['studies'] * ('opens' in acts and r.random() < .4)
        if r.random() < .6 and not any(a in THINGS for a in acts): acts[0] = 'opens'
        self.acts = {a: (r.choice(('character', 'character', 'character', 'guard', 'robber')), r.choice(ACTS[a][2]), ACTS[a][3]) for a in acts}      # act -> (who can, what it needs, what it does)
        if 'prepares' in acts and r.random() < .7: a = r.choice(ABOUT); self.acts[a] = 'robber', r.choice(ACTS[a][2]), ()
        plot = 'shut' if r.random() < .15 else 'spoilt' if r.random() < .12 else ''        # shut: only Ana can let the thief in, and the rules may ask that of her. paid: she does so by earning, and the rules ask her to pay. spoilt: what the thief does is done to something of Ana's, that the rules ask for
        if plot == 'shut':
            self.acts = {'opens': ('character', 'the door is not locked', ()), 'unlocks': ('guard', '', ACTS['unlocks'][3]), **({'sings': ('character', '', ())} if r.random() < .7 else {'earns': ('guard', '', ACTS['earns'][3])})}
            if r.random() < .4: plot = 'paid'; self.acts = {'opens': ('character', 'the door is not locked', ()), 'earns': ('guard', '', (*ACTS['earns'][3], 'ends every door is locked')), 'pays': ('guard', '', ACTS['pays'][3]), 'sings': ('character', '', ())}
        if plot == 'spoilt': a = r.choice(ABOUT); self.acts = {'prepares': (r.choice(('guard', 'guard', 'character')), '', ()), a: ('robber', r.choice(ACTS[a][2]), ()), 'sings': (r.choice(('character', 'guard')), '', ())}
        self.locked = plot in ('shut', 'paid') or r.random() < .4; self.purse = {x: r.choice((None, 0, 1, 2)) for x in ('Ana', 'the thief')}; self.rich = any('purse' in x for _, _, e in self.acts.values() for x in e)
        if plot == 'paid': self.purse['Ana'] = r.choice((0, 0, 0, 1))
        s = 'KINDS\ncharacter\nguard: character\nrobber: character\ndoor\nNAMES\nAna: guard\nthe thief: robber\n%s: door\nEVENTS\n' % DOOR
        for a, (who, need, does) in self.acts.items():
            s += '%s %s%s | noun %s%s\n' % (who, a, ' door' * (a in THINGS) + ' preparation' * (a in ABOUT), ACTS[a][1], ' | lasting' * (a in LASTS)) + '  needs %s\n' % need * bool(need) + ''.join('  %s\n' % (x % who if '%s' in x else x) for x in does) + '  starts %s\n' % READY * (a == 'prepares')
        s += 'STATES\ndoor is locked\n' + 'preparation is ready\ncharacter is awake\n' * ('prepares' in self.acts) + 'character knows opening\n' * ('opens' in self.acts) + 'AMOUNTS\ncharacter has purse in euros\n' * self.rich
        self.told = self.locked or 'prepares' in self.acts; start = ['%s is locked.' % DOOR.capitalize() if self.locked else 'Ana is awake.'] * bool(self.told) + ['The purse of %s is %d euros.' % (x, n) for x, n in self.purse.items() if self.rich and n is not None]; s += 'START\n' * bool(start) + ''.join(x + '\n' for x in start)
        self.rules = []; own, their = self.can('Ana'), self.can('the thief'); self.door = any('the door is locked' in x for a in own for x in self.acts[a][2]); room = r.random()
        if room < .08 and 'sings' in own and [b for b in their if b not in ABOUT]:          # two songs, and too little time between them, or enough
            b = r.choice([b for b in their if b not in ABOUT]); self.rules = [('When the thief %s, Ana must sing exactly %d ms after %s.' % (third(b), n, after(b)), True) for n in r.sample((1, 2, 3), 2)] + [('Every 2 songs of the same %s must be at least %d ms apart.' % (self.acts['sings'][0], r.choice((1, 2, 3))), True)]
        elif (plot or r.random() < .4) and their and (free := [a for a in own if a not in THINGS and a not in ('pays', plot == 'paid' and 'earns')]):         # two rules that clash as soon as the thief gets to do something: can they?
            a = ACTS[r.choice(free)][0]; b = r.choice([b for b in their if self.acts[b][1] or b in ABOUT] or their); self.rules = [('When the thief %s, Ana must %s within 2 ms after %s.' % (third(b), a, after(b)), True), ('Ana must not %s.' % a, True)]
        if plot and r.random() < .7: self.rules.append((r.choice(ASKED[plot]), True))
        if self.rich and 'earns' in own and r.random() < .3: self.rules.append(('The purse of Ana must be at least 30 euros now.', True))
        while len(self.rules) < 3 and (len(self.rules) < 2 or r.random() < .7):
            x = self.rule()
            if x not in self.rules: self.rules.append(x)
        no = {x for _, x, _ in Document(s + 'RULES\n' + ''.join(x + '\n' for x, _ in self.rules)).problems}; self.rules = [x for x in self.rules if x[0] not in no] or [('The oak door must never be locked.', self.door)]
        self.twice = {a for a in self.acts for x, _ in self.rules if x.startswith('Every 2 %s ' % plural(ACTS[a][1]))}
        self.text = s + 'RULES\n' + ''.join(x + '\n' for x, _ in self.rules)
    def can(self, x): return [a for a, (who, _, _) in self.acts.items() if who in ('character', 'guard' if x == 'Ana' else 'robber')]
    @property
    def slow(self): return any('must not' in x and 'within 2' in x for x, _ in self.rules)          # what takes 3 ms isn't done within 2 ms
    def moves(self, ts, long=(1, 2)): return [ev(t, a, 'Ana', t + n) for t in ts for a in self.can('Ana') for n in ((*long, *(3,) * self.slow) if a in LASTS else (0,))]
    def rule(self):             # -> (the rule, can Ana change whether it's kept?)
        r = self.r; own, their = self.can('Ana'), self.can('the thief')
        a = own and r.choice(own); hard = a and (self.acts[a][1] or a == 'pays'); a = a and do(a); b = their and r.choice(their); n = r.choice((1, 2)); late = 'within %d ms after' % n; not_ = r.choice(('', '', ' not'))
        out = []
        if a: out += [('Ana must%s %s.' % (not_, a), True)] * 3 + [('Ana must %s %s.' % (a, r.choice(('at most once' if hard else 'at least twice', 'at most once', 'exactly once'))), True), ('While %s is%s locked, Ana must not %s.' % (DOOR, r.choice(('', ' not')), a), True)]
        if a and b:
            when = 'When the thief %s, ' % third(b)
            out += [(when + 'Ana must%s %s %s %s.' % (not_, a, late, after(b)), True)] * 5 + [('Before the thief %s, Ana must %s.' % (third(b), a), True), (when + 'Ana must not %s after %s.' % (a, after(b)), True)]
        if b: out += [('When the thief %s, %s must %s be locked.' % (third(b), DOOR, r.choice(('already', 'then'))), self.door), ('The thief must%s %s.' % (r.choice(('', ' not', ' not')), do(b)), False) if b not in ABOUT else ('The thief must not %s any preparation.' % ACTS[b][0], False), ('The thief must %s at most once.' % do(b), False)]
        c = r.choice([a for a in self.acts if a != 'studies']); out += [('Every 2 %s %s the same %s must be at least %d ms apart.' % (plural(ACTS[c][1]), 'by' if c in THINGS + ABOUT else 'of', self.acts[c][0], n), c in own), ('No character may %s.' % do(c).replace(DOOR, 'any door').replace(' a p', ' any p'), c in own)] + [('%s must%s be locked now.' % (DOOR.capitalize(), not_), self.door), ('%s must always be locked.' % DOOR.capitalize(), self.door), ('%s must never be locked.' % DOOR.capitalize(), self.door)]
        if self.rich: x = r.choice(('Ana', 'Ana', 'the thief')); mine = x == 'Ana' and any(a in own for a in ('earns', 'pays', 'loses')); out += [('The purse of %s must be %s %d euro%s now.' % (x, r.choice(('at least', 'at most')), n, 's' * (n > 1)), mine), ('%s must always have a purse of at least 1 euro.' % (x[0].upper() + x[1:]), mine)] * 2
        if long := [x for x in self.acts if x in LASTS]:
            x = r.choice(long); who = r.choice([y for y in ('Ana', 'the thief') if x in self.can(y)] or ['Ana']); out += [('No %s by %s may last %s than %d ms.' % (ACTS[x][1], who, r.choice(('less', 'more')), n), who == 'Ana'), ('Ana must not sing during any %s.' % ACTS[x][1], True) if 'sings' in own else out[-1]] * 2
            if x in their and a: out += [('When the thief %s, Ana must%s %s within %d ms after the start of the %s.' % (third(x), not_, a, n, ACTS[x][1]), True)] * 3
        if 'studies' in self.acts: opens = 'opens' in own; out += [('Ana must know every opening now.', opens or 'studies' in own), ('Ana must know an opening now.', opens or 'studies' in own), ('The thief must never know any opening.', opens)] * 2
        return r.choice(out)
    def possible(self, evs, locked, purse, side=None):       # Is everything that side does possible (or everything)?
        purse = dict(purse); at = {}
        for e in evs: at.setdefault(e[0], []); at.setdefault(e[3], []).append(e)          # what it does counts from its end
        for t in sorted(at):
            es = at[t]; act = collections.defaultdict(list)
            for e in es:
                for x in self.acts[e[1]][2]: act[x.split()[0], None if 'door' in x else e[2]].append(e)
            for e in evs:
                if e[0] != t or side not in (None, e[2]): continue
                need = self.acts[e[1]][1]
                if e[1] in ABOUT and (e[4] not in evs or not (e[4][3] < t if need else e[4][0] <= t)): return False
                if need and need != READY and locked != ('not' not in need): return False
            lock, free = act['starts', None], act['ends', None]
            for who in [lock + free] * bool(lock and free) + [act['sets', x] + act['raises', x] + act['lowers', x] for x in purse if act['sets', x]]:         # locked and unlocked at once, or set and changed. Whoever has to give way: Ana
                if len(who) > 1 and (side is None or any(e[2] == 'Ana' for e in who) == (side == 'Ana')): return False
            locked = not free and (bool(lock) or locked)
            for x in purse:
                if act['sets', x]: purse[x] = 0
                purse[x] += len(act['raises', x]) - len(act['lowers', x])
                if purse[x] < 0 and act['lowers', x] and side in (None, x): return False
        return True
class Judge:
    def __init__(self, s): self.s = s; self.more = {}; self.d = Document(s.text); assert not self.d.problems, (s.text, self.d.problems); self.fs = [f for _, _, f in self.d.rules]; self.free = set()         # more: people besides Ana and the thief. free: the rules that Ana has been seen to keep or break
    def history(self, evs, locked, purse):
        d = self.d; d.begin = [('locked', DOOR, None)] * bool(locked); w = d.words
        def event(i, t, a, who, end, of): return Event('%s %d' % (a, i), ACTS[a][1], (t, 0), (end, 0), None, **{w.verb_of[ACTS[a][1]].subject: who}, **({'of': DOOR} if a in THINGS else {'of': 'prepares %d' % evs.index(of)} if of else {}))
        return d.run([event(i, *e) for i, e in enumerate(evs)], self.more, [], {('purse', x): n for x, n in purse.items()} if self.s.rich else {})
    def kept(self, evs, locked, purse): h = self.history(evs, locked, purse); return [h.true(f) for f in self.fs]
    def keeps(self, evs, locked, purse, hers): return all(k for k, (_, x) in zip(self.kept(evs, locked, purse), self.s.rules) if x == hers)         # the rules that are up to Ana, or the others
    def answers(self, theirs, locked, purse, most, late=False):         # everything Ana can do, and the history that it gives. late: longer rows of fewer moments
        ts = {0} | {t + i for x in theirs for t in (x[0], x[3]) for i in (-1, 0, 1, 2, 3)}; last = max(ts); ts = sorted(t for t in ts | {last + 1, last + 2} if t >= 0 and (t > last or not late or any(t == x[3] + 1 for x in theirs))); moves = self.s.moves(ts)
        rows = [(ev(last, 'earns', 'Ana'),) * n + more for n in (28, 29, 30) for more in [(), *((m,) for m in moves)]] if late and 'earns' in self.s.can('Ana') else []          # a long row of the same
        for mine in itertools.chain(rows, *(itertools.combinations_with_replacement(moves, n) for n in range(most + 1))):
            evs = [*theirs, *mine]
            if self.s.possible(evs, locked, purse, 'Ana'): yield mine, self.history(evs, locked, purse)
    def way_out(self, evs, l, p, most, late, which=None):          # most, late: how many events it tries, and how many when they all come late. which: only these rules
        fs = [f for i, f in enumerate(self.fs) if which is None or i in which]; return next((mine for mine, h in itertools.chain(self.answers(evs, l, p, most), self.answers(evs, l, p, late, late=True)) if all(h.true(f) for f in fs)), None)
    def able(self, evs, l, p):      # can each rule be kept here, on its own?
        left = {*range(len(self.fs))}
        for mine, h in self.answers(evs, l, p, 2):
            if not self.s.possible([*evs, *mine], l, p): continue          # that the thief can't do it then doesn't count as keeping the rule
            left -= {i for i in left if h.true(self.fs[i])}
            if not left: break
        return [i not in left for i in range(len(self.fs))]
    def cornered(self, b, l, p):        # the thief wants to do b at 3, which takes something that only Ana can do first. Do the rules leave her no way out?
        s = self.s; moves = s.moves(range(7), (1, 2) if any('less than 2' in x for x, _ in s.rules) else (1,)); about = b in ABOUT; wants = lambda mine: [ev(3, b, 'the thief', None, m) for m in mine if m[1] == 'prepares'] if about else [ev(3, b, 'the thief')]         # whichever preparation she makes, he can pick it
        if not about and s.possible(wants(()), l, p) or not self.keeps(wants(()), l, p, False): return False
        for n in range(6 if len(moves) < 20 else 5):
            for mine in itertools.combinations(moves, n):
                does = [x for x in wants(mine) if s.possible([x, *mine], l, p, 'the thief') and self.keeps([x, *mine], l, p, False)]
                if not does and any(m[3] > 2 for m in mine): continue            # what she only does later the thief can wait for
                if all(s.possible(evs, l, p, 'Ana') and self.keeps(evs, l, p, True) for evs in ([[x, *mine] for x in does] or [mine])): return False
        return any(s.possible([x, *mine], l, p) for n in (1, 2) for mine in itertools.combinations(moves, n) for x in wants(mine))
    def hers(self, i, plays):       # can Ana change whether rule i is kept?
        if i not in self.free and any(len({*itertools.islice((k for k, _ in itertools.groupby(h.true(self.fs[i]) for mine, h in self.answers(*x, 2) if self.s.possible([*x[0], *mine], *x[1:]))), 2)}) > 1 for x in plays[:60]): self.free.add(i)
        return i in self.free
    def starts(self):
        s = self.s
        for l in (s.locked,) if s.told else (False, True):         # a START that says how something is says that the rest isn't so
            for p in itertools.product(*[(n,) if n is not None else (0, 1, 2) for n in s.purse.values()] if s.rich else [(0,), (0,)]): yield l, dict(zip(s.purse, p))
    def plays(self):            # everything the thief can do, with two acts at most. The same one twice only if a rule is about two of them: `clash` says that it looks no further
        acts = self.s.can('the thief')
        for l, p in self.starts():
            for n in range(3):
                for which in itertools.combinations_with_replacement(acts, n):
                    if len({*which}) < n and which[0] not in self.s.twice: continue
                    for ts in itertools.product((0, 1, 3), repeat=n):
                        evs = [ev(t, a, 'the thief') for t, a in zip(ts, which) if a not in ABOUT]; own = next((e for e in evs if e[1] == 'prepares'), None); evs += [ev(t + 2, a, 'the thief', None, own) for t, a in zip(ts, which) if a in ABOUT]
                        if self.s.possible(evs, l, p): yield evs, l, p
def trial(rng, n, end):
    s = Story(rng); j = Judge(s); said, h, core = solve.trap(j.d, j.fs, ['Ana'], 1, 5); n[said] += 1
    if said == 'unknown': return
    def fail(why, evs, locked, purse, *x): return s.text, 'clash says %s, but %s' % (said, why), 'the door is%s locked at the start. %s' % ('' if locked else ' not', purse if s.rich else ''), *['%s %s at %d to %d%s' % (e[2], *e[1::-1], e[3], ' %s' % (e[4],) if e[4] else '') for e in sorted(evs, key=str)], *x
    if said == 'clash':
        by = {}; name = lambda e: next(a for a in ACTS if ACTS[a][1] == e.kind)
        for e in sorted(h.events, key=lambda e: name(e) in ABOUT): by[e.id] = ev(e.start[0], name(e), e.roles[j.d.words.verb_of[e.kind].subject], e.end[0], by.get(e.roles['of']) if name(e) in ABOUT else None)
        evs = [*by.values()]; j.more = {x: k for x, k in h.things.items() if x not in j.d.words.names}; l = h.holds(('locked', DOOR, None), 0); p = {x: h.amounts.get(('purse', x), 0) for x in (*s.purse, *(x for x, k in j.more.items() if k != ('door',)))}
        if not s.possible(evs, l, p): return fail("the thief can't do this", evs, l, p)
        if not j.keeps(evs, l, p, False): return fail('this breaks a rule that is only about the thief', evs, l, p)
        if not core or not {*core} <= {i for i, (_, mine) in enumerate(s.rules) if mine}: return fail('it blames rules %s, and not all of those are up to Ana' % core, evs, l, p)
        if (out := j.way_out(evs, l, p, 3, 0, core)) is not None: return fail('Ana can keep the rules that it blames, %s' % core, evs, l, p, 'the way out: %s' % (out,))
        return
    if said == 'none':
        for l, p in j.starts():
            for b in s.can('the thief'):
                if (s.acts[b][1] or b == 'pays' or b in ABOUT) and j.cornered(b, l, p): return fail('Ana has to let the thief do this, and then has no way out', [ev(3, b, 'the thief')], l, p)
    plays = list(j.plays()); rng.shuffle(plays); stop = min(end, time.time() + 3)
    for evs, l, p in plays:
        if time.time() > stop: break
        if not j.keeps(evs, l, p, False): continue
        n['histories of the thief'] += 1
        if said == 'stuck':
            # "Before the thief unlocks the door, Ana must unlock the door" can't be kept together with "The thief must unlock the door" when nobody locks it, so there "stuck" is right
            if all(x or re.search('^(?!Before).*?(^|, )Ana must (?!know|always have)', y) for x, (y, _) in zip(j.able(evs, l, p), s.rules)): return fail('here each rule can be kept, or says what Ana must do', evs, l, p)
        elif j.way_out(evs, l, p, 4, 6) is None and all(x or j.hers(i, plays) for i, x in enumerate(j.able(evs, l, p))): return fail('Ana has no way out', evs, l, p)
def work(args):
    seed, seconds = args; rng = random.Random(seed); n = collections.Counter(); bad = []; end = time.time() + seconds
    while time.time() < end:
        try: b = trial(random.Random(rng.getrandbits(60)), n, end)          # how many numbers a story uses depends on the time, and the next one shouldn't
        except Exception: b = (traceback.format_exc()[-900:], 'crash')
        if b: bad.append(b)
        n['stories'] += 1
    return n, bad
if __name__ == '__main__':
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 20; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    with multiprocessing.get_context('fork').Pool(CPUS) as pool: out = pool.map(work, [(seed * 100 + i, secs) for i in range(CPUS)], 1)
    n = sum((x[0] for x in out), collections.Counter()); bad = [b for x in out for b in x[1]]
    print(', '.join('%s: %d' % x for x in n.items())); print(len(bad), 'wrong'); show(bad, lambda b: b[1])
    much = n['unknown'] > (MANY if n['stories'] > 200 else .8) * n['stories']; print('too many of them are unknown') if much else None; sys.exit(bool(bad or much))
