"""What each sentence in sentences.txt means, or why it is refused. The expected answers were read through by hand once; this
test shows when one changes.      python3 tests/test_sentences.py [--update]"""
import sys, os, difflib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE)]
from meaninglore import Words, Refused, read
from meaninglore.say import Say
import words
def answer(w, s):
    try: r = read(w, s, None, 'QUESTION' if s.endswith('?') else 'CLAIM'); return '    = ' + ((r.ask[0] + ': ') if r.ask else '') + Say(w).of(r.formula)
    except Refused as e: return '    REFUSED ' + str(e).replace('\n', '\n    ')
def main():
    path = os.path.join(HERE, 'sentences.txt'); text = open(path, encoding='utf-8').read(); out = []; w = None; bad = n = 0; blocks = []
    for line in text.split('\n'):
        if line.startswith('## '): w = Words(getattr(words, line[3:])); out.append(line)
        elif line and not line.startswith((' ', '#')): out += [line, answer(w, line)]; n += 1
        elif not line.startswith(' '): out.append(line)
    new = '\n'.join(out)
    if '--update' in sys.argv: open(path, 'w', encoding='utf-8').write(new); print('%d sentences written' % n); return 0
    for l in difflib.unified_diff(text.split('\n'), new.split('\n'), 'expected', 'now', lineterm='', n=1): bad += 1; print(l)
    bad = bad or text != new; print('%d sentences, %s' % (n, 'something changed' if bad else 'all as expected')); return int(bool(bad))
sys.exit(main())
