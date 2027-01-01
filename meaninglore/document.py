"""A document: a word list, starting facts, rules, scenes and questions in one text, and the reports on it.

    sections   KINDS NAMES EVENTS STATES FIXED AMOUNTS   START   RULES   CHOICES   SCENES (or STEPS, DAYS)   QUESTIONS
A log can stand in for the scenes: one JSON object per line, {"event": "answer", "t": 120, "by": "server", "of": "r1", "id": "a1"}."""
import itertools, json, math, re
from fractions import Fraction
from .words import Words, Problem, Refused, CHANGES, an, exact, number
from .reading import Chart, build, read, split, explain, not_too_long
from .model import History, Event, INF, learnt
from .meaning import Drop, KNOWING, leaves, moments, COUNT
from .resolve import sub
from .say import Say

WORD_SECTIONS = ('KINDS', 'NAMES', 'EVENTS', 'STATES', 'FIXED', 'AMOUNTS', 'ZONE'); LINES = ('SCENES', 'STEPS', 'DAYS')
class Document:
    def __init__(self, text, log=None):
        parts = {}; section = None; ws = []
        for no, raw in enumerate(text.split('\n'), 1):
            line = raw.split('#')[0].rstrip()
            if re.fullmatch('[A-Z]+', line.strip()) and not (section == 'ZONE' and section not in parts):
                section = line.strip()
                if section not in WORD_SECTIONS + LINES + ('START', 'RULES', 'CHOICES', 'QUESTIONS'): raise Problem('line %d: unknown section %s' % (no, section))
            elif line.strip():
                if not section: raise Problem('line %d: start with a section such as KINDS' % no)
                parts.setdefault(section, []).append((no, line))
            ws.append(raw if section in WORD_SECTIONS else '')      # the word list keeps its line numbers
        self.words = w = Words('\n'.join(ws)); self.say = Say(w); self.told = None         # told: the lines of the story so far
        for k in LINES:
            if k in parts:
                if w.unit: raise Problem('use only one of SCENES, STEPS and DAYS')
                w.unit = k[:-1].lower(); w.forms['Unit'] = {(w.unit,): [1], (w.unit + 's',): [1], **({('week',): [7], ('weeks',): [7]} if k == 'DAYS' else {})}      # seconds mean nothing here
        for p in KNOWING:       # who knows an opening knows of it too: see known_of()
            for (ks, b), k in itertools.product(w.states.get(p, ()), w.kinds):
                of = [os for os, o in w.states.get(p + ' of', ()) if isinstance(b, tuple) and w.fits((k,), b) and w.fits((k,), o)]; who = next((x for x in ks if of and not any(w.fits((x,), os) for os in of)), None)
                if who: raise Problem("whoever %ss %s %ss of it too. So write '%s %ss of %s' under STATES as well" % (p, an(k), p, who, p, k))
        self.effects = {v.kind: [(k, f) for k, t, no in v.effects if k not in CHANGES for f in self.at(no, lambda: self.known_of(k, self.facts(t, v, k), v))] for v in w.verbs.values()}
        self.changes = {v.kind: [f for k, t, no in v.effects if k in CHANGES for f in self.at(no, lambda: self.change(k, t, v))] for v in w.verbs.values()}         # [('raises', 'lowers' or 'sets', amount, whose, a number or (amount, whose))]
        self.rules = []; self.questions = []; self.problems = []; self.notes = []
        for no, s in self.sentences(parts.get('RULES', [])):
            try: notes = []; self.rules.append((no, s, read(w, s, notes, 'CLAIM').formula)); self.notes += [(no, s, n) for n in notes]
            except Refused as e: self.problems.append((no, s, str(e)))
        for no, s in self.sentences(parts.get('QUESTIONS', [])):
            try: r = read(w, s, None, 'QUESTION'); self.questions.append((no, s, r))
            except Refused as e: self.problems.append((no, s, str(e)))
        first = [(no, f) for no, line in parts.get('START', []) for f in self.at(no, lambda: self.known_of('start', self.facts(re.sub(r'(?i)^\s*at the start, ', '', line), None, 'start'), None))]
        self.start = [f for _, f in first if f[0] != 'amount'] if 'START' in parts and not (first and all(f[0] == 'amount' for _, f in first)) else None; self.sizes = [(no, *f[1:]) for no, f in first if f[0] == 'amount']       # sizes: (line, amount, who, number)
        self.begin = []         # more facts to start from, already spelled out
        self.choices = []; self.choice_of = {}        # [the names of one choice], and which choice a name belongs to
        for no, line in parts.get('CHOICES', []):
            names = [' '.join(x.split()) for x in re.split(r',(?: *or\b)?|\bor\b', line)]
            if len(names) < 2 or not all(names) or re.search(r'[()]', line): raise Problem("line %d: write what can be picked as 'the roof or the cellar', or 'the roof, the cellar or the front door'" % no)
            for x in names:
                if x.lower() in map(str.lower, self.choice_of): raise Problem("line %d: '%s' is there twice" % (no, x))
                self.choice_of[x] = len(self.choices)
            self.choices.append(names)
        self.scenes = self.told = []; self.hung = {}; self.marks = {}         # marks: {place in the list: what it takes to play that scene}. A mark is the label of an optional one, or its line in the file if it has none, or ('if', what has to be picked)
        for no, line in [x for k in LINES for x in parts.get(k, [])]:
            m = re.match(r'\s*(\d+)[.:]?\s+(.*)', line)
            if not m: raise Problem("line %d: start with a number: '4  the baker opens the door'" % no)
            text = m[2]; self.mark = set()
            while re.match(r'(?i)\((optional|if)\b', text): mark, text = self.at(no, lambda: self.mark_of(text, no)); self.mark.add(mark)
            last = max((s[1] for i, s in enumerate(self.scenes) if not self.rivals(self.hangs_on(i), self.mark)), default=-INF)        # each side of a choice counts on from what comes before it
            if int(m[1]) < last: raise Problem('line %d: %s %s comes after %s %s' % (no, w.unit, last, w.unit, m[1]))
            new = [(no, int(m[1]), text, l) for l in self.at(no, lambda: self.line(text))]; self.marks.update({len(self.scenes) + i: self.mark for i in range(len(new)) if self.mark}); self.scenes += new
        for c in self.choices:
            if not any(('if', x) in ms for x in c for ms in self.marks.values()): raise Problem("no %s says '(if %s)', so there is nothing to pick between %s" % (w.unit or 'scene', c[0], ' and '.join("'%s'" % x for x in c)))
        if log is not None and self.scenes: raise Problem('this file has its own %ss, so it takes no log' % w.unit)
        self.history = self.load(log) if log is not None else self.play()
        for g in self.history.given:
            if learnt(g) and not self.history.holds(g, 0): raise Problem('START says that %s, but not that it is so' % self.say.fact(g[0], self.words_of(g[1]), self.words_of(g[2])))
    def mark_of(self, text, no):        # "(optional: the well) Ana finds the letter" -> (the mark, the rest)
        m = re.match(r'(?i)\((?:optional(?:: *([^()]+?))? *|if +([^()]+?) *)\) *(.*)', text)
        if not m: raise Refused("write '(optional)' in front, or '(optional: the well)' or '(if the roof)' with a name that can't have brackets in it. Scenes with the same name are skipped, or picked, together")
        if m[2]:
            x = next((x for x in self.choice_of if x.lower() == ' '.join(m[2].lower().split())), None)
            if not x: raise Refused("nothing under CHOICES is called '%s'" % m[2])
            if self.rivals(self.mark, {('if', x)}): raise Refused("only one of a choice is picked, so nobody would ever see this")
            return ('if', x), m[3]
        if m[1] and m[1].lower() in map(str.lower, self.choice_of): raise Refused("'%s' is under CHOICES. Say '(if %s)'" % (m[1], m[1]))
        old = {l.lower(): l for ms in self.marks.values() for l in ms if isinstance(l, str)}; return (old.get(m[1].lower(), m[1]) if m[1] else (no,)), m[3]
    def rivals(self, a, b): return any(x[0] == y[0] == 'if' and x != y and self.choice_of[x[1]] == self.choice_of[y[1]] for x in a for y in b)      # can the two never be in one story?
    def path(self, picks=(), skip=()):      # picks: the names that are picked. Of the other choices it's the first
        got = {self.choice_of[x]: x for x in picks}; return (*skip, *[('if', x) for i, c in enumerate(self.choices) for x in c if x != got.get(i, c[0])])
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
        if i not in self.hung: self.hung[i] = set(self.marks.get(i, ())).union(*map(self.hangs_on, self.about(i)))
        return self.hung[i]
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
        if hits and not (hits := [i for i in hits if not self.rivals(self.hangs_on(i), self.mark)]): raise Refused("%s before this line is only there if something else is picked" % an(noun))
        sure = lambda i: self.hangs_on(i) <= self.mark
        if k and not all(map(sure, hits[-1:] if k < 0 else hits[:k])): raise Refused("some of those can be left out, so 'the %s %s' isn't always the same one. Say who or what instead" % ('last' if k < 0 else 'first' if k == 1 else '%d.' % k, noun))
        if k: hits = hits[-1:] if k < 0 else hits[k - 1:k]
        if not hits: raise Drop("nothing before this line is %s" % ('that ' + noun if roles or k else an(noun)))
        if len(hits) > 1:
            say = ["'the %s ...'" % x for x, i in (('first', hits[0]), ('last', hits[-1])) if sure(i)]; same = all(self.told[i][3][2] == self.told[hits[0]][3][2] for i in hits)
            say = 'Say ' + ' or '.join(say) + ('' if same else ', or add who or what') if say else 'Add who or what' if not same else "They are the same but for the scene, and can be left out. Give this line the mark of the one you mean, and say 'the first ...' or 'the last ...'"
            if any(self.rivals(self.hangs_on(i), self.hangs_on(j)) for i in hits for j in hits): say = "They are on different sides of a choice, so write this line once for each: '(if ...) ...'" + (". Say 'the first %s' or 'the last %s' there, or add who or what" % (noun, noun) if any(not self.rivals(self.hangs_on(i), self.hangs_on(j)) for i in hits for j in hits if i < j) else '')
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
    def known_of(self, use, fs, verb):  # who knows an opening knows of it too, and who no longer knows of it doesn't know it
        out = []; w = self.words
        for f in fs:
            out.append(f); p = f[1]; q = {'ends': p[:-3] if p.endswith(' of') else None, 'needs': None}.get(use, p + ' of')
            if f[0] != 'amount' and q and KNOWING & {p, q} and q in w.states and f[3] and w.takes(w.states[q], self.kinds(f[2], verb), self.kinds(f[3], verb), w.might): out.append((f[0], q, *f[2:]))
        return out
    def sized(self, o, use):        # "Ana and the thief have a height of 170 cm"
        _, d, name, n = o; a = self.words.amounts[name]; n = self.value(name, n); out = []
        if use != 'start': raise Refused("say the %s once, under START. An event can change it: 'raises the %s of ... by ...'" % (name, name) if not self.words.is_a(a.kinds[0], 'event') else "an amount never changes, so say the %s once, where it happens" % name)
        for x in map(self.who, self.each(d)):
            if x[0] in ('any', 'no'): raise Refused("say 'every', or give a name")
            if not self.words.fits(self.kinds(x, None), a.kinds): raise self.lacks(self.kinds(x, None), a)
            if self.words.is_a(self.kinds(x, None)[0], 'event'): raise Refused("say the %s of an event where it happens, not under START" % name)
            out.append(('amount', name, x, n))
        return out
    def change(self, how, text, verb):   # "raises the balance of the payee by the size of the payment"
        w = self.words
        def make(o):
            name, d, prep, n = o; a = w.amounts[name]
            if prep != CHANGES[how]: raise Refused("say '%s the %s of ... %s ...'" % (how, name, CHANGES[how]))
            def whose(d, a):
                x = self.who(d, verb, a.kinds)
                if not (any if x[0] == 'name' else all)(w.fits((k,), a.kinds) for k in self.kinds(x, verb)): raise self.lacks(self.kinds(x, verb), a)
                return x
            if n[0] == 'amt':
                b = w.amounts[n[1]]
                if b.changes: raise Refused("the %s can change itself. Give the event an amount of its own, and use that" % b.name)
                if n[2][0] in ('list', 'every', 'any', 'no'): raise Refused("say whose %s that is, by its role in the event" % b.name)
                if a.dim != b.dim: raise Drop("a %s and a %s aren't measured in the same unit" % (a.name, b.name))
                n = b.name, whose(n[2], b)
            elif how == 'sets': n = self.value(name, n)
            elif (n := self.in_unit(a, n)) <= 0: raise Refused("say by how much with a number above 0. For less, there is 'lowers'")
            xs = [whose(x, a) for x in self.each(d)]
            if any(x[0] in ('any', 'no') for x in xs): raise Refused("say 'every', or name one of the roles")
            return [(how, name, x, n) for x in xs]
        return self.one(self.parse(text, 'CHANGE'), make)
    def value(self, name, n):
        a = self.words.amounts[name]; n = self.in_unit(a, n)
        if low := a.too_low(n): raise Refused(low)
        return n
    def in_unit(self, a, n):
        if n[2] != a.dim: raise Refused("the word list gives '%s' %s" % (a.name, self.words.measured_in(a)))
        return n[1]
    def lacks(self, ks, a): return Drop("the word list doesn't give %s a %s: %s has one" % (self.words.kinds_text(ks), a.name, self.words.kinds_text(a.kinds)))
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
        if y and y[0] == 'that' and not y[4] and any(d and d[0] == 'every' for d in (y[1], y[3])): raise Refused("'not' with 'every' can mean none, or not all. Give a name")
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
        l = self.scenes[i][3]; xs = l[2].values() if l[0] == 'event' else [a[1] for a in l[1][2:4] if a and a[0] == 'name']; return sorted({int(x.split('#')[1]) for x in xs if '#' in x})       # as id_of() writes them
    def left_out(self, skip):   # the lines that aren't played: nobody sees an opening that never happened
        return {i for i in range(len(self.scenes)) if skip and not self.hangs_on(i).isdisjoint(skip)}
    def along(self, picks, skip, f):    # f() on another way through the story
        usual = self.history
        try: self.history = self.play(self.path(picks, skip)); return f()
        finally: self.history = usual
    def few(self, sides): return sides if math.prod(map(len, sides)) <= 64 else [c[:1] for c in sides]       # too many ways to pick: only the first
    def play(self, skip=None):  # skip: the marks whose scenes are left out
        out = self.left_out(self.path() if skip is None else skip)
        w = self.words; events = [Event(self.id_of(i), w.verbs[l[1]].kind, (t, i), (t, i + .5) if w.is_a(w.verbs[l[1]].kind, 'lasting event') else None, i, **l[2]) for i, (_, t, _, l) in enumerate(self.scenes) if l[0] == 'event' and i not in out]
        h = self.run(events, amounts={(a, e.id): n for e in events for a, n in self.scenes[e.line][3][3].items()}); h.gone = out; return h        # gone: the scenes that weren't played
    def run(self, events, things=None, fixed=(), amounts=()):
        h = History(self.words, things, events, fixed, [(q, *f[1:]) for f in self.begin for q in (f[0], f[0] + ' of') if q == f[0] or f[0] in KNOWING and q in self.words.states], amounts); h.given = set(); h.told = set()       # given, told: what START says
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
                        for g in self.ground(f, e, h):
                            if g[0].split()[0] in KNOWING and g[2] in h.by_id and h.by_id[g[2]].start > e.end: continue         # nobody learns of what is still to come. One that is under way is known when it's over: see holds()
                            (h.begin if k == 'starts' else h.finish)(g, e.end)
            for how, a, x, n in self.changes.get(e.kind, ()):
                signed = isinstance(n, tuple) and self.words.amounts[n[0]].negative
                if isinstance(n, tuple):
                    try: n = h.amount(n[0], self.ground((None, None, n[1], None), e, h)[0][1])
                    except Problem as why: n = why
                for _, y, _ in self.ground((None, None, x, None), e, h): h.change(how, a, y, n, e, signed)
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
    def ever(self, fact, m): b = self.history.gap(m)[1]; return any(x < b and x < y for x, y in self.history.spans_of(fact))
    def judge(self, fact, m, want): return 'gap' if want and not self.ever(fact, m) else 'contradiction'
    def reports(self, only=None):
        """[(kind, scene line or None, source, fact or None, text)]; source: 'need', 'claim' or the number of a rule. only: the one thing to look at, as in key()"""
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
                if f[4] and f[3] and f[3][0] == 'every' and f[1].split()[0] in KNOWING and fact[2] in h.by_id and h.by_id[fact[2]].end > h.gap(m)[0]: continue         # every one so far
                if ((fact in h.fixed) if f[0] else h.holds(fact, m)) != f[4]: add('broken' if f[0] else self.judge(fact, m, f[4]), line, source, fact, intro + story(fact, m, f[4]))
        for e in h.events:
            for k, f in self.effects.get(e.kind, ()):
                if k == 'needs': verify(f, e, h.before(e.start), e.line, 'need', "'%s' needs " % self.words.verb_of[e.kind].base)
        for (a, x), ls in [l for l in h.levels.items() if not only or only[2:] == (l[0],)]:     # nothing takes more than there is
            if self.words.amounts[a].negative: continue
            for p, same in itertools.groupby(ls, lambda l: l[0]):
                taker = next((e for *_, e, took in reversed([*same]) if took), None)        # of those at the same moment, the last one that can have taken something
                if taker and (not only or only[0] == taker.line) and (n := h.amount(a, x, h.after(p))) < 0: add('contradiction', taker.line, 'need', (a, x), "this brings the %s of %s to %s, and it can't be below 0" % (a, self.words_of(x), self.words.size(a, n)))
        for i, (_, t, _, l) in enumerate(self.scenes):
            if l[0] == 'fact' and i not in h.gone: verify(l[1], None, h.before((t, i)), i, 'claim', 'this says ')
        for n, (no, s, f) in enumerate(self.rules, 1):
            if only not in (None, (None, n)): continue
            for env, leaf, m in self.failures(f, {}, True):
                line = max((h.by_id[x].line for x in env.values() if x in h.by_id), default=None)
                if m in ended or m in began: line = (ended.get(m) or began[m]).line
                if line is None: t = self.deadline(leaf, env); e = ended.get(t) or began.get(t); line = e and e.line        # "before scene 6", "now": the last thing that happened in time
                if leaf[0] == 'cmp' and len(at := {h.moment(t, env) for x in leaf[2:] for y in leaves(x) for t in moments(y)}) > 1: e = ended.get(max(at)) or began.get(max(at)); line = max(line or 0, e.line if e else 0)          # "larger now than at the end of scene 2"
                if leaf[0] == 'holds' and leaf[4][0] in ('v', 'prior', 'post', 'at', 'now'):
                    fact = (leaf[1], h.term(leaf[2], env), leaf[3] and h.term(leaf[3], env)); at = h.moment(leaf[4], env); want = leaf[5]
                    add(self.judge(fact, at, want), line, n, fact, 'rule %d needs %s' % (n, story(fact, at, want)))
                else: add('broken', line, n, tuple(self.words_of(x) for v, x in env.items() if x not in h.by_id and not isinstance(x, int)) or None, 'rule %d is broken%s: %s%s' % (n, self.which(env), s, self.measured(leaf, env)))
        return [r for r in out if only in (None, self.key(r))]
    def key(self, r): return (r[1], r[2], r[3]) if isinstance(r[2], str) else (None, r[2])         # what a report is about, as in Paths.checks()
    def paths(self):
        """What goes wrong on some way through the story: [(what it takes, reports)]. What it takes: the marks to skip, and ('if', name, ...) where one of these has to be picked, or () if it always goes wrong.
        With choices this has everything, and otherwise what reports() doesn't have. For each thing that can fail, and each way to pick, one example with the fewest scenes skipped"""
        if not self.marks: return []
        try: from . import solve
        except ImportError: raise Problem('scenes that can be left out need the solver: pip install z3-solver') from None
        out = {}
        def takes(skip, picks): return (*[('if', *[x for x in c if x in picks[i]]) for i, c in enumerate(self.choices) if i in picks and len(picks[i]) < len(c)], *skip)
        for i in range(len(self.scenes)):       # what a line names has to have happened
            mine = self.marks.get(i, set()); own = {self.choice_of[m[1]]: {m[1]} for m in mine if m[0] == 'if'}
            for j in self.about(i):
                name = self.along([m[1] for m in self.hangs_on(j) if m[0] == 'if'], (), lambda: self.words_of(self.id_of(j)))
                for l in sorted(self.hangs_on(j) - mine, key=str):
                    if l[0] == 'if': k = self.choice_of[l[1]]; what = takes((), {**own, k: {*self.choices[k]} - {l[1]}}); why = "is only there if '%s' is picked" % l[1]
                    else: what = takes((l,), own); why = 'is skipped' if l in self.marks.get(j, ()) else 'is left out then'
                    out.setdefault(what, []).append(('gap', i, 'need', None, 'this is about %s, which %s' % (name, why)))
        for what, way in solve.skips(self, set() if self.choices else set(map(self.key, self.reports()))):
            if way is None: out.setdefault(None, []).append(what); continue
            sides = [sorted(xs, key=self.choices[i].index) for i, xs in sorted(way[1].items())]; got = {}; few = self.few(sides); one = [(*[c[0] for c in sides[:i]], x, *[c[0] for c in sides[i + 1:]]) for i, c in enumerate(sides) for x in c]
            for p in itertools.product(*sides) if few is sides else dict.fromkeys(one):         # the numbers in a report can differ
                try: got[p] = tuple(self.along(p, way[0], lambda: self.reports(what)))
                except Problem as e: got[p] = ('gap', None, what[1], None, str(e)),         # an amount that nobody gave, and that is needed only now
            for part, rs in self.apart(sides, got) if few is sides else [({}, got[one[0]])] if len({*got.values()}) == 1 else [({}, [(*r[:4], '%s, if for example %s are picked' % (r[4], ', '.join("'%s'" % x for x in one[0]))) for r in got[one[0]]])]:        # too many: see whether another pick at one place changes anything
                if rs: out.setdefault(takes(way[0], {**way[1], **part}), []).extend(rs)
        def order(x):           # the solver finds them in any order
            if x[0] is None or not self.choices: return x[0] is None, 0, []
            return False, sum(m[0] != 'if' for m in x[0]), [(k, [*map(self.choices[k].index, m[1:])]) for m in x[0] if m[0] == 'if' for k in [self.choice_of[m[1]]]]
        return sorted(out.items(), key=order)
    def takes(self, what):      # "if 'the roof' is picked and this is skipped: 'the well'"
        picks = ["%s is picked" % ' or '.join("'%s'" % x for x in m[1:]) for m in what if m[0] == 'if']; skip = [m for m in what if m[0] != 'if']
        return 'if ' + ' and '.join(picks + ['%s skipped: %s' % ('this is' if len(skip) == 1 else 'these are', '; '.join(map(self.scenes_of, skip)))] * bool(skip)) + ':' * (not skip)
    def scenes_of(self, label): return "'%s'" % label if isinstance(label, str) else self.where(next(i for i, ms in self.marks.items() if label in ms))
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
        h = self.history; many = [h.term(x, env) for x in f[2:] for x in leaves(x) if x[:3] == COUNT] if f[0] == 'cmp' else ()
        if many: return ' (%s)' % ' against '.join(map(str, many)) if many[1:] else ' (there %s %d)' % ('is' if many == [1] else 'are', *many)
        two = [y for x in f[2:] for y in leaves(x)] if f[0] == 'cmp' else []; xs = [(x[1], h.term(x[2], env), h.term(x, env)) for x in two if x[0] == 'amount']
        if f[0] == 'q' and f[1][0] == 'share': return ' (it is so for %d of %d)' % h.share(f, env)
        if f[0] == 'cmp' and f[2][0] == 'agg' and f[2][4] == 'moment': return ' (it was so for %s)' % self.words.size('lasts', h.term(f[2], env))
        if f[0] == 'cmp' and (g := next((x for x in two if x[0] == 'agg'), None)): n = h.term(g, env); return ' (the %s is %s)' % (g[2], self.words.size(g[1], n)) if n is not None else ' (there is nothing to take the %s of)' % g[2]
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
        if kind in ('amount', 'more', 'each'):
            got = h.values(f, {})
            return got[0][1] if f[0] != 'q' or kind == 'more' and len({y for _, y in got}) == 1 else [(x[0] if len(x) == 1 else x, y) for x, y in got]
        if kind == 'share': return h.share(f, {})
        if kind == 'long': return h.runs(f[5], v)
        hits = [x for x in h.domain(f[3]) if h.true(f[4], {v: x}) and h.true(f[5], {v: x})]
        if kind == 'number': return len(hits)
        if kind == 'when': return [(self.words.unit or 't', h.by_id[x].start[0]) for x in hits]
        return hits
    def dim(self, t): return self.words.dim(leaves(t)[0][1])
    def answers(self, r):
        """[(what has to be picked, as in paths(), the answer)], with nothing skipped. Only the choices that make a difference are named"""
        if not self.choices: return [((), self.answer_text(r))]
        got = {}
        for way in itertools.product(*self.few(self.choices)):
            try: got[way] = self.along(way, (), lambda: self.answer_text(r))
            except Problem as e: got[way] = str(e)
        if len(got) == 1: return [(tuple(('if', x) for x in way), got[way])]
        return [(tuple(('if', *xs) for xs in part.values()), a) for part, a in self.apart(self.choices, got)]
    def apart(self, sides, got):    # got: {(a pick from each side): what comes out} -> [({place of a side that makes a difference: its picks}, what comes out)]
        matter = [i for i, c in enumerate(sides) if any(got[w] != got[(*w[:i], x, *w[i + 1:])] for w in got for x in c)]; out = {}
        for w in got: out.setdefault(tuple(w[i] for i in matter), got[w])
        if len(matter) != 1: return [({i: [x] for i, x in zip(matter, w)}, a) for w, a in out.items()]
        by = {}
        for (x,), a in out.items(): by.setdefault(a, []).append(x)
        return [({matter[0]: xs}, a) for a, xs in by.items()]
    def answer_text(self, r):
        a = self.answer(r)
        if a is True or a is False: return 'yes' if a else 'no'
        if r.ask[0] in ('amount', 'more', 'each'):
            f = r.formula
            while f[0] == 'q': f = f[5]
            size = lambda n: self.words.quantity(n, self.dim(f[1])) if r.ask[0] != 'more' or n > 0 else 'not at all: ' + ('%s the other way round' % self.words.quantity(-n, self.dim(f[1])) if n else 'they are the same'); name = lambda x: self.words_of(x) if isinstance(x, str) else ', '.join(map(self.words_of, x))
            if isinstance(a, list): return ', '.join(size(y) + (' (%s)' % name(x) if len(a) > 1 or r.ask[0] == 'each' else '') for x, y in a if y is not None) or 'none'
            return 'none' if a is None else size(a)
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
