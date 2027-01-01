"""Meaninglore on the command line.

  python3 -m meaninglore check FILE [--log LOG]       refused sentences, broken rules, gaps, contradictions, answers to the questions
  python3 -m meaninglore read FILE ["a sentence"]     say back what each rule means, or what one sentence means
  python3 -m meaninglore words FILE                   every form of every word in the word list
  python3 -m meaninglore ask FILE "a question?" [--log LOG]
  python3 -m meaninglore clash FILE --for NAME [--size N]   can NAME always keep the rules, whatever the others do?   (needs z3-solver)"""
import argparse, signal, sys
from . import Document, Problem, Refused, read
def main(argv=None):
    p = argparse.ArgumentParser(prog='meaninglore', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('what', choices=('check', 'read', 'ask', 'clash', 'words')); p.add_argument('file'); p.add_argument('sentence', nargs='?'); p.add_argument('--log')
    p.add_argument('--for', dest='who', action='append', default=[]); p.add_argument('--size', type=int, default=1); a = p.parse_args(argv)
    try:
        d = Document(open(a.file, encoding='utf-8').read(), open(a.log, encoding='utf-8') if a.log else None)
        return {'check': check, 'read': read_all, 'ask': ask, 'clash': clash, 'words': words}[a.what](d, a)
    except (Problem, Refused, OSError) as e: print(e); return 2
def refused(d):
    for no, s, why in d.problems: print('line %d is refused: %s\n  %s\n' % (no, s, why))
def check(d, a):
    refused(d)
    def show_reports(rs, tab=''):
        last = None
        for kind, line, source, fact, text in sorted(rs, key=lambda r: -1 if r[1] is None else r[1]):
            if d.where(line) != last: last = d.where(line); print(tab + last)
            print('%s  %s: %s' % (tab, kind, text))
    rs = [] if d.choices else d.reports(); show_reports(rs); ps = d.paths(); skipped = any(m[0] != 'if' for ms in d.marks.values() for m in ms)
    for what, more in ps:
        if what is None: print('the solver gave up on %d of the checks with scenes left out' % len(more)); continue
        if what: print(d.takes(what))
        show_reports(more, '  ' * bool(what))
    if not rs and not ps and (d.scenes or d.history.events): print('no gaps, contradictions or broken rules' + ', ' * bool(d.marks) + ' and '.join(['whatever is picked'] * bool(d.choices) + ['whichever scenes are skipped'] * skipped))
    if skipped and d.questions: print('the answers are for the story with every scene in it:' if not d.choices else 'the answers are for the story with nothing skipped:')
    for no, s, r in d.questions: answer(d, s + ' ', r)
    return int(bool(rs or ps or d.problems))
def answer(d, q, r):            # one line, or one for each way to pick
    got = d.answers(r)
    if len(got) == 1 and not got[0][0]: print(q + got[0][1]); return
    if q: print(q.strip())
    for what, a in got: print('  ' * bool(q) + '%s %s' % (d.takes(what), a))
    if len(got) == 1: print('  ' * bool(q) + "(there are too many choices to go through them all)")
def show(d, r): print('  = ' + ('' if not r.ask else {'yes': 'is it so that ', 'number': 'how many: ', 'when': 'at what times: ', 'list': 'list them: ', 'amount': 'how much: ', 'more': 'how much more: ', 'each': 'how many for each: ', 'long': 'how long: ', 'share': ''}[r.ask[0]]) + d.say.of(r.formula).removeprefix('at some moment: ' if r.ask and r.ask[0] == 'long' else ''))
def read_all(d, a):
    if a.sentence: r = read(d.words, a.sentence, n := []); show(d, r); [print('  another reading was ruled out: ' + x) for x in n]; return 0
    for no, s, f in d.rules: print('%s\n  = %s' % (s, d.say.of(f)), *['  another reading was ruled out: ' + n for m, _, n in d.notes if m == no], sep='\n')
    for no, s, r in d.questions: print(s); show(d, r)
    refused(d); return int(bool(d.problems))
def words(d, a):
    last = None
    for section, w, forms in d.words.table():
        if section != last: print(section); last = section
        print('  %-14s %s' % (w, forms))
    return 0
def ask(d, a): answer(d, '', read(d.words, a.sentence or '', None, 'QUESTION')); return 0
def clash(d, a):
    from . import solve
    refused(d)
    if not a.who: raise Problem("say who has to keep the rules: --for 'the server'")
    r, h, core = solve.trap(d, [f for _, _, f in d.rules], a.who, a.size); who = ' and '.join(a.who)
    if r == 'none': print('No clash found with small numbers of everything (%d or more of each): %s can always keep the rules.' % (a.size, who)); return 0
    if r == 'unknown': print("The solver found no answer: it ran out of time, or the answer depends on more things happening than it can look at."); return 3
    if r == 'stuck': print("The rules that aren't up to %s can't all be kept, whatever happens, so there is nothing to look for. Try them on their own." % who); return 3
    print('These rules clash:' if len(core) > 1 else "%s can't always keep this rule:" % who); [print('  ' + d.rules[i][1]) for i in core]; print('When this happens, %s has no way to keep them all:' % who); [print('  ' + l) for l in solve.tell(d, h) or ['(nothing has to happen)']]; return 1
if __name__ == '__main__':
    if hasattr(signal, 'SIGPIPE'): signal.signal(signal.SIGPIPE, signal.SIG_DFL)        # piped into something that stops reading, such as head: end quietly
    sys.exit(main())
