"""A document: a word list, starting facts, rules, scenes and questions in one text, and the reports on it.

    sections   KINDS NAMES EVENTS STATES FIXED AMOUNTS   START   RULES   SCENES (or STEPS, DAYS)   QUESTIONS
A log can stand in for the scenes: one JSON object per line, {"event": "answer", "t": 120, "by": "server", "of": "r1", "id": "a1"}."""
import json, math, re
from fractions import Fraction
from .words import Words, Problem, Refused, an, exact, number
from .reading import Chart, build, read, split, explain, not_too_long
from .model import History, Event, INF
from .meaning import Drop
from .resolve import sub
from .say import Say

WORD_SECTIONS = ('KINDS', 'NAMES', 'EVENTS', 'STATES', 'FIXED', 'AMOUNTS'); LINES = ('SCENES', 'STEPS', 'DAYS')
class Document:
    def __init__(self, text, log=None):
        parts = {}; section = None; ws = []
        for no, raw in enumerate(text.split('\n'), 1):
            line = raw.split('#')[0].rstrip()
            if re.fullmatch('[A-Z]+', line.strip()):
                section = line.strip()
                if section not in WORD_SECTIONS + LINES + ('START', 'RULES', 'QUESTIONS'): raise Problem('line %d: unknown section %s' % (no, section))
            elif line.strip():
                if not section: raise Problem('line %d: start with a section such as KINDS' % no)
                parts.setdefault(section, []).append((no, line))
            ws.append(raw if section in WORD_SECTIONS else '')      # the word list keeps its line numbers
        self.words = w = Words('\n'.join(ws)); self.say = Say(w); self.told = None         # told: the lines of the story so far
        for k in LINES:
            if k in parts:
                if w.unit: raise Problem('use only one of SCENES, STEPS and DAYS')
                w.unit = k[:-1].lower(); w.forms['Unit'] = {(w.unit,): [1], (w.unit + 's',): [1], **({('week',): [7], ('weeks',): [7]} if k == 'DAYS' else {})}      # seconds mean nothing here
        self.effects = {v.kind: [(k, f) for k, t, no in v.effects for f in self.at(no, lambda: self.facts(t, v, k))] for v in w.verbs.values()}
        self.rules = []; self.questions = []; self.problems = []; self.notes = []
        for no, s in self.sentences(parts.get('RULES', [])):
            try: notes = []; self.rules.append((no, s, read(w, s, notes, 'CLAIM').formula)); self.notes += [(no, s, n) for n in notes]
            except Refused as e: self.problems.append((no, s, str(e)))
        for no, s in self.sentences(parts.get('QUESTIONS', [])):
            try: r = read(w, s, None, 'QUESTION'); self.questions.append((no, s, r))
            except Refused as e: self.problems.append((no, s, str(e)))
        first = [(no, f) for no, line in parts.get('START', []) for f in self.at(no, lambda: self.facts(re.sub(r'(?i)^\s*at the start, ', '', line), None, 'start'))]
        self.start = [f for _, f in first if f[0] != 'amount'] if 'START' in parts and not (first and all(f[0] == 'amount' for _, f in first)) else None; self.sizes = [(no, *f[1:]) for no, f in first if f[0] == 'amount']       # sizes: (line, amount, who, number)
        self.begin = []         # more facts to start from, already spelled out
        self.scenes = self.told = []; last = -INF; self.optional = {}; self.skip = ()         # optional: {place in the list: its label, or its line if it has none}
        for no, line in [x for k in LINES for x in parts.get(k, [])]:
            m = re.match(r'\s*(\d+)[.:]?\s+(.*)', line)
            if not m: raise Problem("line %d: start with a number: '4  the baker opens the door'" % no)
            if int(m[1]) < last: raise Problem('line %d: %s %s comes after %s %s' % (no, w.unit, last, w.unit, m[1]))
            last = int(m[1]); o = re.match(r'(?i)\(optional(?:: *([^()]+?))? *\) *(.*)', m[2]); text = o[2] if o else m[2]; self.label = o and (next((l for l in self.optional.values() if isinstance(l, str) and l.lower() == o[1].lower()), o[1]) if o[1] else (no,))      # an unnamed one goes by its line in the file
            if o is None and re.match(r'(?i)\(optional', m[2]): raise Problem("line %d: write '(optional)' in front, or '(optional: the well)' with a name that can't have brackets in it. Scenes with the same name are skipped together" % no)
            new = [(no, last, text, l) for l in self.at(no, lambda: self.line(text))]; self.optional.update({len(self.scenes) + i: self.label for i in range(len(new)) if o}); self.scenes += new
        if log is not None and self.scenes: raise Problem('this file has its own %ss, so it takes no log' % w.unit)
        self.history = self.load(log) if log is not None else self.play()
    def at(self, no, f):
        try: return f()
        except (Refused, Drop) as e: raise Problem('line %d: %s' % (no, e)) from None
    def sentences(self, lines):
        no0 = None; buf = ''
        for no, line in lines:
            no0 = no0 or no; buf = (buf + ' ' + line.strip()).strip()
            if buf[-1] in '.?': yield no0, buf; buf = ''; no0 = None
        if buf: raise Problem('line %d: this has no full stop' % no0)

    # ---- lines of a story
    @not_too_long
    def parse(self, text, start):
        toks, _ = split(text.rstrip('.')); toks = toks[:-1]; ts = Chart(self.words, toks).trees(start)
        out = list({repr(b): b for b in (build(t) for t in ts)}.values())
        if not out: raise Refused(explain(self.words, toks, start))
        return out
    def one(self, options, f):
        good = []; bad = []
        for o in options:
            try: g = f(o)
            except Drop as e: bad.append(e); continue
            if g not in good: good.append(g)
        if not good: raise next((e for e in bad if not e.vague), bad[0])
        if len(good) > 1: raise Refused('this can be read in %d ways' % len(good))
        return good[0]
    def who(self, d, verb=None, ks=None):    # ks: the kinds that can be there, if they are known -> ('name', n), ('role', r) or ('every'|'any'|'no', kind)
        if d[0] == 'name':
            if verb and any(d[1].lower() == 'the ' + k for ks in verb.roles.values() for k in ks): raise Refused("'%s' is a name, and could also be the %s in this event. Give one of them another name" % (d[1], d[1][4:]))
            return d[:2]
        if d[0] in ('every', 'any', 'no'): return d
        if d[0] == 'ref' and verb and d[1] == verb.kind: return ('self',)          # "character opens door | noun opening", "starts the character knows the opening"
        if d[0] == 'past': return self.earlier(*d[1:], ks)
        if d[0] == 'ref' and verb:
            rs = [r for r in verb.roles if verb.names[r] == d[1]] or [r for r in verb.roles if not verb.names[r] and verb.roles[r] == (d[1],)] or [r for r in verb.roles if verb.roles[r] == (d[1],)]
            if len(rs) == 1: return ('role', rs[0])
            raise Drop("'the %s' could be %d things in this event. Name the roles: 'teller (character)'" % (d[1], len(rs)) if rs else "this event has no %s" % d[1])
        raise Drop("say who or what by name", vague=True)
    def hangs_on(self, i):      # the marks that can take scene i out of the story
        return set([self.optional[i]] if i in self.optional else []).union(*map(self.hangs_on, self.about(i)))
    def earlier(self, k, noun, roles, ks):   # "the opening of the vault": the one event before this line that it can be
        w = self.words; noun = noun[0]
        if self.told is None or not w.is_a(noun, 'event'): raise Drop("say who or what by name", vague=True)
        if ks and not any(w.fits((x,), ks) for x in w.kinds if w.is_a(x, noun)): raise Drop("the word list wants %s there, and not %s" % (w.kinds_text(ks), an(noun)))
        hits = []
        for i, (_, _, _, l) in enumerate(self.told):
            v = l[0] == 'event' and w.verbs[l[1]]
            if v and w.is_a(v.kind, noun) and all(l[2].get('of' if p == 'by' and 'by' not in v.roles else p) == self.who(d)[1] for p, d in roles): hits.append(i)
        for p, _ in roles:
            if not any(w.is_a(k, noun) and (p in v.roles or p == 'by') for k, v in w.verb_of.items()): raise Drop("the word list doesn't give %s a '%s ...'" % (an(noun), p))
        sure = lambda i: self.hangs_on(i) <= {self.label}
        if k and not all(map(sure, hits[-1:] if k < 0 else hits[:k])): raise Refused("some of those can be skipped, so 'the %s %s' isn't always the same one. Say who or what instead" % ('last' if k < 0 else 'first' if k == 1 else '%d.' % k, noun))
        if k: hits = hits[-1:] if k < 0 else hits[k - 1:k]
        if not hits: raise Drop("nothing before this line is %s" % ('that ' + noun if roles or k else an(noun)))
        if len(hits) > 1:
            say = ["'the %s ...'" % x for x, i in (('first', hits[0]), ('last', hits[-1])) if sure(i)]; same = all(self.told[i][3][2] == self.told[hits[0]][3][2] for i in hits)
            say = 'Say ' + ' or '.join(say) + ('' if same else ', or add who or what') if say else 'Add who or what' if not same else "They are the same but for the scene, and can be skipped. Give this line the mark of the one you mean, and say 'the first ...' or 'the last ...'"
            raise Refused("'the %s' could be %d things: %s. %s" % (noun, len(hits), ', '.join('%s %d' % (w.unit, self.told[i][1]) for i in hits), say))
        return ('name', self.id_of(hits[0]))
    def id_of(self, i): return '%s #%d' % (self.words.verbs[self.told[i][3][1]].kind, i)         # no name can have a '#' in it
    def kinds_of(self, n): return self.words.kinds_of(n) or next(((self.words.verbs[l[3][1]].kind,) for i, l in enumerate(self.told or ()) if l[3][0] == 'event' and self.id_of(i) == n), ())
    def kinds(self, x, verb): return (verb.kind,) if x[0] == 'self' else self.kinds_of(x[1]) if x[0] == 'name' else verb.roles[x[1]] if x[0] == 'role' else ('claim',) if x[0] == 'that' else (x[1],)
    def each(self, d):              # "Ana and the thief": what a line says is so of each of them
        if not d or d[0] != 'list': return [d]
        if len(set(x[:2] if x[0] in ('name', 'ref', 'every', 'any', 'no') else self.who(x) for x in d[1:])) < len(d) - 1: raise Refused('this names the same one twice')
        return d[1:]
    def split(self, o, verb, use):
        if o[0] == 'amount': return self.sized(o, use)
        x, p, y, yes = o; xs, ys = self.each(x), self.each(y); many = [(a, p, b, yes) for a in xs for b in ys]
        if len(many) > 1 and (not yes or any(d and d[0] == 'no' for d in (*xs, *ys))): raise Refused("'not' or 'no' with 'and' can mean neither, or not both together. Write one line for each")
        if len(xs) > 1 < len(ys): raise Refused("two lists can mean each with each, or one with one. Write one line for each of the first")
        return [self.plain(self.settle(m, verb), use) for m in many]
    def facts(self, text, verb=None, use='needs'): return self.one(self.parse(text, 'FACT'), lambda o: self.split(o, verb, use))
    def sized(self, o, use):        # "Ana and the thief have a height of 170 cm"
        _, d, name, n = o; a = self.words.amounts[name]; n = self.value(name, n); out = []
        if use != 'start': raise Refused("an amount never changes, so say the %s once, under START" % name)
        for x in map(self.who, self.each(d)):
            if x[0] in ('any', 'no'): raise Refused("say 'every', or give a name")
            if not self.words.fits(self.kinds(x, None), a.kinds): raise Drop("the word list doesn't give %s a %s: %s has one" % (self.words.kinds_text(self.kinds(x, None)), name, self.words.kinds_text(a.kinds)))
            if self.words.is_a(self.kinds(x, None)[0], 'event'): raise Refused("say the %s of an event where it happens, not under START" % name)
            out.append(('amount', name, x, n))
        return out
    def value(self, name, n):
        a = self.words.amounts[name]
        if n[2] != a.dim: raise Refused("the word list gives '%s' %s" % (name, self.words.measured_in(a)))
        if low := a.too_low(n[1]): raise Refused(low)
        return n[1]
    def plain(self, f, use):
        """A fact with 'every', 'any' or 'no' in it as one fact for each of them, or a reason why it can't be. use: start, starts, ends or needs"""
        fixed, p, x, y, yes = f; ds = [d[0] for d in (x, y) if d and d[0] in ('every', 'any', 'no')]
        if fixed and use in ('starts', 'ends'): raise Refused("the word list says '%s' never changes, so nothing starts or ends it. Move it to STATES if it can change" % p)
        if 'no' in ds:
            if ds != ['no'] or not yes: raise Refused("say it with 'not' and 'any', and only one of each")
            yes = False; x, y = [('any', d[1]) if d and d[0] == 'no' else d for d in (x, y)]
        elif use == 'start' and not fixed and any(d and d[0] == 'every' and self.words.is_a(d[1], 'event') for d in (x, y)): raise Refused("nothing has happened yet at the start. Let an event start this")
        elif not yes and 'every' in ds: raise Refused("'not' with 'every' can mean none, or not all. Say 'any' for none")
        elif yes and 'any' in ds and use != 'ends': raise Refused("'any' here can mean some or every. Say 'every', or give a name")
        if not yes and use != 'needs': raise Refused("a fact doesn't hold until something starts it, so leave this out" if use == 'start' else "say what the event %s without 'not' or 'no'" % ('ends' if use == 'starts' else 'starts'))
        return fixed, p, x, y, yes
    def settle(self, o, verb):
        d, p, y, yes = o; w = self.words; fixed = p in w.fixed; sigs = (w.fixed if fixed else w.states)[p]; x = self.who(d, verb, tuple(k for a, _ in sigs for k in a))
        if y: y = ('that', y[2], *self.settle(y[1:], verb)[2:]) if y[0] == 'that' else self.who(y, verb, tuple(k for _, b in sigs if b and b != 'claim' for k in b))
        kx, ky = self.kinds(x, verb), self.kinds(y, verb) if y else None
        if not w.takes((w.fixed if fixed else w.states)[p], kx, ky, w.fits):
            raise Drop("the word list doesn't let %s be '%s'%s" % (w.kinds_text(kx), p, ' with ' + w.kinds_text(ky) if y else ''))
        return (fixed, p, x, y, yes)
    def ground(self, f, ev, h):     # one fact for everything that 'every ...' or 'any ...' stands for
        def each(x):
            if x is None: return [None]
            if x[0] == 'name': return [x[1]]
            if x[0] == 'self': return [ev.id]
            if x[0] == 'role': return [ev.roles[x[1]]]
            if x[0] == 'that': return [('that', x[1], a, b, x[-1]) for a in each(x[2]) for b in each(x[3])]
            return h.domain(x[1])
        return [(f[1], a, b) for a in each(f[2]) for b in each(f[3])]
    def line(self, text):           # -> [what it says], once for each subject
        def make(o):
            if o[0] == 'fact': return [('fact', f) for f in self.split(o[1], None, 'needs')]
            return [event(s, *o[2:]) for s in self.each(o[1])]
        def event(s, b, obj, pps):
            v = self.words.verbs[b]; sizes = {}
            for p, n in pps:
                if p[0] == 'amt':
                    if not self.words.fits((v.kind,), self.words.amounts[p[1]].kinds): raise Drop("the word list doesn't give %s a %s" % (an(v.noun or b), p[1]))
                    if p[1] in sizes: raise Refused('this gives the %s twice' % p[1])
                    sizes[p[1]] = self.value(p[1], n)
            pps = tuple(x for x in pps if x[0][0] != 'amt')
            for i, (p, d) in enumerate(((None, obj), *pps)):
                if d and d[0] == 'list':
                    for x in self.each(d): event(s, b, x if not i else obj, tuple((q, x if j == i else e) for j, (q, e) in enumerate(pps, 1)))      # if one of them can't be there, it's no list
                    raise Refused("'and' after the verb can mean one %s or several. Write one line for each" % (v.noun or b))
            roles = {v.subject: self.who(s, None, v.roles[v.subject])[1]}
            if obj: roles['of'] = self.who(obj, None, v.roles.get('of'))[1]
            for p, d in pps:
                if p not in v.roles or p in roles: raise Drop("the word list doesn't give '%s' a '%s ...'" % (b, p))
                roles[p] = self.who(d, None, v.roles[p])[1]
            for r, ks in v.roles.items():
                if r not in roles: raise Drop("say '%s ...' too: the word list wants %s there" % (r, self.words.kinds_text(ks)))
                if not self.words.fits(self.kinds_of(roles[r]), ks): raise Drop("the word list wants %s there, and %s is %s" % (self.words.kinds_text(ks), roles[r], self.words.kinds_text(self.kinds_of(roles[r]))))
            return ('event', b, roles, sizes)
        return self.one(self.parse(text, 'LINE'), make)

    # ---- histories
    def about(self, i):         # the earlier scenes that line i names something from
        l = self.scenes[i][3]; xs = l[2].values() if l[0] == 'event' else [a[1] for a in l[1][2:4] if a and a[0] == 'name']; return [j for j in range(i) if self.scenes[j][3][0] == 'event' and self.id_of(j) in xs]
    def left_out(self, skip):   # the lines that aren't played: nobody sees an opening that never happened
        out = set()
        for i in range(len(self.scenes)):
            if i in self.optional and self.optional[i] in skip or skip and out.intersection(self.about(i)): out.add(i)
        return out
    def play(self, skip=None):  # skip: the labels of the optional scenes that are left out
        out = self.left_out(self.skip if skip is None else skip)
        w = self.words; events = [Event(self.id_of(i), w.verbs[l[1]].kind, (t, i), (t, i + .5) if w.is_a(w.verbs[l[1]].kind, 'lasting event') else None, i, **l[2]) for i, (_, t, _, l) in enumerate(self.scenes) if l[0] == 'event' and i not in out]
        return self.run(events, amounts={(a, e.id): n for e in events for a, n in self.scenes[e.line][3][3].items()})
    def run(self, events, things=None, fixed=(), amounts=()):
        h = History(self.words, things, events, fixed, self.begin, amounts); h.given = set(); h.told = set()       # given, told: what START says
        for no, a, x, n in self.sizes:
            for _, y, _ in self.ground((None, a, x, None), None, h):
                if h.amounts.setdefault((a, y), n) != n: raise Problem("line %d: %s has a different %s elsewhere" % (no, y, a))
                h.told.add((a, y))
        for f in self.start or ():
            for g in self.ground(f, None, h): h.given.add(g); h.assume(g, f[0])
        for e in sorted(h.events, key=lambda e: e.end):         # what an event starts or ends counts from its end
            for want in ('ends', 'starts'):         # an ending comes before a start
                for k, f in self.effects.get(e.kind, ()):
                    if k == want:
                        for g in self.ground(f, e, h): (h.begin if k == 'starts' else h.finish)(g, e.end)
        return h
    def load(self, log):
        """log: lines of JSON. {"event": noun, "t": ms, "end": ms, "id": ..., role: id, ...}, {"thing": id, "kind": ...} or {"fact": "has", "of": [a, b]}"""
        w = self.words; rows = []; things = {}; guessed = set(); events = []; fixed = set(); amounts = {}; nouns = {v.noun or v.base: v.kind for v in w.verbs.values()}; ids = {n: 'a name in the word list' for n in w.names}
        for i, l in enumerate(log):
            if not l or isinstance(l, str) and not l.strip(): continue
            try: row = json.loads(l) if isinstance(l, str) else dict(l)
            except (ValueError, TypeError): raise Problem('log line %d is not JSON' % (i + 1)) from None
            if not isinstance(row, dict) or not any(k in row for k in ('event', 'thing', 'fact')): raise Problem('log line %d: say "event", "thing" or "fact"' % (i + 1))
            rows.append((i, row))
        def wrong(i, why, *x): raise Problem('log line %d: %s' % (i + 1, why % x))
        def named(i, x):                # an id as it is written in the word list, wherever in the log it stands
            if isinstance(x, bool) or not isinstance(x, (str, int, float)): wrong(i, '%s is not an id', json.dumps(x))
            x = str(x); return 'the ' + x if x not in w.names and 'the ' + x in w.names else x
        def add(i, id):
            id = named(i, id)
            if id in ids: wrong(i, "the id '%s' is taken by %s", id, ids[id])
            ids[id] = 'log line %d' % (i + 1); return id
        def number(i, row, k):
            if isinstance(row.get(k), bool) or not isinstance(row.get(k), (int, float)) or not math.isfinite(row[k]) or row[k] != int(row[k]): wrong(i, '"%s" has to be a whole number of ms', k)
            return int(row.pop(k))
        def who(i, x, ks):              # the thing meant by x, which has to be one of ks. One that nothing else describes is what its role asks for
            x = named(i, x)
            if x not in ids:
                if len(ks) > 1 or w.is_a(ks[0], 'event'): wrong(i, "nothing in the log has the id '%s'", x)
                ids[x] = 'log line %d' % (i + 1); things[x] = ks; guessed.add(x)
            has = w.names.get(x) or things.get(x) or made[x]
            if not w.fits(has, ks):
                if x not in guessed or len(ks) > 1 or w.is_a(ks[0], 'event'): wrong(i, 'the word list wants %s there, and %s is %s', w.kinds_text(ks), x, w.kinds_text(has))
                things[x] = (*has, *ks)
            return x
        def size(i, id, a, x):          # an amount, in the unit that the word list gives it
            if isinstance(x, bool) or not isinstance(x, (int, float)) or not math.isfinite(x): wrong(i, '"%s" has to be a number%s', a.name, a.unit and ' of ' + a.unit or '')
            x = exact(str(x)) * a.scale
            if low := a.too_low(x): wrong(i, '%s', low)
            if amounts.setdefault((a.name, id), x) != x: wrong(i, '%s has two different %ss', id, a.name)
        def sizes(i, id, ks, row):
            for a in w.amounts.values():
                if a.name in row and w.fits(ks, a.kinds): size(i, id, a, row.pop(a.name))
        for i, row in rows:
            if 'thing' in row:
                ks = tuple(k.strip() for k in str(row.get('kind', '')).split(',')); bad = [k for k in ks if k not in w.kinds or w.is_a(k, 'event')]
                if bad: wrong(i, "'%s' is not a kind of thing in the word list", bad[0])
                id = add(i, row['thing']); things[id] = ks; sizes(i, id, ks, row)
                for a in w.amounts:
                    if a in row: wrong(i, "the word list doesn't give %s a %s", w.kinds_text(ks), a)
            if 'event' in row:
                n = str(row.pop('event')); kind = nouns.get(n, n); t = number(i, row, 't')
                if kind not in w.kinds or not w.is_a(kind, 'event'): wrong(i, "'%s' is not an event in the word list", n)
                end = number(i, row, 'end') if 'end' in row else t; roles = w.event_roles.get(kind, {}); one = {'by': 'of'} if 'by' not in roles else {}
                if end < t: wrong(i, 'it ends before it starts')
                if end != t and not w.is_a(kind, 'lasting event'): wrong(i, "the word list doesn't say that %s lasts, so it has no end", an(n))
                if end == t and w.is_a(kind, 'lasting event'): wrong(i, '%s lasts, so give an "end" that is later than "t"', an(n))
                id = add(i, row.pop('id', '%s %d' % (n, i + 1))); sizes(i, id, (kind,), row); got = {one.get(r, r): x for r, x in row.items()}
                for r in got:
                    if r not in roles: wrong(i, "the word list doesn't give '%s' a '%s'", n, r)
                for r, ks in roles.items():
                    if got.get(r) is None: wrong(i, "the word list wants '%s' too: %s", r, w.kinds_text(ks))
                events.append(Event(id, kind, (t, 0), (end, 0), i, **got))
        made = {e.id: (e.kind,) for e in events}
        for e in events: e.roles = {r: who(e.line, x, w.event_roles[e.kind][r]) for r, x in e.roles.items()}
        for i, row in rows:
            if 'fact' in row:
                row['fact'] = str(row['fact']); p = next((b for b, f in w.shape.items() if f and row['fact'] in (f['s'], b)), row['fact']); a = row.get('of'); a = a if isinstance(a, list) else [a]
                if p in w.amounts:
                    if len(a) != 1 or 'is' not in row: wrong(i, 'write it as {"fact": "%s", "of": ..., "is": 5}', p)
                    size(i, who(i, a[0], w.amounts[p].kinds), w.amounts[p], row['is']); continue
                if p not in w.fixed: wrong(i, "'%s' is not under FIXED in the word list%s", p, ". What can change is started by an event, or stands under START" if p in w.states else '')
                sig = [s for s in w.fixed[p] if len(a) == (1 if s[1] is None else 2)]
                if not sig or None in a: wrong(i, "'%s' is about %d things", p, 1 if w.fixed[p][0][1] is None else 2)
                kinds = lambda x: w.names.get(x) or things.get(x) or made.get(x); a = [named(i, x) for x in a]
                sig = [s for s in sig if all(not kinds(x) or x in guessed or w.fits(kinds(x), s[j]) for j, x in enumerate(a))] or sig         # what is known of one end settles the other
                a = [who(i, x, tuple(dict.fromkeys(k for s in sig for k in s[j]))) for j, x in enumerate(a)]
                if not any(all(w.fits(kinds(x), s[j]) for j, x in enumerate(a)) for s in sig): wrong(i, "the word list doesn't let %s '%s' %s", w.kinds_text(kinds(a[0])), p, w.kinds_text(kinds(a[-1])))
                fixed.add((p, a[0], a[1] if len(a) > 1 else None))
        return self.run(events, things, fixed, amounts)

    # ---- reports
    def where(self, line): return '%s %d, %s' % (self.words.unit, self.scenes[line][1], self.scenes[line][2]) if line is not None and line >= 0 and self.scenes else 'log line %d' % (line + 1) if line is not None and line >= 0 else 'the start'
    def ever(self, fact, m): b = self.history.gap(m)[1]; return any(x < b and x < y for x, y in self.history.spans.get(fact, ()))
    def judge(self, fact, m, want): return 'gap' if want and not self.ever(fact, m) else 'contradiction'
    def reports(self, only=None):
        """[(kind, scene line or None, source, fact or None, text)]; source: 'need', 'claim' or the number of a rule. only: the number of the one rule to look at"""
        h = self.history; out = []; seen = set(); ended = {}; began = {}         # moment -> the first event that ends, or starts, just before it
        for e in h.events: ended.setdefault(h.after(e.end), e); began.setdefault(h.after(e.start), e)
        def add(kind, line, source, fact, text):
            if (kind, line, source, fact) not in seen: seen.add((kind, line, source, fact)); out.append((kind, line, source, fact, text))
        def story(fact, m, want):
            f = self.say.fact(fact[0], *[self.words_of(x) for x in fact[1:]], want)
            if want and not self.ever(fact, m):
                later = next((i for i in range(m, h.now() + 1) if h.holds(fact, i)), None); first = later and ended.get(later)
                return '"%s", which %s' % (f, 'first holds after %s' % self.where(first.line) if first else 'never holds')
            prev = next((i for i in range(m, -1, -1) if h.holds(fact, i) == want), None)
            by = prev is not None and ended.get(prev + 1)
            return '"%s", which %s' % (f, 'stopped at %s' % self.where(by.line) if by else 'was never so')
        def verify(f, ev, m, line, source, intro):     # a fact that has to hold at moment m
            for fact in self.ground(f, ev, h):
                if ((fact in h.fixed) if f[0] else h.holds(fact, m)) != f[4]: add('broken' if f[0] else self.judge(fact, m, f[4]), line, source, fact, intro + story(fact, m, f[4]))
        for e in h.events:
            for k, f in self.effects.get(e.kind, ()):
                if k == 'needs': verify(f, e, h.before(e.start), e.line, 'need', "'%s' needs " % self.words.verb_of[e.kind].base)
        gone = self.left_out(self.skip)
        for i, (_, t, _, l) in enumerate(self.scenes):
            if l[0] == 'fact' and i not in gone: verify(l[1], None, h.before((t, i)), i, 'claim', 'this says ')
        for n, (no, s, f) in enumerate(self.rules, 1):
            if only not in (None, n): continue
            for env, leaf, m in self.failures(f, {}, True):
                line = max((h.by_id[x].line for x in env.values() if x in h.by_id), default=None)
                if m in ended or m in began: line = (ended.get(m) or began[m]).line
                if line is None: t = self.deadline(leaf, env); e = ended.get(t) or began.get(t); line = e and e.line        # "before scene 6", "now": the last thing that happened in time
                if leaf[0] == 'holds' and leaf[4][0] in ('v', 'prior', 'post', 'at', 'now'):
                    fact = (leaf[1], h.term(leaf[2], env), leaf[3] and h.term(leaf[3], env)); at = h.moment(leaf[4], env); want = leaf[5]
                    add(self.judge(fact, at, want), line, n, fact, 'rule %d needs %s' % (n, story(fact, at, want)))
                else: add('broken', line, n, tuple(self.words_of(x) for v, x in env.items() if x not in h.by_id and not isinstance(x, int)) or None, 'rule %d is broken%s: %s%s' % (n, self.which(env), s, self.measured(leaf, env)))
        return out
    def paths(self):
        """What goes wrong only when optional scenes are skipped: [(the labels to skip, reports)]. For everything that can fail, one example with the fewest of them"""
        if not self.optional: return []
        try: from . import solve
        except ImportError: raise Problem('scenes that can be skipped need the solver: pip install z3-solver') from None
        line = lambda r: (r[1] if isinstance(r[2], str) else None, r[2]); out = {}; whole = self.history
        for i in range(len(self.scenes)):       # what a line names has to have happened
            for j in self.about(i):
                for l in sorted(self.hangs_on(j) - {self.optional.get(i)}, key=str): out.setdefault((l,), []).append(('gap', i, 'need', None, 'this is about %s, which %s' % (self.words_of(self.id_of(j)), 'is skipped' if self.optional.get(j) == l else 'is left out then')))
        for what, skip in solve.skips(self, set(map(line, self.reports()))):
            if skip is None: out.setdefault(None, []).append(what); continue
            try: self.skip = skip; self.history = self.play(); rs = [r for r in self.reports(what[1] if what[0] is None else 0) if line(r) == what]
            except Problem as e: rs = [('gap', None, what[1], None, str(e))]            # an amount that nobody gave, and that is needed only now
            finally: self.skip = (); self.history = whole
            if rs: out.setdefault(tuple(skip), []).extend(rs)
        return list(out.items())
    def scenes_of(self, label): return "'%s'" % label if isinstance(label, str) else self.where(next(i for i, l in self.optional.items() if l == label))
    def deadline(self, f, env):     # the last moment that counts for a part of a rule, if it names a time outright
        h = self.history; k = f[0]
        def fixed(t): return t[0] in ('unit', 'date') or t[0] == 'edge' and fixed(t[2])
        if k == 'now' or k == 'at' and fixed(f[1]): return h.moment(f, env)
        if k == 'inside' and fixed(f[2][-1]): end = h.span(f[2][-1], env)[1]; return h.before(end if f[2][0] == 'period' else (end[0] + f[2][1], INF))         # some moment in a period, or in the 2 s after something
        if k in ('during', 'overlap', 'before', 'after', 'window'):
            if not fixed(f[2]): return None
            a, b = h.span(f[2], env)
            if k == 'before': return h.before(a)
            if k == 'after' or k == 'window' and f[4] is None and f[5] == 'after': return h.now()
            return h.after(b if k != 'window' else (b[0] + f[4], INF) if f[5] == 'after' else (a[0] - f[3], INF))
        ts = [t for t in (self.deadline(c, env) for c in f[1:] if sub(c)) if t is not None]
        return (max if k == 'or' else min)(ts, default=None)
    def measured(self, f, env):     # the amounts that a broken rule is about
        h = self.history; xs = [(x[1], h.term(x[2], env), h.term(x, env)) for x in f[2:] if x[0] == 'amount'] if f[0] == 'cmp' else []
        if f[0] == 'q' and f[1][0] == 'share': return ' (it is so for %d of %d)' % h.share(f, env)
        if f[0] == 'cmp' and (g := next((x for x in f[2:] if x[0] == 'agg'), None)): n = h.term(g, env); return ' (the %s is %s)' % (g[2], self.words.size(g[1], n)) if n is not None else ' (there is nothing to take the %s of)' % g[2]
        return ' (%s)' % ', and '.join(('%s lasts %s' % (self.words_of(x), self.words.size(a, n)) if a == 'lasts' else 'the %s of %s is %s' % (a, self.words_of(x), self.words.size(a, n))) for a, x, n in xs if n is not None) if xs else ''
    def which(self, env):
        xs = [self.words_of(x) for x in env.values() if not isinstance(x, int)]; return ' for ' + ', '.join(xs) if xs else ''
    def words_of(self, x): return x and self.history.called(x) if x is None or isinstance(x, str) else 'that ' + self.say.fact(x[1], self.words_of(x[2]), self.words_of(x[3]), x[4])
    def failures(self, f, env, want, m=None):
        """Where a rule fails: [(what the variables stand for, the part that fails, moment or None)]"""
        h = self.history; k = f[0]
        if h.true(f, env) == want: return []
        if k == 'not': return self.failures(f[1], env, not want, m)
        if k == 'and' and want or k == 'or' and not want: return [x for c in f[1:] for x in self.failures(c, env, want, m)]
        if k == 'or' and want and (f[1][0] == 'not' or f[-1][0] == 'not' or f[-1][:2] == ('q', 'all')) or k == 'and' and not want and f[-1][:2] == ('q', 'ex'): return self.failures(f[-1], env, want, m)      # the first part only says when the rule counts
        if k == 'q' and (f[1] == 'all' and want or f[1] == 'ex' and not want):
            out = []; before = {}
            if f[3] != 'moment': return [y for x in h.those(f[3], f[2], f[4], env) for y in self.failures(f[5], {**env, f[2]: x}, want, m)]
            for x in range(h.now() + 1):
                g = {**env, f[2]: x}; bad = self.failures(f[5], g, want, x) if h.true(f[4], g) else []
                now = {repr((sorted(i for i in e.items() if i[0] != f[2]), l)): (e, l, x) for e, l, _ in bad}
                out += [now[k] for k in now if k not in before]; before = now         # only when it starts to go wrong
            return out
        return [(env, (*f, want) if k == 'holds' else f, m)]

    # ---- questions
    def ask(self, text): return self.answer(read(self.words, text, None, 'QUESTION'))
    def answer(self, r):
        h = self.history; kind, v = r.ask; f = r.formula
        if kind == 'yes': return h.true(f)
        if kind == 'amount' and f[0] == 'q': return [(x, h.term(f[5][1], {f[2]: x})) for x in h.those(f[3], f[2], f[4], {})]         # two at the same moment are both the first
        if kind == 'amount': return h.term(f[1], {})
        if kind == 'share': return h.share(f, {})
        if kind == 'long': return h.runs(f[5], v)
        hits = [x for x in h.domain(f[3]) if h.true(f[4], {v: x}) and h.true(f[5], {v: x})]
        if kind == 'number': return len(hits)
        if kind == 'when': return [(self.words.unit or 't', h.by_id[x].start[0]) for x in hits]
        return hits
    def answer_text(self, r):
        a = self.answer(r)
        if a is True or a is False: return 'yes' if a else 'no'
        if isinstance(a, list) and r.ask[0] == 'amount': n = r.formula[5][1][1]; return ', '.join(self.words.size(n, y) + (' (%s)' % self.words_of(x) if len(a) > 1 else '') for x, y in a if y is not None) or 'none'
        if r.ask[0] == 'amount': t = r.formula[1]; return 'none' if a is None else self.words.size(t[1], a)
        if r.ask[0] == 'share': return '%s%% (%d of %d)' % (number(Fraction(100 * a[0], a[1])), *a) if a[1] else 'there are none'
        if r.ask[0] == 'long': return self.long(a)
        if isinstance(a, int): return str(a)
        if r.ask[0] == 'when': return ', '.join('%s %s' % (u, t) if u != 't' else '%s ms' % t for u, t in a) or 'never'
        return ', '.join(map(self.words_of, a)) or ('nobody' if r.formula[3] == 'person' else 'none')
    def long(self, runs):           # a log gives lengths of time, a story its scenes
        if not runs: return 'never'
        ps = self.history.points; u = self.words.unit
        if u or not ps:
            at = lambda p, none: none if p is None else '%s %s' % (u, p[0]); return ', '.join('all the time' if a is None and b is None else 'from %s until %s' % (at(a, 'the start'), at(b, 'now')) for a, b in runs)
        each = [('at least ' * (a is None or b is None), (b or ps[-1])[0] - (a or ps[0])[0]) for a, b in runs]; say = lambda s, n: s + self.words.quantity(n, 'time')         # the log may have begun later, and may go on
        return say(*each[0]) if len(each) == 1 else '%s in total: %s' % (say(max(s for s, _ in each), sum(n for _, n in each)), ', '.join(say(*x) for x in each))
    def state(self, t):
        """What holds at the end of scene t"""
        h = self.history; m = h.after((t, INF)); return sorted((f for f in h.spans if h.holds(f, m)), key=repr)
