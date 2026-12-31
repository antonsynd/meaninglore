"""The examples in docs/language.md and README.md work, and the files in examples/ give the output recorded in examples.txt.
  python3 tests/test_docs.py [--update]"""
import sys, os, re, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path[:0] = [ROOT]
from meaninglore import Document, Words, Refused, read
from meaninglore.__main__ import main
from words import LOGS, HOUSE
bad = 0
def wrong(*x):
    global bad; bad += 1; print('WRONG', *x, sep='\n   ')
page = open(ROOT + '/docs/language.md', encoding='utf-8').read(); d = Document(re.search(r'## A document.*?```\n(.*?)```', page, re.S)[1])
if d.problems or [r[0] for r in d.reports()] != ['gap'] or d.answer_text(d.questions[0][2]) != 'the baker, the apprentice': wrong('the document in language.md', d.problems, d.reports())
part = page[page.index('## Sentences'):page.index('## Reports')]; ss = set(re.findall(r'\| ([A-Z][^|]*\.) \|', part) + re.findall(r'"([A-Z][^"]*\w\.?)"', part)); n = 0
for s in ss:
    if '...' in s or ' ' not in s or s == 'A guard opened every door': continue
    n += 1; why = []
    for w in (LOGS, HOUSE):
        try: read(Words(w), s, None, 'CLAIM'); break
        except Refused as e: why.append(str(e))
    else: wrong(s, *why)
os.chdir(ROOT); out = ''
# the example of a clash itself can differ from run to run, so test_solver.py looks at those
RUNS = [['clash', 'examples/account.txt', '--for', 'the wallet'], ['clash', 'examples/service.txt'], ['clash', 'examples/service.txt', '--for', 'the client'], ['check', 'examples/riddle.txt'], ['check', 'examples/vault.txt'], ['check', 'examples/roof.txt'], ['check', 'examples/market.txt'], ['ask', 'examples/roof.txt', 'Who knows who opened the vault now?'], ['check', 'examples/account.txt'], ['check', 'examples/service.txt', '--log', 'examples/service.jsonl'], ['check', 'examples/bridge.txt'], ['check', 'examples/map.txt'], ['words', 'examples/map.txt'], ['check', 'examples/map-chapters.txt'], ['check', 'examples/parcels.txt', '--log', 'examples/parcels.jsonl'], ['read', 'examples/parcels.txt'], ['words', 'examples/parcels.txt'], ['read', 'examples/service.txt'], ['ask', 'examples/service.txt', 'Which requests were answered during a maintenance?', '--log', 'examples/service.jsonl'], ['read', 'examples/service.txt', 'The server must log requests.']]
for r in RUNS:
    f = io.StringIO()
    with contextlib.redirect_stdout(f): code = main(r)
    out += '$ python3 -m meaninglore %s\n%s(exit %d)\n\n' % (' '.join(repr(x) if ' ' in x else x for x in r), f.getvalue(), code)
path = HERE + '/examples.txt'
if '--update' in sys.argv: open(path, 'w', encoding='utf-8').write(out)
elif open(path, encoding='utf-8').read() != out: wrong('examples.txt has changed. Look at the difference with: python3 tests/test_docs.py --update; git diff tests/examples.txt')
print('%d sentences from the page, %d runs, %d wrong' % (n, len(RUNS), bad)); sys.exit(bool(bad))
