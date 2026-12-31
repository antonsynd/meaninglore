"""Random tiny stories for `clash`: what it says is compared with trying every answer of Ana to what the thief does.

A clash has to be one: against the history it shows, nothing that Ana can do keeps the rules. "None" and "stuck" have to be so for every history of
the thief's that is tried here. "Unknown" is never wrong, but it is counted, and too many of them fail the test.
What can happen is worked out here (possible), and whether a rule is kept by the plain evaluator, so nothing is shared with the solver.
                                                                  python3 tests/test_clash.py [seconds per process] [seed]"""
import sys, os, random, time, itertools, collections, multiprocessing, traceback
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
try: import z3
except ImportError: print('z3-solver is not installed, so this test is skipped'); sys.exit(0)
from meaninglore import Document, solve
from meaninglore.model import Event
from words import CPUS
MANY = .35                      # the share of "unknown" that is allowed
DOOR = 'the oak door'
ACTS = {                        # what one can do: (verb, noun, what it can need, what it does)
    'opens': ('open', 'opening', ('', '', 'the door is not locked', 'the door is locked'), ()), 'locks': ('lock', 'locking', ('', 'the door is not locked'), ('starts the door is locked',)), 'unlocks': ('unlock', 'unlocking', ('', 'the door is locked'), ('ends the door is locked',)),
    'sings': ('sing', 'song', ('',), ()), 'earns': ('earn', 'income', ('',), ('raises the purse of the %s by 1 euro',)), 'pays': ('pay', 'payment', ('',), ('lowers the purse of the %s by 1 euro',)), 'loses': ('lose', 'loss', ('',), ('sets the purse of the %s to 0 euros',)),
    'studies': ('study', 'study', ('',), ('starts the %s knows every opening',))}
THINGS = ('opens', 'locks', 'unlocks')          # what is done to the door
class Story:
    def __init__(self, rng):
        self.r = r = rng; acts = r.sample([a for a in ACTS if a != 'studies'], r.choice((2, 3, 3))); acts += ['studies'] * ('opens' in acts and r.random() < .4)
        if r.random() < .6 and not any(a in THINGS for a in acts): acts[0] = 'opens'
        self.acts = {a: (r.choice(('character', 'character', 'character', 'guard', 'robber')), r.choice(ACTS[a][2]), ACTS[a][3]) for a in acts}      # act -> (who can, what it needs, what it does)
        self.shut = r.random() < .15        # only Ana can let the thief in, and the rules may ask that of her
        if self.shut: self.acts = {'opens': ('character', 'the door is not locked', ()), 'unlocks': ('guard', '', ACTS['unlocks'][3]), **({'sings': ('character', '', ())} if r.random() < .7 else {'earns': ('guard', '', ACTS['earns'][3])})}
        self.locked = self.shut or r.random() < .4; self.purse = {x: r.choice((None, 0, 1, 2)) for x in ('Ana', 'the thief')}; self.rich = any('purse' in x for _, _, e in self.acts.values() for x in e)
        s = 'KINDS\ncharacter\nguard: character\nrobber: character\ndoor\nNAMES\nAna: guard\nthe thief: robber\n%s: door\nEVENTS\n' % DOOR
        for a, (who, need, does) in self.acts.items():
            s += '%s %s%s | noun %s\n' % (who, a, ' door' * (a in THINGS), ACTS[a][1]) + '  needs %s\n' % need * bool(need) + ''.join('  %s\n' % (x % who if '%s' in x else x) for x in does)
        s += 'STATES\ndoor is locked\n' + 'character knows opening\n' * ('opens' in acts) + 'AMOUNTS\ncharacter has purse in euros\n' * self.rich
        start = ['%s is locked.' % DOOR.capitalize()] * bool(self.locked) + ['The purse of %s is %d euros.' % (x, n) for x, n in self.purse.items() if self.rich and n is not None]; s += 'START\n' * bool(start) + ''.join(x + '\n' for x in start)
        self.words = s; self.rules = []
        own, their = self.can('Ana'), self.can('the thief')
        if (self.shut or r.random() < .4) and their and (free := [a for a in own if a not in THINGS and a != 'pays']):         # two rules that clash as soon as the thief gets to do something: can they?
            a = ACTS[r.choice(free)][0]; b = r.choice([b for b in their if self.acts[b][1]] or their); self.rules = [('When the thief %s, Ana must %s within 2 ms after the %s.' % (b + (' ' + DOOR) * (b in THINGS), a, ACTS[b][1]), True), ('Ana must not %s.' % a, True)]
        if self.shut and r.random() < .7: self.rules.append((r.choice(('Ana must unlock the oak door.', 'The oak door must not be locked now.')), True))
        if self.rich and 'earns' in own and r.random() < .3: self.rules.append(('The purse of Ana must be at least 30 euros now.', True))
        while len(self.rules) < 3 and (len(self.rules) < 2 or r.random() < .7):
            x = self.rule()
            if x not in self.rules: self.rules.append(x)
        self.text = s + 'RULES\n' + ''.join(x + '\n' for x, _ in self.rules)
    def can(self, x): return [a for a, (who, _, _) in self.acts.items() if who in ('character', 'guard' if x == 'Ana' else 'robber')]
    def rule(self):             # -> (the rule, can Ana change whether it's kept?)
        r = self.r; own, their = self.can('Ana'), self.can('the thief'); do = lambda a, f=0: (a if f else ACTS[a][0]) + (' ' + DOOR) * (a in THINGS)
        a = own and r.choice(own); hard = a and (self.acts[a][1] or a == 'pays'); a = a and do(a); b = their and r.choice(their); n = r.choice((1, 2)); late = 'within %d ms after' % n; not_ = r.choice(('', '', ' not'))
        door = any(x in own for x in ('locks', 'unlocks')); out = []
        if a: out += [('Ana must%s %s.' % (not_, a), True)] * 3 + [('Ana must %s %s.' % (a, r.choice(('at most once' if hard else 'at least twice', 'at most once', 'exactly once'))), True), ('While %s is%s locked, Ana must not %s.' % (DOOR, r.choice(('', ' not')), a), True)]
        if a and b:
            when = 'When the thief %s, ' % do(b, 1)
            out += [(when + 'Ana must%s %s %s the %s.' % (not_, a, late, ACTS[b][1]), True)] * 5 + [('Before the thief %s, Ana must %s.' % (do(b, 1), a), True), (when + 'Ana must not %s after the %s.' % (a, ACTS[b][1]), True)]
        if b: out += [('When the thief %s, %s must %s be locked.' % (do(b, 1), DOOR, r.choice(('already', 'then'))), door), ('The thief must%s %s.' % (r.choice(('', ' not', ' not')), do(b)), False), ('The thief must %s at most once.' % do(b), False)]
        c = r.choice([a for a in self.acts if a != 'studies']); out += [('Every 2 %ss %s the same %s must be at least %d ms apart.' % (ACTS[c][1].replace('loss', 'losse'), 'by' if c in THINGS else 'of', self.acts[c][0], n), c in own), ('No character may %s.' % do(c).replace(DOOR, 'any door'), c in own)] + [('%s must%s be locked now.' % (DOOR.capitalize(), not_), door), ('%s must always be locked.' % DOOR.capitalize(), door), ('%s must never be locked.' % DOOR.capitalize(), door)]
        if self.rich: x = r.choice(('Ana', 'Ana', 'the thief')); mine = x == 'Ana' and any(a in own for a in ('earns', 'pays', 'loses')); out += [('The purse of %s must be %s %d euro%s now.' % (x, r.choice(('at least', 'at most')), n, 's' * (n > 1)), mine), ('%s must always have a purse of at least 1 euro.' % (x[0].upper() + x[1:]), mine)] * 2
        if 'studies' in self.acts: opens = 'opens' in own; out += [('Ana must know every opening now.', opens or 'studies' in own), ('Ana must know an opening now.', opens or 'studies' in own), ('The thief must never know any opening.', opens)] * 2
        return r.choice(out)
    def possible(self, evs, locked, purse, side=None):       # evs: [(time, act, who)]. Is everything that side does possible (or everything)?
        purse = dict(purse); at = {}
        for e in evs: at.setdefault(e[0], []).append(e)
        for t in sorted(at):
            es = at[t]; mine = [e for e in es if side is None or e[2] == side]; does = collections.defaultdict(list)
            for e in es:
                for x in self.acts[e[1]][2]: does[x.split()[0], 'door' if 'door' in x else 'purse' if 'purse' in x else 'known', None if 'door' in x else e[2]].append(e)
            for e in mine:
                if (need := self.acts[e[1]][1]) and locked != ('not' not in need): return False
            for (how, what, x), who in does.items():
                other = [e for (h, w, y), es2 in does.items() if w == what and y == x and h != how for e in es2]
                if what == 'door' and other and (side is None or any(e[2] == 'Ana' for e in who + other) == (side == 'Ana')): return False        # locked and unlocked at once. Whoever has to give way: Ana
                if how == 'sets' and (other or len(who) > 1) and (side is None or any(e[2] == 'Ana' for e in who + other) == (side == 'Ana')): return False
            if ('starts', 'door', None) in does: locked = True
            if ('ends', 'door', None) in does: locked = False
            for x in purse:
                if ('sets', 'purse', x) in does: purse[x] = 0
                purse[x] += len(does['raises', 'purse', x]) - len(does['lowers', 'purse', x])
                if purse[x] < 0 and does['lowers', 'purse', x] and side in (None, x): return False
        return True
class Judge:
    def __init__(self, s): self.s = s; self.more = {}; self.d = Document(s.text); assert not self.d.problems, (s.text, self.d.problems); self.fs = [f for _, _, f in self.d.rules]; self.free = set()         # more: people besides Ana and the thief. free: the rules that Ana has been seen to keep or break
    def history(self, evs, locked, purse):
        d = self.d; d.begin = [('locked', DOOR, None)] * bool(locked); w = d.words
        def event(i, t, a, who): return Event('%s %d' % (a, i), ACTS[a][1], (t, 0), (t, 0), None, **{w.verb_of[ACTS[a][1]].subject: who}, **({'of': DOOR} if a in THINGS else {}))
        return d.run([event(i, *e) for i, e in enumerate(evs)], self.more, [], {('purse', x): n for x, n in purse.items()} if self.s.rich else {})
    def kept(self, evs, locked, purse): h = self.history(evs, locked, purse); return [h.true(f) for f in self.fs]
    def answers(self, theirs, locked, purse, most, late=False):         # everything Ana can do, and which rules are kept then. late: longer rows of fewer moments
        ts = {0} | {t + i for t, _, _ in theirs for i in (-1, 0, 1, 2, 3)}; last = max(ts); ts = sorted(t for t in ts | {last + 1, last + 2} if t >= 0 and (t > last or not late or any(t == x + 1 for x, _, _ in theirs))); moves = [(t, a, 'Ana') for t in ts for a in self.s.can('Ana')]
        if late and 'earns' in self.s.can('Ana'):          # a long row of the same
            for n in (28, 29, 30):
                for more in [(), *((m,) for m in moves)]:
                    mine = ((last, 'earns', 'Ana'),) * n + more; evs = [*theirs, *mine]
                    if self.s.possible(evs, locked, purse, 'Ana'): yield mine, self.kept(evs, locked, purse)
        for n in range(most + 1):
            for mine in itertools.combinations_with_replacement(moves, n):
                evs = [*theirs, *mine]
                if self.s.possible(evs, locked, purse, 'Ana'): yield mine, self.kept(evs, locked, purse)
    def way_out(self, *a, **k): return next((mine for mine, ks in self.answers(*a, **k) if all(ks)), None)
    def cornered(self, b, l, p):        # the thief wants to do b at 3, which takes something that only Ana can do first. Do the rules leave her no way out?
        s = self.s; theirs = [(3, b, 'the thief')]; moves = [(t, a, 'Ana') for t in (0, 1, 2, 3, 4, 5) for a in s.can('Ana')]
        if s.possible(theirs, l, p) or not all(k or her for k, (_, her) in zip(self.kept(theirs, l, p), s.rules)): return False
        for n in range(6):
            for mine in itertools.combinations(moves, n):
                evs = [*theirs, *mine]; does = s.possible(evs, l, p, 'the thief')
                if not does:
                    if any(m[0] > 2 for m in mine): continue            # what she only does later the thief can wait for
                    evs = mine
                if s.possible(evs, l, p, 'Ana') and all(k or not (her or does) for k, (_, her) in zip(self.kept(evs, l, p), s.rules)): return False
        return any(s.possible([*theirs, *mine], l, p) for n in (1, 2) for mine in itertools.combinations(moves, n))
    def hers(self, i, plays):       # can Ana change whether rule i is kept?
        for evs, l, p in plays[:60]:
            if i in self.free: break
            if len({ks[i] for _, ks in self.answers(evs, l, p, 2)}) > 1: self.free.add(i)
        return i in self.free
    def starts(self):
        s = self.s; given = s.words.count('is locked.') > 0; lock = (True,) if given else (False, True)
        for l in lock:
            for p in itertools.product(*[(n,) if n is not None else (0, 1, 2) for n in s.purse.values()] if s.rich else [(0,), (0,)]): yield l, dict(zip(s.purse, p))
    def plays(self):            # everything the thief can do, with each act once
        acts = self.s.can('the thief')
        for l, p in self.starts():
            for n in range(min(len(acts), 2) + 1):
                for which in itertools.combinations(acts, n):
                    for ts in itertools.product((0, 1, 3), repeat=n):
                        evs = [(t, a, 'the thief') for t, a in zip(ts, which)]
                        if self.s.possible(evs, l, p): yield evs, l, p
def trial(rng, n, end):
    s = Story(rng); j = Judge(s); said, h, core = solve.trap(j.d, j.fs, ['Ana'], 1, 5); n[said] += 1
    if said == 'unknown': return
    def fail(why, evs, locked, purse, *x): return s.text, 'clash says %s, but %s' % (said, why), 'the door is%s locked at the start. %s' % ('' if locked else ' not', purse if s.rich else ''), *['%s %s at %d' % (who, a, t) for t, a, who in sorted(evs)], *x
    theirs_kept = lambda evs, l, p: all(k or mine for k, (_, mine) in zip(j.kept(evs, l, p), s.rules))
    if said == 'clash':
        evs = [(e.start[0], next(a for a in ACTS if ACTS[a][1] == e.kind), e.roles[j.d.words.verb_of[e.kind].subject]) for e in h.events]; j.more = {x: k for x, k in h.things.items() if x not in j.d.words.names}; l = h.holds(('locked', DOOR, None), 0); p = {x: h.amounts.get(('purse', x), 0) for x in (*s.purse, *(x for x, k in j.more.items() if k != ('door',)))}
        if not s.possible(evs, l, p): return fail("the thief can't do this", evs, l, p)
        if not theirs_kept(evs, l, p): return fail('this breaks a rule that is only about the thief', evs, l, p)
        if (out := j.way_out(evs, l, p, 3) or j.way_out(evs, l, p, 0, late=True)) is not None: return fail('Ana can keep the rules', evs, l, p, 'the way out: %s' % (out,))
        return
    if said == 'none':
        for l, p in j.starts():
            for b in s.can('the thief'):
                if (s.acts[b][1] or b == 'pays') and j.cornered(b, l, p): return fail('Ana has to let the thief do this, and then has no way out', [(3, b, 'the thief')], l, p)
    plays = list(j.plays()); rng.shuffle(plays); stop = min(end, time.time() + 3)
    for evs, l, p in plays:
        if time.time() > stop: break
        if not theirs_kept(evs, l, p): continue
        n['histories of the thief'] += 1
        if said == 'stuck':
            if all(map(any, zip(*(ks for _, ks in j.answers(evs, l, p, 2))))): return fail('each rule can be kept here', evs, l, p)
        elif j.way_out(evs, l, p, 4) is None and j.way_out(evs, l, p, 6, late=True) is None and all(any(ks[i] for _, ks in j.answers(evs, l, p, 2)) or j.hers(i, plays) for i in range(len(j.fs))): return fail('Ana has no way out', evs, l, p)
def work(args):
    seed, seconds = args; rng = random.Random(seed); n = collections.Counter(); bad = []; end = time.time() + seconds
    while time.time() < end:
        state = rng.getstate()
        try: b = trial(rng, n, end)
        except Exception: b = (traceback.format_exc()[-900:], 'crash')
        if b: bad.append(b)
        rng.setstate(state); rng.random(); rng = random.Random(rng.getrandbits(60)); n['stories'] += 1
    return n, bad
if __name__ == '__main__':
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 20; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    with multiprocessing.get_context('fork').Pool(CPUS) as pool: out = pool.map(work, [(seed * 100 + i, secs) for i in range(CPUS)], 1)
    n = sum((x[0] for x in out), collections.Counter()); bad = [b for x in out for b in x[1]]
    print(', '.join('%s: %d' % x for x in n.items())); print(len(bad), 'wrong'); one = collections.defaultdict(list)
    for b in sorted(bad, key=lambda b: len(b[0])): one[b[1]].append(b)
    for b in [b for bs in one.values() for b in bs[:3]]: print('-', *b, sep='\n    ')
    much = n['stories'] > 200 and n['unknown'] > MANY * n['stories']; print('too many of them are unknown') if much else None; sys.exit(bool(bad or much))
