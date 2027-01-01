"""Every reading of a sentence.

1. All trees the loose grammar allows, keeping only those that agree with the brackets in the text.
2. Trees whose types don't fit are dropped. 3. Trees with the same formula are merged.
One left: accepted. Several: refused, each shown with the fewest brackets that single it out."""
import datetime, functools, itertools, re
from .words import NUMBER, Refused, PREPOSITIONS, UNITS, WEEK, an, exact, plural
from .grammar import RULES as ALL, LISTS, ONES
from .meaning import settle, TRUE, Meaning, Drop, Unclear, scope_problem, daily
from .resolve import Resolver, canon, opens
from .say import Say

NUMBERS = dict(zip('one two three four five six seven eight nine ten eleven twelve'.split(), range(1, 13)))
ORD = {**{w: i for i, w in enumerate('first second third fourth fifth sixth seventh eighth ninth tenth'.split(), 1)}, 'last': -1}
INDEX = {}
for _i, (_l, _r, _f) in enumerate(ALL): INDEX.setdefault(_l, []).append(_i)
CLASSES = {'Noun.sg', 'Noun.pl', 'Name', 'Role', 'Prep', 'Sprep', 'Adj', 'Unit', 'Label', 'It', 'Its', 'Num', 'One', 'Many', 'Dec', 'Frac', 'Ord', 'Amt', 'AU', 'More', 'Most', 'Date', 'Clock', 'Day', 'Of', 'By', 'Which', 'One.every', 'One.a', 'One.any', 'One.no', 'Vt.bare'} | {a + b for a in ('Vt.', 'Vi.', 'Vs.', 'Vk.', 'Vb.', 'Vm.', 'Last.', 'Occur.') for b in ('base', 's', 'past', 'pp')}
CLOSED = ('Label', 'It', 'Its', 'Num', 'One', 'Many', 'Dec', 'Frac', 'Ord', 'Date', 'Clock', 'Day', 'One.every', 'One.a', 'One.any', 'One.no')       # classes that word() knows without the word list
KNOWN = {w for _, r, _ in ALL for w in r if w.islower()} | {'it', 'its'} | set(NUMBERS) | set(ORD) | {w for ws in ONES.values() for w in ws}      # words that are in every document
PLAIN = [frozenset(w for w in r if w not in INDEX and w not in CLASSES and w not in LISTS) for _, r, _ in ALL]          # the plain words of each rule
BEGINS = {}             # word, class or symbol -> the symbols that can begin with it
for _l, _r, _f in ALL: BEGINS.setdefault(_r[0], {_r[0]}).add(_l)
for _l, _r in LISTS.items(): INDEX[_l] = []; BEGINS.setdefault(_r, {_r}).add(_l)
for _x in BEGINS:
    todo = list(BEGINS[_x])
    for _s in todo: more = BEGINS.get(_s, set()) - BEGINS[_x]; BEGINS[_x] |= more; todo += more

def split(text):
    """-> words, bracket spans"""
    toks = re.findall(r"\[|\]|'s\b|\d{4}-\d\d-\d\d(?:T[\d:]+(?:Z|[+-]\d\d:\d\d)?)?|(?<![^\s\[])-?\d+(?:\.\d+)?(?=%)|(?<![^\s\[])-?\d+\.\d+(?![\w%])|[^\s\[\],.?']+|[,.?]|'", ' '.join(text.replace('’', "'").split())); words = []; open_ = []; spans = []
    for t in toks:
        if t == '[': open_.append(len(words))
        elif t == ']':
            if not open_: raise Refused("there is a ']' without a '['")
            a = open_.pop()
            if len(words) - a > 1: spans.append((a, len(words)))
        else: words.append(t)
    if open_: raise Refused("there is a '[' without a ']'")
    if words and words[-1] not in '.?': words.append('.')
    return words, spans
def join(words, spans=()):
    out = ''
    for i, w in enumerate(words):
        out += ('' if not i or w in ',.?' or w == "'s" or w == '%' else ' ') + '[' * sum(a == i for a, _ in spans) + w + ']' * sum(b == i + 1 for _, b in spans)
    out = re.sub(r'( ?)(\]+)([,.?])', r'\2\3', out); return re.sub(r'^\[*[a-z]', lambda m: m[0].upper(), out)

def date(t, zone=None):
    """-> (first ms, last ms), in the zone of the word list, or else UTC, unless it says otherwise. Without a time of day it is the whole day"""
    d = datetime.datetime.fromisoformat(t); d = d if d.tzinfo else d.replace(tzinfo=zone or datetime.timezone.utc); ms = lambda d: int(d.timestamp() * 1000)
    if len(t) > 10 and len({d.replace(fold=i).utcoffset() for i in (0, 1)}) > 1: raise ValueError('the clocks change')          # that time comes twice or not at all
    try: return ms(d), ms(d) if len(t) > 10 else ms(d + datetime.timedelta(1)) - 1        # a day can have 23 hours
    except OverflowError: raise ValueError(t) from None         # the calendar ends with 9999-12-31
DAYS = {d.lower(): (i, i) for i, d in enumerate(WEEK)} | {'weekday': (0, 4)}
CLOCK = re.compile(r'([01]?\d|2[0-3]):[0-5]\d(:[0-5]\d)?|24:00')
def clock(t): h, m, s = [int(x) for x in (t + ':0').split(':')[:3]]; return (h % 24 * 3600 + m * 60 + s) * 1000         # 24:00 is the 0:00 that comes after it
class Chart:
    def __init__(self, words, text, spans=()):
        self.w, self.text, self.spans = words, text, spans; self.low = [t.lower() for t in text]; self.memo = {}; self.rules = {}; self.have = set(self.low)
        self.max = max(2, max((len(k) for f in words.forms.values() for k in f), default=1)); self.starts = [self.begin(i) for i in range(len(text))]
    def begin(self, i):
        """the symbols that can begin at word i, going by the first words alone. Most attempts fail here, before anything is parsed"""
        ends = range(i + 1, min(i + self.max, len(self.text)) + 1); keys = [tuple(self.low[i:j]) for j in ends]
        found = [self.low[i], *[c for c, t in self.w.forms.items() if not t.keys().isdisjoint(keys)], *[c for c in CLOSED if self.word(c, i, i + 1)], *['One.no'] * (self.low[i:i + 2] == ['no', 'one'])]
        if self.low[i] == self.w.unit: found.append('D')
        return set().union(*[BEGINS.get(x, (x,)) for x in found])
    def word(self, cls, i, j):
        """values of a word class for the words i..j"""
        t = self.text[i]; low = self.low[i]; one = j == i + 1
        if cls == 'Label': return [t] if one and re.fullmatch('[B-HJ-Z]', t) else []
        if cls in ('It', 'Its'): return [('it', i)] if one and low == cls.lower() else []
        if cls in ('Num', 'One', 'Many'):
            n = NUMBERS.get(low, int(t) if t.isdigit() else None) if one else None
            return [n] if n is not None and (cls == 'Num' or (n == 1) == (cls == 'One')) else []
        if cls == 'Ord': return [ORD.get(low) or int(t[:-2])] if one and (low in ORD or re.fullmatch('[1-9]\\d*(st|nd|rd|th)', low)) else []
        if cls in ('Dec', 'Frac'):
            n = (NUMBERS.get(low) if cls == 'Dec' else None) or (exact(t) if re.fullmatch(NUMBER, t) else None) if one else None
            return [n] if n is not None and (cls == 'Dec' or n != int(n)) else []
        if cls == 'Date':
            if not one or not re.fullmatch(r'\d{4}-.*', t): return []
            try: return [] if self.w.unit else [date(t, self.w.zone)]
            except ValueError: return []
        if cls == 'Clock': return [clock(t)] if one and CLOCK.fullmatch(t) else []
        if cls == 'Day': return [DAYS[low]] if one and low in DAYS else []
        if cls.startswith('One.'): return [i] if one and low in ONES[cls[4:]] or cls == 'One.no' and self.low[i:j] == ['no', 'one'] else []
        vs = self.w.forms.get(cls, {}).get(tuple(self.low[i:j]), ())
        return [(v, i) for v in vs] if cls in ('Noun.sg', 'Noun.pl', 'Name') else list(vs)
    def sym(self, s, i, j):
        """trees for symbol s over the words i..j: (rule, i, j, children); a word is (None, i, j, value)"""
        if s not in self.starts[i]: return []
        key = (s, i, j)
        if key in self.memo: return self.memo[key]
        self.memo[key] = out = []
        if any(a < i < b < j or i < a < j < b for a, b in self.spans): return out
        if s in CLASSES:
            if j - i <= self.max: out += [(None, i, j, v) for v in self.word(s, i, j)]
        elif s == 'D' and j == i + 2 and self.w.unit and self.low[i] == self.w.unit and self.text[i + 1].isdigit(): out.append((None, i, j, ('unit', int(self.text[i + 1]))))
        if s in LISTS: out += self.many(s, i, j)
        elif s in INDEX:
            if (s, i) not in self.rules: self.rules[s, i] = [r for r in INDEX[s] if ALL[r][1][0] in self.starts[i] and PLAIN[r] <= self.have]         # the others can't match, wherever they end
            for r in self.rules[s, i]:
                right = ALL[r][1]
                if len(right) <= j - i: out += [(r, i, j, c) for c in self.seq(right, 0, i, j)]
        elif s not in CLASSES and j == i + 1 and self.low[i] == s: out.append((None, i, j, None))
        return out
    def many(self, s, i, j):    # "A and B", "A, B and C", "A, B, and C"
        out = []
        for k in range(i + 1, j - 1):
            if self.low[k] != 'and': continue
            commas = [c for c in range(i, k) if self.low[c] == ',']; extra = commas[-1:] == [k - 1]        # a comma before 'and' takes three
            if extra and len(commas) < 2: continue
            cuts = [i - 1, *commas, *[k] * (not extra)]; ts = [self.sym(LISTS[s], a + 1, b) for a, b in zip(cuts, cuts[1:])] + [self.sym(LISTS[s], k + 1, j)]
            out += [(s, i, j, c) for c in itertools.product(*ts)]
        return out
    def seq(self, right, n, i, j):
        if n == len(right) - 1: return [(t,) for t in self.sym(right[n], i, j)]
        rest = len(right) - n - 1; s = right[n]; out = []
        if s not in self.starts[i]: return out
        if s not in INDEX and s not in CLASSES:             # a plain word: cheap to reject
            return [((None, i, i + 1, None), *c) for c in self.seq(right, n + 1, i + 1, j)] if self.low[i] == s else []
        for k in range(i + 1, j - rest + 1):
            if right[n + 1] not in self.starts[k]: continue
            left = self.sym(s, i, k)
            if left: out += [(t, *c) for c in self.seq(right, n + 1, k, j) for t in left]
        return out
    def trees(self, start):
        ts = self.sym(start, 0, len(self.text)) if self.text else []; return [t for t in ts if set(self.spans) <= cover(t)] if self.spans else ts
def cover(t):
    if t[0] is None: return {(t[1], t[2])}
    return {(t[1], t[2])}.union(*[cover(c) for c in t[3]])
def build(t):
    if t[0] is None: return t[3]
    if t[0] in LISTS: return ('list', *map(build, t[3]))
    right, f = ALL[t[0]][1:]
    return f(*[build(c) for s, c in zip(right, t[3]) if s in INDEX or s in CLASSES])

class Reading:
    def __init__(self, formula, its, ask=None): self.formula, self.its, self.ask = formula, its, ask; self.trees = []; self.text = ''; self.opens = opens(formula); self.plain = True      # plain: brackets can say it
class Many(Refused):
    def __init__(self, rs):
        self.readings = rs
        Refused.__init__(self, 'it has %d readings:' % len(rs) + ''.join('\n    %s%s' % (r.text, '   (%s)' % r.opens[0] if r.opens else '') for r in rs))

HINTS = {'should': "'should' lets the reader ignore it. Say 'must'", 'shall': "say 'must'", 'can': "say 'must', or 'Only ... may ...'", 'could': "say 'must' or 'must not'", 'might': "say 'must' or 'must not'",
    'they': "'they' can mean one or many. Repeat 'the ...'", 'them': "'them' can mean one or many. Repeat 'the ...'", 'their': "'their' can mean one or many. Repeat 'the ...'", 'he': "repeat 'the ...'", 'she': "repeat 'the ...'", 'him': "repeat 'the ...'", 'her': "repeat 'the ...'",
    'this': "say 'the ...'", 'these': "say 'the ...' or 'every ...'", 'all': "'all' can mean together or each. Say 'every ...'", 'both': "say 'every ...', or name the two", 'either': "'either' can mean exactly one. Leave it out: 'or' means at least one of them", 'some': "say 'a ...' or 'at least 1 ...'", 'many': 'give a number', 'few': 'give a number', '%': "say 'at least 90% of ... must ...', or 'at most 5% of ... may ...'", 'as': "compare the amounts themselves: 'the ... of ... must be the ... of ...'. For how many, say 'the number of ... must be the number of ...'", 'fewest': "those with none at all may count or not. Say 'fewer ... than every ...'", 'half': "say 'at least 50% of ...'", 'several': 'give a number', 'most': "say 'more than 50% of ...', or give a number",
    'unless': "put it at the end of one rule, with something that is so: '..., unless the door is locked', or that has happened: '..., unless Ana has opened the door'", 'first': "say 'for the first time', or put it in the rule: '... after the first failure'", 'last': "say 'for the last time', or 'after the last ... of ...'", 'average': "say 'the average ... of all ...', with an amount from the word list", 'total': "say 'the total ... of all ...', with an amount from the word list", 'except': "describe the exceptions: 'every ... that is not ...'", 'until': "say 'from ... until ...'", 'since': "say 'after ...' for time or 'when ...' for a cause", 'because': "a reason isn't part of a rule. Leave it out",
    'soon': 'give a time limit', 'immediately': 'give a time limit', 'usually': "a rule has no exceptions. Say 'every' or give a number", 'often': 'give a number', 'sometimes': "say 'at least 1 time'", 'why': "ask 'who', 'what', 'which', 'how many', 'when' or a yes-or-no question", 'where': "ask 'which ...'", 'each': "say 'every ...'", 'been': "'has been' goes with what someone does: 'has been opened by Ana'. For what is so, say 'was', or 'must already be'"}
def told(w): return HINTS[w] if HINTS[w].startswith(("'%s'" % w, 'a ')) else "'%s': %s" % (w, HINTS[w])
def where(words):
    p, k = next(((p, k) for p, sigs in words.states.items() if p in PREPOSITIONS for _, ks in sigs for k in ks), (None, None)); return "'where': ask 'Which %s is ... %s now?'" % (k, p) if p else told('where')
def hint(words, text, far):          # far: how many words could be read
    """An unknown word, or a wording that is refused on purpose"""
    low = [t.lower() for t in text]; known = {w for f in words.forms.values() for k in f for w in k} | KNOWN | {words.unit}
    for i, w in enumerate(low):
        if re.fullmatch(r'\d{4}-.*', w):
            if words.unit: return "a story counts in %ss, so it has no dates" % words.unit
            try: date(text[i], words.zone)
            except ValueError as e: return "the clocks change that day, so '%s' comes twice or not at all. Say which with '+01:00' or the like after it" % text[i] if 'clocks' in str(e) else "'%s' is not a date: write 2026-01-31, or 2026-01-31T14:00" % text[i]
        if words.unit and (w,) not in words.forms['Unit'] and (w,) not in words.forms.get('AU', {}) and any(w in (u, plural(u)) for u in UNITS): return "this story counts in %ss, so give the time in %ss" % (words.unit, words.unit)
        if re.fullmatch(r'\d[\d.]*[a-z%]\S*', w): return "put a space after the number: '%s'" % re.sub(r'^([\d.]+)', r'\1 ', text[i])
        if w in known or re.fullmatch(NUMBER, w) or re.fullmatch(r"[a-z]|[,.?]|'s|\d{4}-.*", w): continue
        if w == 'where': return where(words)
        if w in ('am', 'pm', 'noon', 'midnight') or re.fullmatch(r'\d+(am|pm)', w): return "write times of day like 17:00, as in 'between 9:00 and 17:00'"
        if low[i - 2:i] == ['on', 'a'] and w in DAYS or CLOCK.fullmatch(w) and 'between' in (low[i - 1], low[i - 3]): continue
        if re.fullmatch(r'[\d:]+:\d+', w): return "'%s' is not a time of day" % w if not CLOCK.fullmatch(w) else "a time of day goes in 'between 9:00 and 17:00'. For one day, write 2026-01-31T14:00"
        if w in DAYS or w[:-1] in DAYS: return "a day of the week goes in 'on a Friday' or 'on a weekday', and only one of them"
        if w in ('over', 'above', 'under', 'below') and re.fullmatch(NUMBER, ''.join(low[i + 1:i + 2])): return "'%s': say '%s than'" % (w, 'more' if w in ('over', 'above') else 'less')
        return HINTS.get(w) and told(w) or "'%s' is not in the language or the word list" % text[i]
    s = ' '.join(low)
    if m := re.search(r'\b(\d+) , (\d{3})\b', s): return "write %s%s, without a comma" % m.groups()
    if re.search(r'\bmay not\b', s): return "'may not' can mean must not, or might not. Say 'must not'"
    if re.search(r'\bmay\b', s) and not re.search(r'\b(no|only)\b', s): return "'may' alone allows something and rules nothing out, so there is nothing to check. Say 'Only ... may ...' or 'No ... may ...'"
    m = re.search(r"^(?!when|if|while)[^,]*\b(not|never|no)\b (?!(?:\w+ )*?(?:that|which) )[^,]*?\b(a|an)\b (?!start|end)", s)
    if m: return "after '%s', say 'any', not 'a': '%s ... a ...' can mean none, or not one of them" % (m[1], m[1])
    if re.search(r'\bnot\b.*\bevery\b', s): return "'not ... every' can mean none, or not all. Say 'any' for none"
    if re.search(r'\bnot\b.*\band\b', s): return "'not ... and ...' can mean neither, or not both. Say 'or' for neither"
    if (m := re.search(r'\bhalf (?:of )?(?:all |the )?(\w+)', s)) and not any(k[0] == m[1] for k in words.forms.get('Amt', ())) and m[1] not in ('average', 'total', 'a', 'an'): return told('half')
    pl = words.forms.get('Noun.pl', {}); first = next((i for i in range(len(low)) if any((tuple(low[i:j]) in pl) for j in range(i + 1, i + 4))), None)
    if first is not None and (first == 0 or low[first - 1] in ('when', 'if', ',', 'must', 'and', 'that') or not low[first - 1].isdigit() and low[first - 1] not in NUMBERS and low[first - 1] not in ('any', 'the', 'many', 'which', 'two', '2')):
        return "'%s' without a number can mean usually, or every one. Say 'every ...' or give a number" % text[first]
    for m in re.finditer(r'\b(\d+|%s|twice) (?:times )?(\w+(?: \w+)?) than\b' % '|'.join(NUMBERS), s):
        if more := words.forms.get('More', {}).get(tuple(m[2].split())): return "'%s': compare the amounts themselves: 'the %s of ... must be at least %s the %s of ...'" % (m[0][:-5], more[0][0], m[1] if m[1] == 'twice' else m[1] + ' times', more[0][0])
    m = re.search(r'(?<!least )(?<!most )(?<!exactly )(?<!than )\b(\d+|%s) (\w+)' % '|'.join(NUMBERS), s)
    if m and (m[2] == 'times' or tuple([m[2]]) in pl): return "'%s %s' can mean exactly or at least. Say which" % (m[1], m[2])
    if m := re.search(r"\b(if|unless)\b (?:(?!\b(?:that|who)\b)[^,])*?(?<!has )(?<!have )(?<!already )(?<!is )(?<!be )(?<!been )(?<!was )(?<!by )\b(%s)\b" % '|'.join(sorted({re.escape(' '.join(k)) for c in ('Vt.past', 'Vi.past') for k in words.forms.get(c, ())}) or ['$.']), s): pp = words.shape[next(v for c in ('Vt.past', 'Vi.past') for v in words.forms.get(c, {}).get(tuple(m[2].split()), ()))]['pp']; return "'%s ... %s' can mean ever, or by then. For by then, say '%s ... has %s%s'" % (m[1], m[2], m[1], pp, ' ... now' if m[1] == 'unless' and 'must not' not in s and ' may ' not in s and ' always ' not in s and not re.search(r'\b(when|at the end of)\b', s) else '')
    for i, w in enumerate(low):
        if w in HINTS and i >= far and (w != 'last' or low[i - 1] == 'the') and (w, low[i - 1]) not in (('each', 'must'), ('most', 'at'), ('total', 'in')): return told(w)         # not "must last", "must each", "at most" or "in total"
    if re.search(r'\b(happen|happens|happened|arrive|arrives|arrived|come|comes|came) [.?]$', s): return "say when, such as '%s after ...'" % low[-2]
    if m := re.search(r'\b(know|knows|knew|known) (that|who|which|what|whether|when|where) ', s):
        if m[2] != 'that' or ('knows',) in words.forms.get('Vb.s', {}): return "someone knows one thing that happened, such as 'who opened the door' or 'that Ana opened the door', or one that is so, such as 'that the door is locked'"
        return "what someone knows is something that happened: 'knows who opened the door' or 'knows that Ana opened the door'. To say that they know what is so, add a line such as 'character knows that' under STATES"
    if re.search(r'^(if|when|while)\b[^,]*\.$', s): return "put a comma after the '%s ...' part" % low[0]
def explain(words, text, start):
    """Why nothing could be read: a hint, or how far it got"""
    for i, t in enumerate(text):        # would 'any' for 'a', or the other way round, be a sentence?
        for x in ({'a': ('any',), 'an': ('any',), 'any': ('a', 'every'), 'some': ('a', 'any'), 'less': ('fewer',), 'fewer': ('less',), 'someone': ('anyone',), 'somebody': ('anybody',), 'anyone': ('everyone', 'someone'), 'anybody': ('everybody', 'somebody')}.get(t.lower(), ())):
            new = [*text[:i], x, *text[i + 1:]]
            if Chart(words, new).trees(start):
                if x[:3] == 'any' != x: return "after 'not', 'no' or 'never', say '%s', not '%s': 'not ... %s' can mean none, or not one of them" % (x, t.lower(), t.lower())
                if t.lower()[:3] == 'any' != t.lower(): return "'%s' goes with 'not', 'no', 'only' or a description. Here say '%s' or '%s'" % (t.lower(), t.lower().replace('any', 'every'), t.lower().replace('any', 'some'))
                noun = text[i + 1]
                if t.lower() == 'some': return told('some')
                if x == 'fewer': return "for things that are counted, say 'fewer than'"
                if x == 'less': return "for an amount, say 'less than'"
                if x == 'any' and noun == 'moment' and not {'not', 'no', 'never', 'nobody'} & {y.lower() for y in text[:i]}: return "'at a moment' can mean at one of them or all the time. " + ("Say 'at some moment during ...' or 'throughout ...'" if 'during' in text[i + 1:i + 3] else "For all the time, say 'at every moment'")
                if x == 'any': return "after 'not', 'no' or 'never', say 'any %s', not '%s %s': 'not ... a ...' can mean none, or not one of them" % (noun, t.lower(), noun)
                if t.lower() == 'any': return "'any %s' goes with 'not', 'no', 'only' or a description. Here say 'every %s' or '%s'" % (noun, noun, an(noun))
    c = Chart(words, text); far = next((j for j in range(len(text), 0, -1) if any(c.sym(sy, 0, j) for sy in INDEX)), 0); h = hint(words, text, far)
    if h: return h
    return "it isn't a sentence this language knows. It could be followed up to '%s'" % join(text[:far]) if far > 1 else "it isn't a sentence this language knows"

TOO_LONG = 'this is too long to read in one piece. Write it as several shorter ones'; LONGEST = 400         # words. Reading takes far longer the longer a sentence is
def not_too_long(f):            # Python gives up on trees that are very deep
    def g(*a, **k):
        try: return f(*a, **k)
        except RecursionError: pass
        raise Refused(TOO_LONG)
    return functools.wraps(f)(g)
@not_too_long
def readings(words, text, start=None):
    """-> (readings, reasons for the readings that were dropped)"""
    toks, spans = split(text)
    if not toks: raise Refused('there is no sentence here')
    if len(toks) > LONGEST: raise Refused(TOO_LONG)
    start = start or ('QUESTION' if toks[-1:] == ['?'] else 'CLAIM')
    ts = Chart(words, toks, spans).trees(start)
    if not ts: raise Refused('no reading fits those brackets' if spans and Chart(words, toks).trees(start) else explain(words, toks, start))
    found = {}; drops = []; seen = {}
    for t in ts:
        try:
            tree = build(t); key = repr(tree)
            if key not in seen:
                seen[key] = []
                p = scope_problem(tree)
                m = Meaning(words); ask = None
                f = m.sentence(tree) if start == 'CLAIM' else m.question(tree)
                if start != 'CLAIM': ask = f[:2]; f = f[2]
                if ask and ask[1]: f = ('q', 'ex', ask[1], m.vars[ask[1]].noun, TRUE, f)      # the thing asked for can be referred to
                good, no = Resolver(words, m, sorted(named(words, tree))).results(f); good = [(settle(m, g), its) for g, its in good]; drops += [e for e in no if e.from_words]
                if p := p or next(filter(None, (daily(g, m, start == 'CLAIM' and any(x[0] not in ('did', 'didnot') for x in m.main(tree))) for g, _ in good)), None): raise Unclear(p)
                seen[key] = [(g, its, ask, repr((ask and ask[0], canon(g)))) for g, its in good]
        except Drop as e: drops.append(e); continue
        for g, its, ask, k in seen[key]: found.setdefault(k, Reading(g, its, ask)).trees.append(t)
    rs = list(found.values())
    if not rs:
        best = max(drops, key=lambda e: (e.from_words, not e.vague, len(e.why)))
        raise Refused(best.why)
    if len(rs) > 1: label(words, rs, toks, spans)
    else: rs[0].text = join(toks, spans)
    return rs, list(dict.fromkeys(e.why for e in drops if e.from_words))
def named(words, tree):         # the names in a tree, with their places
    if tree[:1] == ('name',) and tree[1] in words.names: return {(tree[2], tree[1])}
    return {x for c in tree if isinstance(c, tuple) for x in named(words, c)}
def label(words, rs, toks, spans):
    """Gives every reading a text that says only this one: with the fewest brackets, with names in place of 'it', or with both"""
    covers = [(r, cover(t)) for r in rs for t in r.trees]
    def fewest(r, others):
        others = [c for x, c in covers if x is not r and x in others]
        cands = [sorted((p for p in cover(t) if 1 < p[1] - p[0] < len(toks) - 1), key=lambda p: p[1] - p[0]) for t in r.trees]         # all in one tree, or they wouldn't fit together
        ps = next((ps for k in range(5) for cand in cands for ps in itertools.combinations(cand, k) if not any(map(set(ps).issubset, others))), None)
        return None if ps is None else [*spans, *[p for p in ps if p not in spans]]
    for r in rs:
        ps = fewest(r, rs); out = list(toks)
        if ps is None:
            ps = fewest(r, [x for x in rs if x.its == r.its])
            for p, x in r.its.items(): out[p] = x if out[p].lower() == 'it' else x + "'s"
        r.text = join(out, ps or spans)
        if ps is None: r.plain = False; r.opens = ['no brackets say this. It means: ' + Say(words).of(r.formula)]
def read(words, text, notes=None, start=None):
    """The one reading of a sentence, or Refused with the reason"""
    rs, dropped = readings(words, text, start)
    if len(rs) > 1 and not (all(r.opens for r in rs) and len({r.opens[0] for r in rs}) == 1): raise Many(rs)      # brackets don't help when all of them have the same thing wrong
    if rs[0].opens: raise Refused(rs[0].opens[0])
    if notes is not None: notes += dropped
    return rs[0]
