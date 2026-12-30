"""A document: a word list, starting facts, rules, scenes and questions in one text, and the reports on it.

    sections   KINDS NAMES EVENTS STATES FIXED   START   RULES   SCENES (or STEPS, DAYS)   QUESTIONS
A log can stand in for the scenes: one JSON object per line, {"event": "answer", "t": 120, "by": "server", "of": "r1", "id": "a1"}."""
import json, re
from .words import Words, Problem, Refused
from .reading import Chart, build, read, split, explain
from .model import History, Event, INF
from .meaning import Drop, Meaning, TRUE
from .say import Say

WORD_SECTIONS = ('KINDS', 'NAMES', 'EVENTS', 'STATES', 'FIXED'); LINES = ('SCENES', 'STEPS', 'DAYS')
class Document:
    def __init__(self, text, log=None):
        parts = {}; section = None; start = {}
        for no, raw in enumerate(text.split('\n'), 1):
            line = raw.split('#')[0].rstrip()
            if re.fullmatch('[A-Z]+', line.strip()):
                section = line.strip()
                if section not in WORD_SECTIONS + LINES + ('START', 'RULES', 'QUESTIONS'): raise Problem('line %d: unknown section %s' % (no, section))
            elif line.strip():
                if not section: raise Problem('line %d: start with a section such as KINDS' % no)
                parts.setdefault(section, []).append((no, line))
        lines = text.split('\n'); section = None; ws = []
        for raw in lines:               # the word list keeps its line numbers
            if re.fullmatch('[A-Z]+', raw.split('#')[0].strip()): section = raw.split('#')[0].strip()
            ws.append(raw if section in WORD_SECTIONS else '')
        self.words = w = Words('\n'.join(ws)); self.say = Say(w)
        for k in LINES:
            if k in parts:
                if w.unit: raise Problem('use only one of SCENES, STEPS and DAYS')
                w.unit = k[:-1].lower(); w.forms['Unit'][(w.unit,)] = w.forms['Unit'][(w.unit + 's',)] = [1]
        self.effects = {v.base: [(k, t, self.fact(t, v)) for k, t in v.effects] for v in w.verbs.values()}
        self.rules = []; self.questions = []; self.problems = []; self.notes = []
        for no, s in self.sentences(parts.get('RULES', [])):
            try: notes = []; self.rules.append((no, s, read(w, s, notes, 'CLAIM').formula)); self.notes += [(no, s, n) for n in notes]
            except Refused as e: self.problems.append((no, s, str(e)))
        for no, s in self.sentences(parts.get('QUESTIONS', [])):
            try: r = read(w, s, None, 'QUESTION'); self.questions.append((no, s, r))
            except Refused as e: self.problems.append((no, s, str(e)))
        self.fixed = set(); self.begin = []
        for no, line in parts.get('START', []):
            f = self.at(no, lambda: self.fact(re.sub(r'(?i)^\s*at the start, ', '', line)))
            if not f[4]: raise Problem("line %d: a fact doesn't hold until something starts it, so leave this out" % no)
            for g in self.ground(f): (self.fixed.add(g[1:]) if g[0] else self.begin.append(g[1:]))
        self.scenes = []; last = -INF
        for no, line in [x for k in LINES for x in parts.get(k, [])]:
            m = re.match(r'\s*(\d+)[.:]?\s+(.*)', line)
            if not m: raise Problem("line %d: start with a number: '4  the baker opens the door'" % no)
            if int(m[1]) < last: raise Problem('line %d: %s %s comes after %s %s' % (no, w.unit, last, w.unit, m[1]))
            last = int(m[1]); self.scenes.append((no, last, m[2], self.at(no, lambda: self.line(m[2]))))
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
        if not good: raise bad[0]
        if len(good) > 1: raise Refused('this line can be read in %d ways' % len(good))
        return good[0]
    def who(self, d, verb=None):    # -> ('name', n), ('role', r) or ('every'|'any'|'no', kind)
        if d[0] == 'name': return d[:2]
        if d[0] in ('every', 'any', 'no'): return d
        if d[0] == 'ref' and verb:
            rs = [r for r in verb.roles if verb.names[r] == d[1]] or [r for r in verb.roles if not verb.names[r] and verb.roles[r] == (d[1],)] or [r for r in verb.roles if verb.roles[r] == (d[1],)]
            if len(rs) == 1: return ('role', rs[0])
            raise Drop("'the %s' could be %d things in this event. Name the roles: 'teller (character)'" % (d[1], len(rs)) if rs else "this event has no %s" % d[1])
        raise Drop("say who or what by name")
    def kinds(self, x, verb): return self.words.kinds_of(x[1]) if x[0] == 'name' else verb.roles[x[1]] if x[0] == 'role' else ('claim',) if x[0] == 'that' else (x[1],)
    def fact(self, text, verb=None):
        def make(o): return self.settle(o, verb)
        return self.one(self.parse(text, 'FACT'), make)
    def settle(self, o, verb):
        d, p, y, fixed, yes = o; w = self.words; x = self.who(d, verb); fixed = p in w.fixed if fixed is None else fixed
        if y: y = ('that', y[2], *self.settle((y[1], y[2], y[3], y[4], y[5]), verb)[2:]) if y[0] == 'that' else self.who(y, verb)
        kx, ky = self.kinds(x, verb), self.kinds(y, verb) if y else None
        if not any(w.fits(kx, a) and (b is None if y is None else ky == ('claim',) if b == 'claim' else b is not None and w.fits(ky, b)) for a, b in (w.fixed if fixed else w.states)[p]):
            raise Drop("the word list doesn't let %s be '%s'%s" % (w.kinds_text(kx), p, ' with ' + w.kinds_text(ky) if y else ''))
        return (fixed, p, x, y, yes)
    def ground(self, f, ev=None):   # one fact for every choice of 'every ...' and 'any ...'
        def each(x):
            if x is None: return [None]
            if x[0] == 'name': return [x[1]]
            if x[0] == 'role': return [ev.roles[x[1]]]
            if x[0] == 'that': return [('that', x[1], a, b, x[-1]) for a in each(x[2]) for b in each(x[3])]
            return [n for n, ks in self.words.names.items() if self.words.fits(ks, (x[1],))]
        return [(f[0], f[1], a, b) for a in each(f[2]) for b in each(f[3])]
    def line(self, text):
        def make(o):
            if o[0] == 'fact': return ('fact', self.settle(o[1], None))
            _, s, b, obj, pps = o; v = self.words.verbs[b]; roles = {v.subject: self.who(s)[1]}
            if obj: roles['of'] = self.who(obj)[1]
            for p, d in pps:
                if p not in v.roles or p in roles: raise Drop("the word list doesn't give '%s' a '%s ...'" % (b, p))
                roles[p] = self.who(d)[1]
            for r, ks in v.roles.items():
                if r not in roles: raise Drop("say '%s ...' too: the word list wants %s there" % (r, self.words.kinds_text(ks)))
                if not self.words.fits(self.words.kinds_of(roles[r]), ks): raise Drop("the word list wants %s there, and %s is %s" % (self.words.kinds_text(ks), roles[r], self.words.kinds_text(self.words.kinds_of(roles[r]))))
            return ('event', b, roles)
        return self.one(self.parse(text, 'LINE'), make)

    # ---- histories
    def play(self):
        w = self.words; events = [Event('%s %d' % (w.verbs[l[1]].kind, i), w.verbs[l[1]].kind, (t, i), None, i, **l[2]) for i, (_, t, _, l) in enumerate(self.scenes) if l[0] == 'event']
        return self.run(events)
    def run(self, events, things=None, fixed=()):
        h = History(self.words, things, events, self.fixed | set(fixed), self.begin); by_kind = {v.kind: v for v in self.words.verbs.values()}
        for e in h.events:
            v = by_kind.get(e.kind)
            for want in ('ends', 'starts'):         # an ending comes before a start
                for k, _, f in self.effects[v.base] if v else ():
                    if k == want:
                        for g in self.ground(f, e): (h.begin if k == 'starts' else h.finish)(g[1:], e.end)
        return h
    def load(self, log):
        """log: lines of JSON. {"event": noun, "t": ms, "end": ms, "id": ..., role: id, ...}, {"thing": id, "kind": ...} or {"fact": "has", "of": [a, b]}"""
        w = self.words; events = []; things = {}; fixed = set(); nouns = {v.noun or v.base: v.kind for v in w.verbs.values()}
        for i, row in enumerate(json.loads(l) if isinstance(l, str) else dict(l) for l in log if not isinstance(l, str) or l.strip()):
            if 'thing' in row: things[row['thing']] = tuple(row['kind'].split(', ')); continue
            if 'fact' in row:
                p = next((b for b, f in w.shape.items() if f and row['fact'] in (f['s'], b)), row['fact']); a = row['of']; fixed.add((p, a[0], a[1] if len(a) > 1 else None)); continue
            n = row.pop('event'); kind = nouns.get(n, n)
            if kind not in w.kinds or not w.is_a(kind, 'event'): raise Problem("log line %d: '%s' is not an event in the word list" % (i + 1, n))
            t = row.pop('t'); end = row.pop('end', None); id = str(row.pop('id', '%s %d' % (n, i))); roles = w.event_roles.get(kind, {})
            one = {'by': 'of'} if 'by' not in roles else {}; got = {one.get(r, r): x for r, x in row.items()}
            for r in got:
                if r not in roles: raise Problem("log line %d: the word list doesn't give '%s' a '%s'" % (i + 1, n, r))
            events.append(Event(id, kind, (t, 0), (t if end is None else end, 0), i, **got))
        ids = {e.id for e in events} | set(things) | set(w.names)
        for e in events:
            for r, x in e.roles.items():
                if x in ids: continue
                ks = w.event_roles[e.kind][r]
                if 'the ' + x in w.names: e.roles[r] = 'the ' + x; continue
                if len(ks) > 1 or w.is_a(ks[0], 'event'): raise Problem("log line %d: nothing in the log has the id '%s'" % (e.line + 1, x))
                things[x] = ks; ids.add(x)
        for p, a, b in fixed:           # things that only facts mention
            for x, i in ((a, 0), (b, 1)):
                if x and x not in ids and len(w.fixed.get(p, ())) == 1: things[x] = w.fixed[p][0][i]
        return self.run(events, things, fixed)

    # ---- reports
    def where(self, line): return '%s %d, %s' % (self.words.unit, self.scenes[line][1], self.scenes[line][2]) if line is not None and line >= 0 and self.scenes else 'log line %d' % (line + 1) if line is not None and line >= 0 else 'the start'
    def ever(self, fact, m): return any(self.history.holds(fact, i) for i in range(m + 1))
    def judge(self, fact, m, want): return 'gap' if want and not self.ever(fact, m) else 'contradiction'
    def reports(self):
        """[(kind, scene line or None, source, fact or None, text)]; source: 'need', 'claim' or the number of a rule"""
        h = self.history; out = []; seen = set()
        def add(kind, line, source, fact, text):
            if (kind, line, source, fact) not in seen: seen.add((kind, line, source, fact)); out.append((kind, line, source, fact, text))
        def story(fact, m, want):
            f = self.say.fact(fact[0], *[self.words_of(x) for x in fact[1:]], want)
            if want and not self.ever(fact, m):
                later = next((i for i in range(m, h.now() + 1) if h.holds(fact, i)), None); first = later and next((e for e in h.events if h.after(e.end) == later), None)
                return '"%s", which %s' % (f, 'first holds after %s' % self.where(first.line) if first else 'never holds')
            prev = next((i for i in range(m, -1, -1) if h.holds(fact, i) == want), None)
            by = prev is not None and next((e for e in h.events if h.before(e.end) == prev), None)
            return '"%s", which %s' % (f, 'stopped at %s' % self.where(by.line) if by else 'was never so')
        by_kind = {v.kind: v for v in self.words.verbs.values()}
        for e in h.events:
            v = by_kind.get(e.kind)
            for k, text, f in self.effects[v.base] if v else ():
                if k != 'needs': continue
                m = h.before(e.start)
                for g in self.ground(f, e):
                    if g[0]: ok = (g[1:] in h.fixed) == f[4]
                    else: ok = h.holds(g[1:], m) == f[4]
                    if not ok: add('broken' if g[0] else self.judge(g[1:], m, f[4]), e.line, 'need', g[1:], "'%s' needs %s" % (v.base, story(g[1:], m, f[4]) if not g[0] else text))
        for i, (no, t, text, l) in enumerate(self.scenes):
            if l[0] != 'fact': continue
            m = h.before((t, i)); f = l[1]
            for g in self.ground(f):
                ok = (g[1:] in h.fixed) == f[4] if g[0] else h.holds(g[1:], m) == f[4]
                if not ok: add('broken' if g[0] else self.judge(g[1:], m, f[4]), i, 'claim', g[1:], 'this says %s' % story(g[1:], m, f[4]))
        for n, (no, s, f) in enumerate(self.rules, 1):
            for env, leaf, m in self.failures(f, {}, True):
                line = max((h.by_id[x].line for x in env.values() if x in h.by_id), default=None)
                if m is not None and leaf[0] != 'holds': line = next((e.line for e in h.events if h.after(e.end) == m), None); 
                if leaf[0] == 'holds' and m is None and leaf[4][0] in ('prior', 'post', 'at', 'now'):
                    fact = (leaf[1], h.term(leaf[2], env), leaf[3] and h.term(leaf[3], env)); at = h.moment(leaf[4], env); want = leaf[5]
                    add(self.judge(fact, at, want), line, n, fact, 'rule %d needs %s' % (n, story(fact, at, want)))
                else: add('broken', line, n, tuple(self.words_of(x) for v, x in env.items() if x not in h.by_id and not isinstance(x, int)) or None, 'rule %d is broken%s: %s' % (n, self.which(env), s))
        return out
    def which(self, env):
        xs = [self.words_of(x) for x in env.values() if not isinstance(x, int)]; return ' for ' + ', '.join(xs) if xs else ''
    def words_of(self, x): return x if x is None or isinstance(x, str) else 'that ' + self.say.fact(x[1], self.words_of(x[2]), self.words_of(x[3]), x[4])
    def failures(self, f, env, want, m=None):
        """Where a rule fails: [(what the variables stand for, the part that fails, moment or None)]"""
        h = self.history; k = f[0]
        if h.true(f, env) == want: return []
        if k == 'not': return self.failures(f[1], env, not want, m)
        if k == 'and' and want or k == 'or' and not want: return [x for c in f[1:] for x in self.failures(c, env, want, m)]
        if k == 'or' and want and f[1][0] == 'not': return self.failures(f[2], env, True, m)
        if k == 'q' and (f[1] == 'all' and want or f[1] == 'ex' and not want):
            out = []; bad_before = False
            for x in (range(h.now() + 1) if f[3] == 'moment' else h.domain(f[3])):
                g = {**env, f[2]: x}
                if not h.true(f[4], g): bad_before = False; continue
                if f[3] == 'moment':        # only when it starts to go wrong
                    bad = h.true(f[5], g) != want
                    if bad and not bad_before: out += [(e, l, x) for e, l, _ in self.failures(f[5], g, want, x)]
                    bad_before = bad
                else: out += self.failures(f[5], g, want, m)
            if any(l[0] == 'q' and l[3] == 'moment' for l in (f[5],)): pass
            return out
        return [(env, (*f, want) if k == 'holds' else f, m)]

    # ---- questions
    def ask(self, text): return self.answer(read(self.words, text, None, 'QUESTION'))
    def answer(self, r):
        h = self.history; kind, v = r.ask; f = r.formula
        if kind == 'yes': return h.true(f)
        hits = [x for x in h.domain(f[3]) if h.true(f[4], {v: x}) and h.true(f[5], {v: x})]
        if kind == 'number': return len(hits)
        if kind == 'when': return [(self.words.unit or 't', h.by_id[x].start[0]) for x in hits]
        return hits
    def answer_text(self, r):
        a = self.answer(r)
        if a is True or a is False: return 'yes' if a else 'no'
        if isinstance(a, int): return str(a)
        if r.ask[0] == 'when': return ', '.join('%s %s' % (u, t) if u != 't' else '%s ms' % t for u, t in a) or 'never'
        return ', '.join(a) or ('nobody' if r.formula[3] == 'person' else 'none')
    def state(self, t):
        """What holds at the end of scene t"""
        h = self.history; m = h.after((t, INF)); return sorted((f for f in h.spans if h.holds(f, m)), key=repr)
