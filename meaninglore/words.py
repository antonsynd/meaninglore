"""The word list: kinds, names, events, states and fixed facts, and every written form of each word.

    KINDS     dog: animal          request: event; sender (client)          maintenance: lasting event
    NAMES     the baker, the apprentice: character
    EVENTS    teller (character) tells clue to listener (character) | past told | noun telling
                  needs the teller knows the clue
                  starts the listener knows the clue
    STATES    account is locked        character knows clue | past knew | participle known        character knows of opening
    FIXED     request has token        key is red
    AMOUNTS   request has size in MB | more larger | less smaller        deploy has cost in euros | verb costs
"""
import datetime, re, zoneinfo
from fractions import Fraction

class Problem(Exception):
    """Something is wrong with the word list or the document itself."""
class Refused(Exception):
    """A sentence was refused. The message says why and, where possible, what to write."""

BUILTIN = {'thing': (), 'person': ('thing',), 'place': ('thing',), 'event': (), 'lasting event': ('event',)}
PREPOSITIONS = ('to', 'from', 'with', 'in', 'at', 'on', 'into', 'onto', 'about', 'for', 'against')
UNITS = {'ms': 1, 'millisecond': 1, 's': 1000, 'second': 1000, 'min': 60000, 'minute': 60000, 'h': 3600000, 'hour': 3600000,
         'day': 86400000, 'week': 604800000}
WEEK = 'Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split()
RESERVED = {'start', 'starts', 'end', 'ends', 'moment', 'moments', 'time', 'times', 'period', 'total', 'same', 'every', 'any', 'no', 'one'}
NUMBER = r'-?\d+(?:\.\d+)?'
def exact(x): x = Fraction(x); return int(x) if x.denominator == 1 else x          # 0.1 is a tenth, not the nearest binary fraction
def number(x):
    x = Fraction(x); n = next((n for n in range(13) if (x * 10 ** n).denominator == 1), None); return '%d' % x if not n and n is not None else '%.*f' % (n, x) if n else 'about %.6g' % x
def plural(w):
    head, _, last = w.rpartition(' ')
    last = (last[:-1] + 'ies' if re.search('[^aeiou]y$', last) else last + 'es' if re.search('(s|x|z|ch|sh)$', last) else last + 's')
    return (head + ' ' + last).strip()
IRREGULAR = {'has': ('have', 'had', 'had'), 'goes': ('go', 'went', 'gone'), 'does': ('do', 'did', 'done'), **{plural(v.split()[0]): tuple(v.split()) for v in re.split(r'\||\n', """beat beat beaten|become became become|begin began begun|bend bent bent|bind bound bound|bite bit bitten|blow blew blown|break broke broken|bring brought brought|build built built|buy bought bought|catch caught caught|choose chose chosen
come came come|cost cost cost|cut cut cut|deal dealt dealt|dig dug dug|draw drew drawn|drink drank drunk|drive drove driven|eat ate eaten|fall fell fallen|feed fed fed|feel felt felt|fight fought fought|find found found|flee fled fled|fly flew flown|forget forgot forgotten|forgive forgave forgiven
freeze froze frozen|get got got|give gave given|grow grew grown|hear heard heard|hide hid hidden|hit hit hit|hold held held|hurt hurt hurt|keep kept kept|know knew known|lay laid laid|lead led led|leave left left|lend lent lent|let let let|lose lost lost|make made made|mean meant meant
meet met met|pay paid paid|put put put|read read read|rebuild rebuilt rebuilt|redraw redrew redrawn|rewrite rewrote rewritten|ride rode ridden|ring rang rung|rise rose risen|run ran run|say said said|see saw seen|seek sought sought|sell sold sold|send sent sent|set set set|shake shook shaken|show showed shown|shoot shot shot|shut shut shut|sing sang sung|sink sank sunk
sit sat sat|sleep slept slept|speak spoke spoken|spend spent spent|spread spread spread|stand stood stood|steal stole stolen|stick stuck stuck|strike struck struck|swear swore sworn|sweep swept swept|swim swam swum|swing swung swung|take took taken|teach taught taught|tear tore torn|tell told told
think thought thought|throw threw thrown|understand understood understood|wake woke woken|wear wore worn|win won won|withdraw withdrew withdrawn|write wrote written""")}}
def base_of(s):
    if re.search('[^aeiou]ies$', s) and len(s) > 4: return s[:-3] + 'y'
    if re.search('(ss|x|zz|ch|sh)es$', s): return s[:-2]
    return s[:-1]
def past_of(b):
    if re.fullmatch('[^aeiou]*[aeiou][^aeiouwxy]', b): return b + b[-1] + 'ed'        # log, stop, plan
    return b + 'd' if b.endswith('e') else b[:-1] + 'ied' if re.search('[^aeiou]y$', b) else b + 'ed'

def an(w): return ('an ' if w[0].lower() in 'aeiou' and not re.match('(uni|use|one|eu)', w) else 'a ') + w

class Verb:
    """An event verb. roles: role -> the kinds that can fill it. 'by' does it, 'of' is what it happens to; the rest are prepositions."""
    def __init__(self, base, kind, roles, names, subject, noun):
        self.base, self.kind, self.roles, self.names, self.subject, self.noun = base, kind, roles, names, subject, noun
        self.effects = []       # (needs|starts|ends, text, line number)

CHANGES = {'raises': 'by', 'lowers': 'by', 'sets': 'to'}        # what an event can do to an amount
class Amount:
    """dim: what it is measured in, so that only like is compared with like. scale: how many of the smallest unit one of its own unit is."""
    def __init__(self, name, kinds, dim, scale, unit, negative): self.name, self.kinds, self.dim, self.scale, self.unit, self.negative = name, kinds, dim, scale, unit, negative; self.words = []; self.most = []; self.verb = None; self.changes = False
    def too_low(self, n): return n < 0 and not self.negative and "'%s' is never below 0. If it can be, add '| can be negative' to its line in the word list" % self.name

class Words:
    def __init__(self, text=''):
        self.kinds = dict(BUILTIN); self.names = {}; self.verbs = {}; self.verb_of = {}; self.states = {}; self.fixed = {}; self.event_roles = {}; self.amounts = {}; self.units = {}
        self.role_names = {}; self.forms = {}; self.shape = {}; self.owner = {}; self.unit = None
        for u in UNITS: self.form('Unit', u, UNITS[u]); self.form('Unit', plural(u), UNITS[u])
        for b in ('happen', 'arrive', 'come', 'start', 'end'):
            for c, x in self.verb_forms(b + 's', {}).items(): self.form('Occur.' + c, x, b)
        for c, x in self.verb_forms('lasts', {}).items(): self.form('Last.' + c, x, 'lasts')
        for c, ws in (('Of', ('of',)), ('By', ('by',)), ('Which', ('which', 'what'))):
            for x in ws: self.form(c, x, ws[0])
        self.form('Prep', 'with', 'with'); section = None; verb = None; self.zone = None
        for no, raw in enumerate(text.split('\n'), 1):
            line = raw.split('#')[0].strip()
            if not line: continue
            if re.fullmatch('[A-Z]+', line) and not (section == 'ZONE' and not self.zone): section = line; continue
            try:
                m = re.match(r'(needs|starts|ends|raises|lowers|sets)\s+(.*)', line)
                if m and section == 'EVENTS':
                    if not verb: raise Problem('there is no event above this line')
                    verb.effects.append((m[1], m[2].rstrip('.'), no))
                elif section == 'KINDS': self.add_kind(line)
                elif section == 'NAMES': self.add_names(line)
                elif section == 'EVENTS': verb = self.add_event(line)
                elif section in ('STATES', 'FIXED'): self.add_fact(line, section == 'FIXED')
                elif section == 'AMOUNTS': self.add_amount(line)
                elif section == 'ZONE': self.add_zone(line)
                else: raise Problem('the word list has no section %s' % section)
            except Problem as e: raise Problem('line %d: %s' % (no, e)) from None
        for n in ('person', 'thing'):
            if (n,) not in self.forms.get('Noun.sg', {}): self.add_noun(n)
        self.form('Noun.pl', 'people', 'person')
        for a in self.amounts.values(): self.one_sense(a)
        for a in self.amounts.values(): self.add_most(a)
        for v in self.verbs.values():
            for what, line, no in v.effects:
                if what in CHANGES:
                    a = max((a for a in self.amounts.values() if line.lower().startswith('the %s of ' % a.name)), key=lambda a: len(a.name), default=None)
                    if not a: raise Problem("line %d: write it as '%s the balance of the account %s 5 euros', with something from AMOUNTS" % (no, what, CHANGES[what]))
                    if any(self.is_a(k, 'event') for k in a.kinds): raise Problem("line %d: the %s of an event never changes. Only a thing can have an amount that changes" % (no, a.name))
                    a.changes = True
                    if what == 'sets' and sum(w in CHANGES and l.lower().startswith('the %s of ' % a.name) for w, l, _ in v.effects) > 1: raise Problem("line %d: 'sets the %s' has to be the only change of a %s in one event, because the order would matter" % (no, a.name, a.name))
        for kind, roles in self.event_roles.items():        # "an answer with a token": the answer has it, or it was used to answer?
            for r, ks in roles.items():
                p = 'have' if r == 'with' else r
                if self.takes({**self.states, **self.fixed}.get(p, ()), (kind,), ks, self.might): raise Problem("'%s %s ...' would have two meanings: the word list has it as a part of the event and under %s" % (kind, r, 'FIXED' if p in self.fixed else 'STATES'))
        self.forms['Vt.bare'] = {k: bs for k, bs in self.forms.get('Vt.pp', {}).items() if ' '.join(k) not in {**self.states, **self.fixed}}      # "is locked" is the state, not the action

    # ---- forms: class -> {words: values}
    def form(self, cls, text, value):
        vs = self.forms.setdefault(cls, {}).setdefault(tuple(text.lower().split()), [])
        if value not in vs: vs.append(value)
    def add_noun(self, noun, many=None):
        many = many or plural(noun)
        for w in (noun, many):
            if w in RESERVED: raise Problem("'%s' is a word of the language itself, so it can't be a kind" % w)
            for c in ('Noun.sg', 'Noun.pl'):
                for other in self.forms.get(c, {}).get(tuple(w.split()), ()):
                    if other != noun: raise Problem("'%s' is a form of both '%s' and '%s'. Give an irregular plural like this: 'child (children)'" % (w, other, noun))
        self.form('Noun.sg', noun, noun); self.form('Noun.pl', many, noun)
    def add_kind(self, line):
        head, _, rest = line.partition(':')
        for one in head.split(','): self.one_kind(*self.with_plural(one), rest)
    def with_plural(self, text):    # "child (children)"
        m = re.fullmatch(r'\s*([^()]+?)\s*(?:\(([^()]+)\))?\s*', text)
        if not m: raise Problem("write a kind as 'dog: animal', and an irregular plural as 'child (children): person'")
        return m[1].lower(), m[2] and m[2].lower()
    def one_kind(self, noun, many, rest):
        if noun in self.kinds and noun not in BUILTIN: raise Problem("'%s' is listed twice" % noun)
        parents, *roles = [p.strip() for p in rest.split(';')]
        ps = tuple(p.strip().lower() for p in parents.split(',') if p.strip()) or ('thing',)
        for p in ps:
            if p not in self.kinds: raise Problem("'%s' has to be listed before '%s'" % (p, noun))
        self.kinds[noun] = ps; self.add_noun(noun, many)
        for p in ps:                # its parents' roles are its own too
            for r, ks in self.event_roles.get(p, {}).items():
                if self.event_roles.setdefault(noun, {}).setdefault(r, ks) != ks: raise Problem("'%s' gets two different roles '%s' from its parents" % (noun, r))
        if self.is_a(noun, 'event') and self.is_a(noun, 'thing'): raise Problem("'%s' can't be both an event and a thing" % noun)
        for r in roles:
            m = re.fullmatch(r'([\w ]+?) \(([\w ]+)\)', r)
            if not m: raise Problem("write a role as 'sender (client)', not '%s'" % r)
            self.event_roles.setdefault(noun, {})[m[1]] = self.kind_list(m[2]); self.role_name(m[1], noun, m[1])
    def role_name(self, name, noun, role):
        self.role_names.setdefault(name, {})[noun] = role; self.form('Role', name, name)
    def add_names(self, line):
        head, _, kind = line.rpartition(':')
        if not head: raise Problem("say what kind they are: 'the baker: character'")
        ks = [k.strip().lower() for k in kind.split(',')]
        for k in ks:
            if k not in self.kinds: raise Problem("'%s' is not a kind" % k)
            if self.is_a(k, 'event'): raise Problem('an event has no name of its own: it happens in the log or the scenes')
        for n in head.split(','):
            n = ' '.join(n.split())
            if n in self.names: raise Problem("'%s' is listed twice" % n)
            self.names[n] = tuple(ks); self.form('Name', n, n)
    def is_a(self, kind, other): return kind == other or any(self.is_a(p, other) for p in self.kinds.get(kind, ()))
    def kinds_of(self, name): return self.names.get(name, ())
    def fits(self, kinds, allowed): return any(self.is_a(k, a) for k in kinds for a in allowed)
    def might(self, kinds, allowed): return any(self.is_a(k, a) or self.is_a(a, k) for k in kinds for a in allowed)     # 'every person' can explain, if some people can
    def always(self, noun, role, k): return all(self.is_a(x, k) for n, rs in self.event_roles.items() if self.is_a(n, noun) for x in rs.get(role, ()))          # is whoever has this role in such an event a k? Also in the events that are a kind of it
    def takes(self, sigs, kx, ky, ok):          # does a fact about kx (and ky) match a line of the word list? ok: fits or might
        return any(ok(kx, a) and (b is None if ky is None else ky == ('claim',) if b == 'claim' else b is not None and ok(ky, b)) for a, b in sigs)
    def add_zone(self, line):       # where the clocks are
        if self.zone: raise Problem('one time zone is enough')
        m = re.fullmatch(r'([+-])(\d\d):(\d\d)', line)
        try: self.zone = datetime.timezone.utc if line == 'UTC' else datetime.timezone((1 if m[1] == '+' else -1) * datetime.timedelta(hours=int(m[2]), minutes=int(m[3]))) if m else zoneinfo.ZoneInfo(line)
        except (ValueError, OSError, zoneinfo.ZoneInfoNotFoundError): raise Problem("'%s' is not a time zone: write one such as Europe/Berlin, UTC or +02:00" % line) from None
    def kind_list(self, text):
        ks = tuple(re.sub('^(the|an?) ', '', k.strip().lower()) for k in text.split(' or '))
        for k in ks:
            if k not in self.kinds: raise Problem("'%s' is not in KINDS" % k)
        return ks

    # ---- patterns such as "teller (character) tells clue to listener (character)"
    def options(self, line, known=('past', 'participle', 'noun', 'base', 'lasting')):
        head, *opts = [p.strip() for p in line.split('|')]; o = {}
        for p in opts:
            k, _, v = p.partition(' ')
            if k not in known: raise Problem("unknown option '%s'" % p)
            o[k] = v.strip() or True
        return head, o
    def take_arg(self, ws):
        """kinds at the front of ws, maybe with a role name -> (role name or None, kinds, rest)"""
        m = re.match(r'([\w ]+?) \(([\w ]+)\)(?: |$)(.*)', ' '.join(ws))
        rest = m and m[3].split(); later = m and (not rest or rest[0] in PREPOSITIONS) and any(' '.join(ws[:n]).lower() in self.kinds and ws[n].endswith('s') for n in range(1, len(m[1].split())))       # "character opens target (door)": the role name belongs to the door
        if m and not any(w in PREPOSITIONS for w in m[1].split()) and not later: return m[1], self.kind_list(m[2]), m[3].split()
        for n in range(len(ws), 0, -1):
            t = ' '.join(ws[:n]).lower()
            if all(p.strip() in self.kinds for p in t.split(' or ')): return None, self.kind_list(t), ws[n:]
        raise Problem("no kind from KINDS at '%s'" % ' '.join(ws))
    def verb_forms(self, s, o):
        irregular = IRREGULAR.get(s, (None,) * 3)
        if s in ('lies', 'hangs') and not o.get('past'): raise Problem("'%s' has two sets of forms. Give yours: %s" % (s, "'| past lay | participle lain' or '| past lied'" if s == 'lies' else "'| past hung' or '| past hanged'"))
        b = o.get('base') or irregular[0] or base_of(s)
        past = o.get('past') or irregular[1] or past_of(b); pp = o.get('participle') or past == irregular[1] and irregular[2] or past
        for w in (b, s, past, pp):
            if self.owner.setdefault(w, b) != b: raise Problem("'%s' is a form of both '%s' and '%s'. Use another verb for one of them, or give its forms: '| past ... | participle ...'" % (w, self.owner[w], b))
        return dict(base=b, s=s, past=past, pp=pp)
    def add_event(self, line):
        head, o = self.options(line); name, kinds, ws = self.take_arg(head.split())
        if not ws: raise Problem('there is no verb')
        s, ws = ws[0].lower(), ws[1:]; f = self.verb_forms(s, o); names = {}; b = f['base']
        if b in self.verbs or b in self.states or b in self.fixed: raise Problem("'%s' already has a meaning: one word, one sense" % s)
        obj = None; roles = {}
        if ws and ws[0] not in PREPOSITIONS: oname, obj, ws = self.take_arg(ws)
        subject = 'by' if obj else 'of'; roles[subject] = kinds; names[subject] = name
        if obj: roles['of'] = obj; names['of'] = oname
        while ws:
            if ws[0] not in PREPOSITIONS: raise Problem("expected a preposition at '%s'" % ' '.join(ws))
            p = ws[0]; n, ks, ws = self.take_arg(ws[1:])
            if p in roles: raise Problem("'%s' is there twice: give each part its own preposition" % p)
            roles[p] = ks; names[p] = n; self.form('Prep', p, p)
        noun = o.get('noun'); kind, many = self.with_plural(noun) if noun else (b + '-event', None)
        if kind in self.kinds: raise Problem("'%s' is already a kind" % kind)
        self.kinds[kind] = ('lasting event' if o.get('lasting') else 'event',)
        if noun: self.add_noun(kind, many)
        v = self.verbs[b] = self.verb_of[kind] = Verb(b, kind, roles, names, subject, noun and kind); self.event_roles[kind] = roles
        for r, n in names.items():
            if n: self.role_name(n, kind, r)
        for c, w in f.items(): self.form(('Vt.' if obj else 'Vi.') + c, w, b)
        self.shape[b] = f
        return v
    def add_fact(self, line, fixed):
        head, o = self.options(line); table = self.fixed if fixed else self.states
        if head.endswith(' that'):
            _, ks, ws = self.take_arg(head.split()[:-1]); f = self.verb_forms(ws[0], o); p = f['base']; sig = (ks, 'claim')
            if fixed: raise Problem('what someone believes can change, so it goes under STATES')
            for c, w in f.items(): self.form('Vb.' + c, w, p)
        else:
            _, ks, ws = self.take_arg(head.split())
            if not ws: raise Problem('there is no verb')
            if ws[0] == 'is' and len(ws) > 1 and ws[1] in PREPOSITIONS:
                p = ws[1]; _, obj, rest = self.take_arg(ws[2:]); sig = (ks, obj); f = None
                self.form('Sprep', p, p); self.form('Prep', p, p)
                if rest: raise Problem("too much after '%s'" % p)
            elif ws[0] == 'is':
                p = ' '.join(ws[1:]).lower(); sig = (ks, None); f = None; self.form('Adj', p, p)
            else:
                f = self.verb_forms(ws[0].lower(), o); p = f['base']
                for c, w in f.items(): self.form('Vk.' + c, w, p)
                if ws[1:2] == ['of']: f = {c: w + ' of' for c, w in f.items()}; p = f['base']; del ws[1]         # "character knows of opening": that it happened, but not who did it
                _, obj, rest = self.take_arg(ws[1:]) if ws[1:] else (None, None, [])
                if obj is None or rest: raise Problem("write it as 'character knows clue' or 'account is locked'")
                sig = (ks, obj)
                for c, w in f.items(): self.form('Vs.' + c, w, p)
        if p in self.verbs or p in (self.states if fixed else self.fixed): raise Problem("'%s' already has a meaning: one word, one sense" % p)
        table.setdefault(p, []).append(sig); self.shape.setdefault(p, f)

    # ---- amounts: numbers that never change unless an event changes them, such as "request has size in MB | more larger | less smaller"
    def add_amount(self, line):
        head, o = self.options(line, ('more', 'less', 'verb', 'past', 'participle', 'base', 'can')); m = re.fullmatch(r'(.+?) has (?:an? )?(.+?)(?: in (.+))?', head)
        if not m: raise Problem("write an amount as 'request has size in MB', or 'story has rating' for a plain number")
        ks = self.kind_list(m[1]); name = m[2].lower(); a = Amount(name, ks, *self.unit_of(m[3]), o.get('can') == 'be negative')
        if o.get('can', 'be negative') != 'be negative': raise Problem("write '| can be negative' if it can be below 0")
        if name in self.amounts: raise Problem("'%s' is listed twice. If several kinds have it, say 'character or door has %s'" % (name, name))
        self.amounts[name] = a; self.form('Amt', name, name)
        for k, op in (('more', '>'), ('less', '<')):
            for w in filter(None, (w.strip().lower() for w in str(o.get(k, '')).split(','))):
                if tuple(w.split()) in self.forms.get('More', {}): raise Problem("'%s' already has a meaning: one word, one sense" % w)
                self.form('More', w, (name, op)); a.words.append(w)
        if 'verb' in o:
            f = self.verb_forms(str(o['verb']).lower(), o); a.verb = f
            for c, w in f.items(): self.form('Vm.' + c, w, name)
    def unit_of(self, text):        # -> (what it is measured in: 'time', the unit or None; how many of the smallest unit it is; how it is written)
        if not text: return None, 1, None
        many, one = self.with_unit(text)
        if (many.lower(),) in self.forms['Unit']:
            for (u,), (n,) in self.forms['Unit'].items(): self.form('AU', u, ('time', n))
            return 'time', self.forms['Unit'][many.lower(),][0], many
        dim, old = next(((d, o) for d, o in self.units.items() if {one.lower(), many.lower()} & {u.lower() for u in o}), (one.lower(), ()))
        if old and not {one, many} & {*old}: raise Problem("'%s' and '%s' differ only in capitals, so a sentence could mean either. Write one of them out, as in 'in megawatts'" % (old[1], many))
        if not old or '(' in text: self.units[dim] = one, many
        for w in (one, many): self.form('AU', w, (dim, 1))
        return dim, 1, many
    def with_unit(self, text):      # "euros", "feet (foot)" -> (several, one)
        m = re.fullmatch(r"([^\s().,?'\[\]]+)(?: \(([^\s().,?'\[\]]+)\))?", text.strip())
        if not m: raise Problem("write a unit as one word: 'in MB', or with an irregular singular as 'in feet (foot)'")
        w = m[1]; long = w.isalpha() and w.islower() and len(w) > 3
        return (w, m[2]) if m[2] else (w, w[:-1]) if long and w.endswith('s') and not w.endswith('ss') else (plural(w), w) if long else (w, w)
    def add_most(self, a):          # "taller" gives "the tallest". A word that is already in use keeps its meaning
        odd = {'better': 'best', 'worse': 'worst', 'farther': 'farthest', 'further': 'furthest'}; taken = {w for c, f in self.forms.items() for k in f for w in k} | RESERVED
        for w, (_, op) in [(' '.join(k), x) for k, xs in self.forms.get('More', {}).items() for x in xs if x[0] == a.name]:
            first, *rest = w.split(); most = {'more': 'most', 'less': 'least'}.get(first) if rest else odd.get(w) or w.endswith('er') and w[:-2] + 'est'
            if most and not (not rest and most in taken): best = ' '.join([most, *rest]); self.form('Most', best, (a.name, op)); a.most.append((op, best))
    def one_sense(self, a):         # an amount shares its words with nothing else
        taken = {' '.join(k) for c in ('Noun.sg', 'Noun.pl', 'Role', 'Adj', 'Name') for k in self.forms.get(c, {})} | RESERVED | {'t', 'id', 'event', 'thing', 'kind', 'fact', 'is', 'of', 'by', 'who', 'that', 'last', 'lasts', *PREPOSITIONS}
        for w in (a.name, *a.words, *(self.units.get(a.dim) or ())):
            if w.lower() in taken: raise Problem("'%s' under AMOUNTS already has another meaning: one word, one sense" % w)
        b = a.verb and a.verb['base']
        if b and (b in self.verbs or b in self.states or b in self.fixed): raise Problem("'%s' under AMOUNTS already has another meaning: one word, one sense" % a.verb['s'])
    def quantity(self, x, dim):     # 5 MB, 1 euro, 200 ms
        if dim == 'time':
            for u in ('day', 'h', 'min', 's'):
                if x and Fraction(x) % UNITS[u] == 0: return '%d %s%s' % (x // UNITS[u], u, 's' if u == 'day' and x != UNITS[u] else '')
            return number(x) + ' ms'
        return number(x) + (' ' * (dim != '%') + self.units[dim][x != 1] if dim else '')
    def dim(self, name): return 'time' if name == 'lasts' else name and self.amounts[name].dim         # what an amount is measured in. A number of things has no name and no unit
    def size(self, name, n): return self.quantity(n, self.dim(name))
    def measured_in(self, a): return 'in ' + a.unit if a.unit else 'as a plain number'

    # ---- saying things
    def table(self):
        """Every form of every word, for the author to check: [(section, word, its other forms)]"""
        many = {k: ' '.join(p) for p, ks in self.forms.get('Noun.pl', {}).items() for k in ks if ' '.join(p) != 'persons'}
        verb = lambda b: '%s, %s, %s' % (self.shape[b]['s'], self.shape[b]['past'], self.shape[b]['pp'])
        out = [('KINDS', k, many[k]) for k in self.kinds if k in many and k not in self.verb_of and k not in ('thing', 'person')]
        out += [('EVENTS', b, verb(b) + ('; %s, %s' % (v.noun, many[v.noun]) if v.noun else '; no noun')) for b, v in self.verbs.items()]
        out += [('AMOUNTS', a.name, '; '.join(filter(None, (a.unit and 'in ' + a.unit or 'a plain number', a.changes and 'can change', a.verb and '%s, %s, %s' % (a.verb['s'], a.verb['past'], a.verb['pp']), ', '.join(a.words))))) for a in self.amounts.values()]
        return out + [(s, p, verb(p) if self.shape[p] else 'is ' + p) for s, t in (('STATES', self.states), ('FIXED', self.fixed)) for p in t]
    def kinds_text(self, ks): return ' or '.join(an(k) for k in ks)
