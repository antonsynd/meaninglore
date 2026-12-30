"""Every reading of a sentence.

1. All trees the loose grammar allows, keeping only those that agree with the brackets in the text.
2. Trees whose types don't fit are dropped. 3. Trees with the same formula are merged.
One left: accepted. Several: refused, each shown with the fewest brackets that single it out."""
import itertools, re
from .words import Refused
from .grammar import RULES as ALL, ONES
from .meaning import Meaning, Drop, Unclear, scope_problem
from .resolve import Resolver, canon, opens
from .say import Say

NUMBERS = dict(zip('one two three four five six seven eight nine ten eleven twelve'.split(), range(1, 13)))
INDEX = {}
for _i, (_l, _r, _f) in enumerate(ALL): INDEX.setdefault(_l, []).append(_i)
CLASSES = {'Noun.sg', 'Noun.pl', 'Name', 'Role', 'Prep', 'Sprep', 'Adj', 'Fadj', 'Unit', 'Label', 'It', 'Its', 'Num', 'One', 'Many', 'Date', 'Of', 'By', 'Which', 'One.every', 'One.a', 'One.any', 'One.no'} | {a + b for a in ('Vt.', 'Vi.', 'Vs.', 'Vb.', 'Occur.') for b in ('base', 's', 'past', 'pp')}

def split(text):
    """-> words, bracket spans"""
    toks = re.findall(r"\[|\]|'s\b|\d{4}-\d\d-\d\d(?:T[\d:]+)?|[^\s\[\],.?']+|[,.?]|'", ' '.join(text.replace('’', "'").split())); words = []; open_ = []; spans = []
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
        out += ('' if not i or w in ',.?' or w == "'s" else ' ') + '[' * sum(a == i for a, _ in spans) + w + ']' * sum(b == i + 1 for _, b in spans)
    out = re.sub(r'( ?)(\]+)([,.?])', r'\2\3', out); return re.sub(r'^\[*[a-z]', lambda m: m[0].upper(), out)

class Chart:
    def __init__(self, words, text, spans=()):
        self.w, self.text, self.spans = words, text, spans; self.low = [t.lower() for t in text]; self.memo = {}
        self.max = max(2, max((len(k) for f in words.forms.values() for k in f), default=1))
    def word(self, cls, i, j):
        """values of a word class for the words i..j"""
        t = self.text[i]; low = self.low[i]; one = j == i + 1
        if cls == 'Label': return [t] if one and re.fullmatch('[B-HJ-Z]', t) else []
        if cls in ('It', 'Its'): return [('it', i)] if one and low == cls.lower() else []
        if cls in ('Num', 'One', 'Many'):
            n = NUMBERS.get(low, int(t) if t.isdigit() else None) if one else None
            return [n] if n is not None and (cls == 'Num' or (n == 1) == (cls == 'One')) else []
        if cls == 'Of': return ['of'] if one and low == 'of' else []
        if cls == 'By': return ['by'] if one and low == 'by' else []
        if cls == 'Which': return ['which'] if one and low in ('which', 'what') else []
        if cls == 'Date':
            if not one or not re.fullmatch(r'\d{4}-.*', t): return []
            import datetime
            return [int(datetime.datetime.fromisoformat(t).replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)]
        if cls.startswith('One.'): return [i] if one and low in ONES[cls[4:]] or cls == 'One.no' and self.low[i:j] == ['no', 'one'] else []
        if cls.startswith('Occur.'):
            f = cls[6:]; return [k for k, ws in (('happen', dict(base='happen', s='happens', past='happened')), ('arrive', dict(base='arrive', s='arrives', past='arrived')), ('come', dict(base='come', s='comes', past='came')), ('start', dict(base='start', s='starts', past='started')), ('end', dict(base='end', s='ends', past='ended'))) if one and ws.get(f) == low]
        vs = self.w.forms.get(cls, {}).get(tuple(self.low[i:j]), ())
        return [(v, i) for v in vs] if cls in ('Noun.sg', 'Noun.pl', 'Name') else list(vs)
    def sym(self, s, i, j):
        """trees for symbol s over the words i..j: (rule, i, j, children); a word is (None, i, j, value)"""
        key = (s, i, j)
        if key in self.memo: return self.memo[key]
        self.memo[key] = out = []
        if any(a < i < b < j or i < a < j < b for a, b in self.spans): return out
        if s in CLASSES:
            if j - i <= self.max: out += [(None, i, j, v) for v in self.word(s, i, j)]
        elif s == 'D' and j == i + 2 and self.w.unit and self.low[i] == self.w.unit and self.text[i + 1].isdigit(): out.append((None, i, j, ('unit', int(self.text[i + 1]))))
        if s in INDEX:
            for r in INDEX[s]:
                right = ALL[r][1]
                if len(right) <= j - i: out += [(r, i, j, c) for c in self.seq(right, 0, i, j)]
        elif s not in CLASSES and j == i + 1 and self.low[i] == s: out.append((None, i, j, None))
        return out
    def seq(self, right, n, i, j):
        if n == len(right) - 1: return [(t,) for t in self.sym(right[n], i, j)]
        rest = len(right) - n - 1; s = right[n]; out = []
        if s not in INDEX and s not in CLASSES:             # a plain word: cheap to reject
            return [((None, i, i + 1, None), *c) for c in self.seq(right, n + 1, i + 1, j)] if self.low[i] == s else []
        nxt = right[n + 1]; plain = nxt not in INDEX and nxt not in CLASSES
        for k in range(i + 1, j - rest + 1):
            if plain and self.low[k] != nxt: continue
            left = self.sym(s, i, k)
            if left: out += [(t, *c) for c in self.seq(right, n + 1, k, j) for t in left]
        return out
    def trees(self, start):
        ts = self.sym(start, 0, len(self.text)); return [t for t in ts if set(self.spans) <= cover(t)] if self.spans else ts
def cover(t):
    if t[0] is None: return {(t[1], t[2])}
    return {(t[1], t[2])}.union(*[cover(c) for c in t[3]])
def build(t):
    if t[0] is None: return t[3]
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
    'this': "say 'the ...'", 'these': "say 'the ...' or 'every ...'", 'all': "'all' can mean together or each. Say 'every ...'", 'both': "say 'every ...', or name the two", 'some': "say 'a ...' or 'at least 1 ...'", 'many': 'give a number', 'few': 'give a number', 'several': 'give a number', 'most': 'give a number',
    'unless': "say what must happen, and describe the exceptions: 'every ... that is not ...'", 'except': "describe the exceptions: 'every ... that is not ...'", 'until': "say 'from ... until ...'", 'since': "say 'after ...' for time or 'when ...' for a cause", 'because': "a reason isn't part of a rule. Leave it out",
    'has been': "say 'was', or 'must already be'", 'soon': 'give a time limit', 'immediately': 'give a time limit', 'usually': "a rule has no exceptions. Say 'every' or give a number", 'often': 'give a number', 'sometimes': "say 'at least 1 time'", 'why': "ask 'who', 'what', 'which', 'how many', 'when' or a yes-or-no question", 'where': "ask 'which ...'", 'each': "say 'every ...'", 'been': "say 'was', or 'must already be'"}
def told(w): return HINTS[w] if HINTS[w].startswith(("'%s'" % w, 'a ')) else "'%s': %s" % (w, HINTS[w])
def hint(words, text):
    """An unknown word, or a wording that is refused on purpose"""
    low = [t.lower() for t in text]; known = {w for f in words.forms.values() for k in f for w in k} | {w for _, r, _ in ALL for w in r if w.islower()} | {words.unit, 'it', 'its', 'of', 'by', 'which', 'what'} | set(NUMBERS) | {'happen', 'happens', 'happened', 'arrive', 'arrives', 'arrived', 'come', 'comes', 'came', 'start', 'starts', 'started', 'end', 'ends', 'ended'} | {x for v in ONES.values() for x in v}
    for i, w in enumerate(low):
        if w in known or w.isdigit() or re.fullmatch(r"[a-z]|[,.?]|'s|\d{4}-.*", w): continue
        return HINTS.get(w) and told(w) or "'%s' is not in the language or the word list" % text[i]
    s = ' '.join(low)
    if re.search(r'\bmay not\b', s): return "'may not' can mean must not, or might not. Say 'must not'"
    if re.search(r'\bmay\b', s) and not re.search(r'\b(no|only)\b', s): return "'may' alone allows something and rules nothing out, so there is nothing to check. Say 'Only ... may ...' or 'No ... may ...'"
    m = re.search(r"^(?!when|if|while)[^,]*\b(not|never|no)\b (?!(?:\w+ )*?(?:that|which) )[^,]*?\b(a|an)\b (?!start|end)", s)
    if m: return "after '%s', say 'any', not 'a': '%s ... a ...' can mean none, or not one of them" % (m[1], m[1])
    if re.search(r'\bnot\b.*\bevery\b', s): return "'not ... every' can mean none, or not all. Say 'any' for none"
    if re.search(r'\bnot\b.*\band\b', s): return "'not ... and ...' can mean neither, or not both. Say 'or' for neither"
    pl = words.forms.get('Noun.pl', {}); first = next((i for i in range(len(low)) if any((tuple(low[i:j]) in pl) for j in range(i + 1, i + 4))), None)
    if first is not None and (first == 0 or low[first - 1] in ('when', 'if', ',', 'must', 'and', 'that') or not low[first - 1].isdigit() and low[first - 1] not in NUMBERS and low[first - 1] not in ('any', 'the', 'many', 'which', 'two', '2')):
        return "'%s' without a number can mean usually, or every one. Say 'every ...' or give a number" % text[first]
    m = re.search(r'(?<!least )(?<!most )(?<!exactly )(?<!than )\b(\d+|%s) (\w+)' % '|'.join(NUMBERS), s)
    if m and (m[2] == 'times' or tuple([m[2]]) in pl): return "'%s %s' can mean exactly or at least. Say which" % (m[1], m[2])
    for w in low:
        if w in HINTS: return told(w)
    if re.search(r'^(if|when|while)\b[^,]*\.$', s): return "put a comma after the '%s ...' part" % low[0]
def explain(words, text, start):
    """Why nothing could be read: a hint, or how far it got"""
    for i, t in enumerate(text):        # would 'any' for 'a', or the other way round, be a sentence?
        for x in ({'a': ('any',), 'an': ('any',), 'any': ('a', 'every'), 'some': ('a', 'any')}.get(t.lower(), ())):
            new = [*text[:i], x, *text[i + 1:]]
            if Chart(words, new).trees(start):
                noun = text[i + 1]
                if x == 'any': return "after 'not', 'no' or 'never', say 'any %s', not '%s %s': 'not ... a ...' can mean none, or not one of them" % (noun, t.lower(), noun)
                if t.lower() == 'any': return "'any %s' goes with 'not', 'no', 'only' or a description. Here say 'every %s' or '%s'" % (noun, noun, words.an(noun))
    h = hint(words, text)
    if h: return h
    c = Chart(words, text); far = max((j for sy in INDEX for j in range(1, len(text) + 1) if c.sym(sy, 0, j)), default=0)
    return "it isn't a sentence this language knows. It could be followed up to '%s'" % join(text[:far]) if far > 1 else "it isn't a sentence this language knows"

def readings(words, text, start=None):
    """-> (readings, reasons for the readings that were dropped)"""
    toks, spans = split(text); start = start or ('QUESTION' if toks[-1:] == ['?'] else 'CLAIM')
    ts = Chart(words, toks, spans).trees(start)
    if not ts: raise Refused('no reading fits those brackets' if spans and Chart(words, toks).trees(start) else explain(words, toks, start))
    m0 = Meaning(words); found = {}; drops = []; unclear = []; seen = {}
    for t in ts:
        try:
            tree = build(t); key = repr(tree)
            if key not in seen:
                seen[key] = []
                if (b := m0.adjectival(tree)): raise Drop("'%s' is something that lasts here. For the action, say who does it: 'be %s by ...'" % (b, b))
                p = scope_problem(tree)
                m = Meaning(words); ask = None
                f = m.sentence(tree) if start == 'CLAIM' else m.question(tree[1])
                if start != 'CLAIM': ask = f[:2]; f = f[2]
                if ask and ask[1]: f = ('q', 'ex', ask[1], m.vars[ask[1]].noun, TRUE_, f)      # the thing asked for can be referred to
                names = [(i, n) for i in range(len(toks)) for j in range(i + 1, min(len(toks), i + 1 + 4)) for n in words.forms.get('Name', {}).get(tuple(x.lower() for x in toks[i:j]), ())]
                good, no = Resolver(words, m, names).results(f); drops += [e for e in no if e.from_words]
                if p: raise Unclear(p)
                seen[key] = [(g, its, ask, repr((ask and ask[0], canon(g)))) for g, its in good]
        except Drop as e: drops.append(e); continue
        except Unclear as e: unclear.append(e); seen[key] = []; continue
        for g, its, ask, k in seen[key]: found.setdefault(k, Reading(g, its, ask)).trees.append(t)
    rs = list(found.values())
    if unclear: raise unclear[0]
    if not rs:
        best = max(drops, key=lambda e: (e.from_words, 'is something that lasts here' not in e.why, 'has no time' not in e.why, len(e.why)))
        raise Refused(best.why if best.from_words else hint(words, toks) or best.why)
    if len(rs) > 1: label(words, rs, toks, spans)
    else: rs[0].text = join(toks, spans)
    return rs, list(dict.fromkeys(e.why for e in drops if e.from_words))
from .meaning import TRUE as TRUE_
def label(words, rs, toks, spans):
    cover_ = [(n, cover(t)) for n, r in enumerate(rs) for t in r.trees]
    for n, r in enumerate(rs):
        cand = sorted({p for t in r.trees for p in cover(t) if p[1] - p[0] > 1 and p[1] - p[0] < len(toks) - 1}, key=lambda p: p[1] - p[0]); r.text = None
        for k in (0, 1, 2, 3):
            for ps in itertools.combinations(cand, k):
                if all(m == n for m, c in cover_ if set(ps) <= c): r.text = join(toks, [*spans, *[p for p in ps if p not in spans]]); break
            if r.text: break
        if not r.text:
            out = list(toks)
            for p, x in r.its.items(): out[p] = x if out[p].lower() == 'it' else x + "'s"
            r.text = join(out, spans)
            if not r.its: r.plain = False; r.opens = ['no brackets say this. It means: ' + Say(words).of(r.formula)]
def read(words, text, notes=None, start=None):
    """The one reading of a sentence, or Refused with the reason"""
    rs, dropped = readings(words, text, start)
    if len(rs) > 1: raise Many(rs)
    if rs[0].opens: raise Refused(rs[0].opens[0])
    if notes is not None: notes += dropped
    return rs[0]
