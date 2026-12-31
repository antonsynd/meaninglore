"""Things that hold for a while, against checks written by hand. The checks replay the events into a list of snapshots, one per
moment; the evaluator in model.py works with spans instead.      python3 tests/test_states.py [histories] [seed]"""
import sys, os, random, collections
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE)]
from meaninglore import Document, read
from meaninglore.model import Event
from words import HOUSE
PEOPLE = ['Ana', 'the thief', 'g1']; GUARDS = ['Ana', 'g1']; DOORS = ['d1', 'd2']; ROOMS = ['the vault', 'the kitchen']
class World:
    """points: [(what, who, thing)], point i happens at i+1. snap[i]: what is so after i points"""
    def __init__(self, rng):
        self.locked0 = {d for d in DOORS if rng.random() < .5}; self.awake0 = {p for p in PEOPLE if rng.random() < .5}; self.at0 = {p: rng.choice(ROOMS) for p in PEOPLE if rng.random() < .5}; self.points = []; self.purse0 = {p: rng.choice((0, 1, 2, 5)) for p in [*PEOPLE, 'the baker']}; self.tall = {p: rng.choice((160, 165, 170)) for p in PEOPLE}
        for _ in range(rng.randint(1, 9)):
            x = rng.choice(['lock', 'unlock', 'open', 'enter', 'enter', 'leave', 'wake', 'night', 'night', 'pay', 'pay', 'find', 'squander'])
            if x == 'night': self.points.append(('dusk' if not self.open_night() else 'dawn', None, None))
            elif x == 'pay': self.points.append((x, rng.choice(PEOPLE), (rng.choice(PEOPLE), rng.choice((1, 2, 5)))))
            elif x in ('find', 'squander'): self.points.append((x, rng.choice(PEOPLE), 'the vault'))
            else: self.points.append((x, rng.choice(PEOPLE), rng.choice(DOORS if x in ('lock', 'unlock', 'open') else ROOMS if x != 'wake' else PEOPLE)))
        if self.open_night(): self.points.append(('dawn', None, None))
        locked, awake, at = set(self.locked0), set(self.awake0), dict(self.at0); purse = dict(self.purse0); self.snap = [(set(locked), set(awake), dict(at), dict(purse))]
        for x, who, y in self.points:
            if x == 'lock': locked.add(y)
            if x == 'unlock': locked.discard(y)
            if x == 'wake': awake.add(y)
            if x == 'enter': at[who] = y
            if x == 'leave' and at.get(who) == y: del at[who]
            if x == 'pay': purse[who] -= y[1]; purse[y[0]] += y[1]
            if x == 'find': purse[who] += 2
            if x == 'squander': purse[who] = 1
            self.snap.append((set(locked), set(awake), dict(at), dict(purse)))
    def open_night(self): return sum(x[0] == 'dusk' for x in self.points) > sum(x[0] == 'dawn' for x in self.points)
    def nights(self): return list(zip([i + 1 for i, x in enumerate(self.points) if x[0] == 'dusk'], [i + 1 for i, x in enumerate(self.points) if x[0] == 'dawn']))
    def did(self, x): return [(i + 1, who, y) for i, (z, who, y) in enumerate(self.points) if z == x]
    def history(self, d):
        verb = dict(lock='locking', unlock='unlocking', open='opening', enter='entry', leave='departure', wake='waking', pay='payment', find='find', squander='squandering'); part = lambda x, y: dict(of=y[0]) if x == 'pay' else dict(of='the coin', **{'in': y} if x == 'find' else {}) if x in ('find', 'squander') else dict(of=y); ev = [Event('e%d' % i, verb[x], (i + 1, 0), None, None, by=who, **part(x, y)) for i, (x, who, y) in enumerate(self.points) if x in verb]
        ev += [Event('n%d' % a, 'story night', (a, 0), (b, 0)) for a, b in self.nights()]; d.begin = [('locked', x, None) for x in self.locked0] + [('awake', p, None) for p in self.awake0] + [('in', p, r) for p, r in self.at0.items()]
        return d.run(ev, {'g1': ('guard',), 'd1': ('door',), 'd2': ('door',)}, amounts={**{('purse', p): n for p, n in self.purse0.items()}, **{('height', p): n for p, n in self.tall.items()}, **{('worth', 'e%d' % i): y[1] for i, (x, _, y) in enumerate(self.points) if x == 'pay'}})
during = lambda w: [(a, b, w.snap[a:b]) for a, b in w.nights()]          # the snapshots from just after the start to just before the end
CHECKS = {
 "Every door must always be locked.": lambda w: all(s[0] == set(DOORS) for s in w.snap),
 "The thief must never be in the vault.": lambda w: all(s[2].get('the thief') != 'the vault' for s in w.snap),
 "Every door must be locked throughout every story night.": lambda w: all(s[0] == set(DOORS) for _, _, ss in during(w) for s in ss),
 "Throughout every story night, at least 1 guard must be awake.": lambda w: all(any(g in s[1] for g in GUARDS) for _, _, ss in during(w) for s in ss),
 "There must be a guard that is always awake.": lambda w: any(all(g in s[1] for s in w.snap) for g in GUARDS),
 "At every moment, at least 1 guard must be awake.": lambda w: all(any(g in s[1] for g in GUARDS) for s in w.snap),
 "At some moment during every story night, at least 2 guards must be awake.": lambda w: all(any(set(GUARDS) <= s[1] for s in ss) for _, _, ss in during(w)),
 "The thief must not be in the vault at any moment during any story night.": lambda w: not any(s[2].get('the thief') == 'the vault' for _, _, ss in during(w) for s in ss),
 "At the end of every story night, every door must be locked.": lambda w: all(w.snap[b - 1][0] == set(DOORS) for _, b in w.nights()),
 "At the start of every story night, there must be a guard in the vault.": lambda w: all(any(w.snap[a][2].get(g) == 'the vault' for g in GUARDS) for a, _ in w.nights()),
 "When a story night starts, every door must already be locked.": lambda w: all(w.snap[a - 1][0] == set(DOORS) for a, _ in w.nights()),
 "When a story night ends, the thief must then be awake.": lambda w: all('the thief' in w.snap[b][1] for _, b in w.nights()),
 "When a character opens a door, the door must not already be locked.": lambda w: all(y not in w.snap[i - 1][0] for i, _, y in w.did('open')),
 "When a character enters a room, the character must already be awake.": lambda w: all(p in w.snap[i - 1][1] for i, p, _ in w.did('enter')),
 "When the thief enters a room, Ana must then be in the vault.": lambda w: all(w.snap[i][2].get('Ana') == 'the vault' for i, p, _ in w.did('enter') if p == 'the thief'),
 "When a character leaves a room, the character must not already be in the kitchen.": lambda w: all(w.snap[i - 1][2].get(p) != 'the kitchen' for i, p, _ in w.did('leave')),
 "When the thief leaves the vault, the thief must not then be in the kitchen.": lambda w: all(w.snap[i][2].get('the thief') != 'the kitchen' for i, p, r in w.did('leave') if p == 'the thief' and r == 'the vault'),
 "When the thief enters a room, the thief must then be in the vault.": lambda w: all(r == 'the vault' for _, p, r in w.did('enter') if p == 'the thief'),
 "When a character unlocks a door, the door must be locked from the start of a story night until the unlocking.": lambda w: all(any(a < i and all(y in s[0] for s in w.snap[a:i]) for a, _ in w.nights()) for i, _, y in w.did('unlock')),
 "While the thief is in the vault, Ana must be awake.": lambda w: all('Ana' in s[1] for s in w.snap if s[2].get('the thief') == 'the vault'),
 "While the thief is in the vault, Ana must not enter the kitchen.": lambda w: not any(p == 'Ana' and r == 'the kitchen' and w.snap[i - 1][2].get('the thief') == 'the vault' for i, p, r in w.did('enter')),
 "While a door is locked, no character may open it.": lambda w: not any(y in w.snap[i - 1][0] for i, _, y in w.did('open')),
 "Every character that opened a door must be awake at the end of every story night.": lambda w: all(p in w.snap[b - 1][1] for _, p, _ in w.did('open') for _, b in w.nights()),
 # amounts that change, and differences
 "The purse of every character must always be at least 0 euros.": lambda w: all(n >= 0 for s in w.snap for n in s[3].values()),
 "The thief must never be richer than Ana.": lambda w: not any(s[3]['the thief'] > s[3]['Ana'] for s in w.snap),
 "The thief must always be at least 2 euros poorer than Ana.": lambda w: all(s[3]['the thief'] <= s[3]['Ana'] - 2 for s in w.snap),
 "At the end of every story night, the thief must not be more than 1 euro richer than Ana.": lambda w: not any(w.snap[b - 1][3]['the thief'] > w.snap[b - 1][3]['Ana'] + 1 for _, b in w.nights()),
 "When a character pays Ana, Ana must then have a purse of at least 5 euros.": lambda w: all(w.snap[i][3]['Ana'] >= 5 for i, _, y in w.did('pay') if y[0] == 'Ana'),
 "When Ana pays a character, Ana must already be at least 1 euro richer than the character.": lambda w: all(w.snap[i - 1][3]['Ana'] >= w.snap[i - 1][3][y[0]] + 1 for i, p, y in w.did('pay') if p == 'Ana'),
 "While the purse of the thief is less than 2 euros, the thief must not pay any character.": lambda w: not any(p == 'the thief' and w.snap[i - 1][3][p] < 2 for i, p, _ in w.did('pay')),
 "No character may pay the thief with a worth of more than the purse of Ana.": lambda w: not any(y[0] == 'the thief' and y[1] > w.snap[i - 1][3]['Ana'] for i, _, y in w.did('pay')),
 "The total purse of all characters must always be at least 5 euros.": lambda w: all(sum(s[3].values()) + 0 >= 5 for s in w.snap),
 "Throughout every story night, the average purse of all guards must be more than the purse of the thief.": lambda w: all(s[3]['Ana'] + s[3]['g1'] > 2 * s[3]['the thief'] for _, _, ss in during(w) for s in ss),
 "There must be a guard that is always richer than the thief.": lambda w: any(all(s[3][g] > s[3]['the thief'] for s in w.snap) for g in GUARDS),
 "Ana must be at least 5 cm taller than the thief.": lambda w: w.tall['Ana'] >= w.tall['the thief'] + 5,
 "Ana must be exactly 5 cm shorter than the thief.": lambda w: w.tall['Ana'] == w.tall['the thief'] - 5,
}
ASK = {"What is the purse of the thief now?": lambda w: w.snap[-1][3]['the thief'], "What was the purse of Ana at the end of the first story night?": lambda w: [('n%d' % a, w.snap[b - 1][3]['Ana']) for a, b in w.nights()[:1]], "Which characters are at least 1 euro richer than the thief now?": lambda w: sorted(p for p in [*PEOPLE, 'the baker'] if w.snap[-1][3][p] >= w.snap[-1][3]['the thief'] + 1),
 "Who is in the vault now?": lambda w: sorted(p for p, r in w.snap[-1][2].items() if r == 'the vault'), "Which doors are not locked now?": lambda w: sorted(set(DOORS) - w.snap[-1][0]), "How many characters are awake now?": lambda w: len(w.snap[-1][1]),
 "Is every door locked now?": lambda w: w.snap[-1][0] == set(DOORS)}
if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 3000; d = Document(HOUSE); rng = random.Random(int(sys.argv[2]) if len(sys.argv) > 2 else 1); wrong = collections.Counter(); yes = collections.Counter()
    fs = {s: read(d.words, s, None, 'CLAIM').formula for s in CHECKS}; qs = {s: read(d.words, s, None, 'QUESTION') for s in ASK}
    for _ in range(n):
        w = World(rng); d.history = h = w.history(d)
        for s, f in fs.items(): v = h.true(f); yes[s] += v; wrong[s] += v != CHECKS[s](w)
        for s, r in qs.items(): a = d.answer(r); wrong[s] += (sorted(a) if isinstance(a, list) else a) != ASK[s](w)
    for s, c in wrong.items(): c and print('WRONG', c, s)
    lazy = [s for s in fs if yes[s] in (0, n)]; print('%d sentences and %d questions on %d histories, %d wrong%s' % (len(fs), len(qs), n, sum(wrong.values()), '; never changed: %s' % lazy if lazy else '')); sys.exit(bool(sum(wrong.values()) or lazy))
