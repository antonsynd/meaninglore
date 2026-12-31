"""Stories with scenes that can be skipped: the solver looks for a choice of scenes that breaks something, and has to find what the plain
evaluator finds by running every path, with as few scenes skipped.            python3 tests/test_paths.py [stories per process] [seed]"""
import sys, os, re, random, itertools, collections, multiprocessing
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from meaninglore import Document, Refused, Problem
from test_fuzz import Typed
from words import HOUSE, CPUS

WORDS = HOUSE
for a, b in (('noun telling\n', '  needs the teller knows the clue\n'), ('noun opening\n', '  needs the door is not locked\n'), ('noun departure\n', '  needs the character is in the room\n'), ('noun poop\n', 'character recalls opening | noun recall\n  starts the character knows the opening\ncharacter repeats recall | noun repeat\n'),
    ('AMOUNTS\n', 'opening has noise in dB\n'), ('NAMES\n', 'the oak gate, the iron gate: door\n')): WORDS = WORDS.replace(a, a + b)
PEOPLE, ROOMS, SHUT = ('Ana', 'the baker', 'the thief'), ('the vault', 'the kitchen'), ('the oak gate', 'the iron gate')
RULES = '''Every 2 openings of the same door must be at least 2 scenes apart.
Every 2 openings by the same character must be at least 1 scene apart.
Every 2 recalls by the same character must be at least 2 scenes apart.
The noise of the first opening must be at most 3 dB.
Every opening must have a noise of at least 1 dB.
At the end of scene 3, Ana must be in the vault.
The thief must not enter the vault before scene 3.
Ana must enter the vault before scene 4.
At the end of scene 4, the thief must not be in the vault.
The baker must know the letter at the end of scene 4.
No character may open the oak gate more than once.
Every repeat must happen within 2 scenes after its recall.
When a character opens the oak gate, the character must already know the letter.
There must be at least 2 openings.
Every locking must be after an opening.
When the baker opens a door, Ana must already know who opened the oak gate.
Ana must always be in the vault.
The thief must never know that Ana opened the oak gate.
The purse of the thief must always be at least 1 euro.
The thief must never know of any opening.
At the end of scene 2, Ana must know of every opening by the baker.
The thief must be at least 2 euros richer than Ana at the end of scene 3.
When Ana pays a character, Ana must then have a purse of at most 5 euros.
The average purse of all characters must never be more than 4 euros.
While the purse of Ana is less than 2 euros, Ana must not open any door.
The baker must never know any opening of the iron gate.
At the end of scene 5, the baker must know who opened the oak gate.
Between scene 2 and scene 4, the thief must not open any door.
The oak gate must be locked throughout scene 4.
When a character finds the coin, Ana must be in the vault throughout the 2 scenes after the find.
When a character opens a door, the oak gate must be locked throughout the 2 scenes after the opening.
At least 50% of openings must happen after scene 1.
The first opening of the oak gate must happen after scene 1.
The thief must not open any door unless Ana knows the letter.
Exactly 1 character must know the letter at the end of scene 5.'''.split('\n')
def story(rng):
    a, b = rng.sample(PEOPLE, 2); r, d = rng.choice(ROOMS), rng.choice(SHUT)
    return rng.choice(['%s enters %s' % (a, r)] * 3 + ['%s leaves %s' % (a, r), *['%s opens %s' % (a, d)] * 4, '%s locks %s' % (a, d), '%s unlocks %s' % (a, d), '%s tells the letter to %s' % (a, b), '%s tells the letter to %s' % (a, b),
        '%s opens %s with a noise of %d dB' % (a, d, rng.choice((1, 3, 5))), *['%s %s %s' % (a, rng.choice(('recalls', 'recalls', 'knows')), rng.choice(('the opening', 'the first opening', 'the last opening', 'the opening of %s' % d, 'the opening by %s' % b))) for _ in range(4)],
        *['%s pays %s with a worth of %d euros' % (a, b, rng.choice((1, 2, 5)))] * 5, '%s finds the coin in %s' % (a, r), *['%s broods' % a] * 2, *['%s squanders the coin' % a] * 2,
        '%s repeats the %s' % (a, rng.choice(('recall', 'last recall', 'first recall'))), '%s is in %s' % (a, r), '%s is locked' % d, '%s knows the letter' % a, '%s is not in %s' % (a, r)])
CHOICES = ('the roof, the cellar or the front door', 'the rope or the ladder')
def make(rng):
    lines, t = [], 1; marks = ['', '', '(optional) ', '(optional: the well) ', '(optional: the tower) ']; sides = rng.choice([[], ['the roof', 'the cellar'], ['the roof', 'the cellar', 'the rope', 'the ladder'], ['the rope', 'the ladder', 'the ladder']])
    for _ in range(rng.randint(4, 10)):
        t = max(t + (rng.random() < .7) - 2 * bool(sides and rng.random() < .2), 1); mark = rng.choice(marks)          # each side of a choice can count on from what comes before it
        if sides and rng.random() < .55: mark = rng.choice(('', '', mark)) + '(if %s) ' % rng.choice(sides)
        lines.append('%d %s%s' % (t, mark, story(rng)))
    start = [s for s in ('Ana knows the letter', 'the baker knows the letter', 'the oak gate is locked', 'Ana is in the kitchen', 'the thief is in the vault') if rng.random() < .4]
    start += ['the %s of %s is %d %s' % (a, x, rng.choice((1, 2, 5)), u) for a, u, xs in (('height', 'cm', PEOPLE + SHUT), ('price', 'euros', SHUT), ('temperature', '°C', ROOMS), ('warmth', '°C', ROOMS), ('purse', 'euros', PEOPLE)) for x in xs]
    return lines, start
def fails(d):          # what fails on the path that d.history is. A rule about an amount that nobody gave fails too
    rules, d.rules = d.rules, []; out = {*map(d.key, d.reports())}; d.rules = rules; d.missing = set()
    for n in range(1, len(d.rules) + 1):
        try: out |= {*map(d.key, d.reports((None, n)))}
        except Problem: out.add((None, n)); d.missing.add((None, n))
    return out
def choices(lines, cs=CHOICES): cs = [c for c in cs if any('(if %s)' % x in l for x in re.split(', | or ', c) for l in lines)]; return 'CHOICES\n' + '\n'.join(cs) + '\n' if cs else ''
def told(lines, start, rules, cs=CHOICES): return WORDS + 'START\n' + ''.join(x + '\n' for x in start) + choices(lines, cs) + 'SCENES\n' + '\n'.join(lines) + '\nRULES\n' + '\n'.join(rules) + '\n'
def labels_of(d): return [m for m in dict.fromkeys(m for i in sorted(d.marks) for m in sorted(d.marks[i], key=str)) if m[0] != 'if']
def covers(d, what):            # what: where a report holds, as in d.paths(). -> (what has to be skipped, what can be picked)
    sides = [{*m[1:]} for m in what if m[0] == 'if']; return {m for m in what if m[0] != 'if'}, [w for w in itertools.product(*d.choices) if all(s & {*w} for s in sides)]
def fit(lines):                 # without the lines about an opening that have none before them, or several
    while True:
        try: Document(WORDS + choices(lines) + 'SCENES\n' + '\n'.join(lines) + '\n'); return lines
        except Problem as e: i = int(re.match(r'line (\d+)', str(e))[1]) - (WORDS + choices(lines)).count('\n') - 2; lines = lines[:i] + lines[i + 1:]
def work(args):
    seed, many = args; rng = random.Random(seed); n = collections.Counter(); bad = []; w = Document(WORDS + 'SCENES\n1 Ana locks the oak gate\n').words
    for _ in range(many):
        lines, start = make(rng); lines = fit(lines); rules = []
        for s in rng.sample(RULES, 9) + [None] * 4:             # None: one made at random
            try:
                s = s or Typed(rng, w).sentence(); made = s not in RULES; d = Document(WORDS + 'SCENES\n1 Ana locks the oak gate\nRULES\n' + s + '\n')
                if not made and d.problems: bad.append(('refused', s, d.problems[0][2]))
                if d.rules and not d.problems and not s.endswith('?'): rules.append(s)
            except (Refused, Problem, LookupError): n['random sentences refused'] += 1
        built = lambda: told(lines, start, rules)
        try:
            d = Document(built()); wrong = {w for w in sorted(fails(d), key=repr) if rng.random() < .9 or w[0] is None and d.missing}         # most of what fails with every scene in goes, or there is little left for skipping to break
            lines = fit([x for i, x in enumerate(lines) if not {(i, 'need'), (i, 'claim')} & wrong]); rules = [x for i, x in enumerate(rules, 1) if (None, i) not in wrong]
            d = Document(built()); h = d.history; now = sorted(f for f in h.spans if h.holds(f, h.now()) and f[2]); last = max([d.scenes[-1][1]] if d.scenes else [1])      # some of what is so at the end, said there: skipping may undo it
            called = lambda x: 'the opening of %s by %s' % (h.by_id[x].roles['of'], h.by_id[x].roles['by']) if x in h.by_id else x
            lines = fit(lines + ['%d %s' % (last, d.say.fact(p, x, called(y), True)) for p, x, y in rng.sample(now, min(4, len(now)))]); d = Document(built())
        except (Refused, Problem) as e: bad.append(('refused', str(e), built()[len(WORDS):])); continue
        if not d.marks: continue
        if fails(d) and d.missing: continue
        n['stories'] += 1; n['of them with choices'] += bool(d.choices); labels = labels_of(d); usual = d.history; full = set() if d.choices else fails(d); missing = set(); ids = {e.id for e in d.play(()).events}; broken = {}          # broken: what fails -> {(what is picked, what is skipped)}
        for way in itertools.product(*d.choices):
            for k in range(len(labels) + 1):
                for skip in itertools.combinations(labels, k):
                    off = {*skip, *[('if', x) for c, y in zip(d.choices, way) for x in c if x != y]}; d.history = h = d.play(tuple(off)); n['paths'] += 1
                    assert all(x not in ids or x in h.by_id for e in h.events for x in e.roles.values())           # nobody sees an opening that never happened
                    new = fails(d); missing |= d.missing
                    for i, (_, _, _, l) in enumerate(d.scenes):             # a line that names an opening that isn't there
                        if not off & d.marks.get(i, set()) and {x for x in (l[2].values() if l[0] == 'event' else [a[1] for a in l[1][2:4] if a]) if x in ids and x not in h.by_id}: new.add((i, 'need', None))
                    for x in new - full: broken.setdefault(x, set()).add((way, skip))
        d.history = usual; got = {}; whats = {}
        for what, rs in d.paths():
            if what is None: n['given up'] += len(rs); [broken.pop(x, None) for x in rs]; missing |= {*rs}; continue
            skip, ways = covers(d, what)
            for r in rs: whats.setdefault(r, []).append((skip, {*ways})); got.setdefault(d.key(r), set()).update((w, tuple(l for l in labels if l in skip)) for w in ways)
        n['things that fail on some path'] += len(broken); fewest = lambda ps: {w: min(len(s) for v, s in ps if v == w) for w, _ in ps}
        for x, ws in whats.items():
            if any(i != j and a[0] <= b[0] and a[1] >= b[1] for i, a in enumerate(ws) for j, b in enumerate(ws)): bad.append(('%s is reported more often than it has to be: %s' % (x, ws), built()[len(WORDS):]))
        for x in {*broken, *got}:
            a, b = got.get(x, set()), broken.get(x, set()); n['of them only with several skipped'] += min((len(s) for _, s in b), default=0) > 1; n['of them only with something else picked'] += bool(b) and bool(d.choices) and len(fewest(b)) < len([*itertools.product(*d.choices)])
            if x in missing and (d.choices or not a): continue          # the evaluator stops at an amount that nobody gave, also where the rule is kept whatever the amount is
            if not a <= b or fewest(a) != fewest(b): bad.append(('%s: the solver says %s, every path says %s' % (x, a, sorted(b, key=lambda y: len(y[1]))[:9]), built()[len(WORDS):]))
    return n, bad
if __name__ == '__main__':
    try: import z3
    except ImportError: print('z3-solver is not installed, so nothing was tried'); sys.exit()
    many = int(sys.argv[1]) if len(sys.argv) > 1 else 40; seed = int(sys.argv[2]) if len(sys.argv) > 2 else 0
    with multiprocessing.get_context('fork').Pool(CPUS) as pool: out = pool.map(work, [(seed * 100 + i, many) for i in range(CPUS)])
    n = sum((x[0] for x in out), collections.Counter()); bad = sorted((b for x in out for b in x[1]), key=lambda b: len(str(b)))
    for k, v in n.items(): print('%7d %s' % (v, k))
    print(len(bad), 'wrong')
    for b in bad[:4]: print('-', *b, sep='\n')
    sys.exit(bool(bad))
