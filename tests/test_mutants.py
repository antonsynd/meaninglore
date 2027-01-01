"""Do the tests notice mistakes? Plants one small mistake at a time in a copy of the package and runs the other tests on it.

A mistake that no test notices has survived. Some always do: those that only make things slower, change nothing, or touch a case that
is refused elsewhere. So a share of ALLOWED may survive.      python3 tests/test_mutants.py [how many | all] [seed] [file]"""
import sys, os, ast, random, shutil, signal, subprocess, tempfile, time
from concurrent.futures import ThreadPoolExecutor
from words import CPUS
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
ALLOWED = .2
TESTS = [['test_sentences.py'], ['test_files.py'], ['test_docs.py'], ['test_states.py', '300'], ['test_keys.py', '40', '40'], ['test_paths.py', '8'], ['test_properties.py', '4'], ['test_fuzz.py', '4', '3'], ['test_solver.py'], ['test_clash.py', '8', '3']]        # the quickest first
SWAP = {ast.Lt: ast.LtE, ast.LtE: ast.Lt, ast.Gt: ast.GtE, ast.GtE: ast.Gt, ast.Eq: ast.NotEq, ast.NotEq: ast.Eq, ast.In: ast.NotIn, ast.NotIn: ast.In, ast.Is: ast.IsNot, ast.IsNot: ast.Is, ast.Add: ast.Sub, ast.Sub: ast.Add, ast.And: ast.Or, ast.Or: ast.And}
def mutants(tree):
    """(line, what changes, change, undo, and what to call it if the text doesn't show it)"""
    def put(o, name, new):
        old = getattr(o, name); return lambda: setattr(o, name, new), lambda: setattr(o, name, old)
    for n in ast.walk(tree):
        at = getattr(n, 'lineno', 0)
        if isinstance(n, ast.Compare):
            for i, op in enumerate(n.ops): yield at, n, *put(n, 'ops', [*n.ops[:i], SWAP[type(op)](), *n.ops[i + 1:]])
        if isinstance(n, ast.BoolOp):
            yield at, n, *put(n, 'op', SWAP[type(n.op)]())
            for i in range(len(n.values)): yield at, n, *put(n, 'values', n.values[:i] + n.values[i + 1:])
        if isinstance(n, ast.BinOp) and type(n.op) in SWAP and not any(isinstance(x, (ast.Constant, ast.JoinedStr)) and isinstance(getattr(x, 'value', ''), str) for x in (n.left, n.right)): yield at, n, *put(n, 'op', SWAP[type(n.op)]())
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.Not): yield at, n, *put(n, 'operand', ast.UnaryOp(ast.Not(), n.operand))
        if isinstance(n, ast.IfExp): yield at, n, *put(n, 'test', ast.UnaryOp(ast.Not(), n.test))
        if isinstance(n, ast.If): yield at, n.test, *put(n, 'test', ast.Constant(False)), 'never'; yield at, n.test, *put(n, 'test', ast.Constant(True)), 'always'
        if isinstance(n, ast.comprehension):
            for i in range(len(n.ifs)): yield at or n.iter.lineno, n.ifs[i], *put(n, 'ifs', n.ifs[:i] + n.ifs[i + 1:]), 'left out'
        if isinstance(n, ast.Constant) and type(n.value) in (int, bool): yield at, n, *put(n, 'value', not n.value if type(n.value) is bool else n.value + 1)
        for name in ('body', 'orelse'):     # leave a statement out
            b = getattr(n, name, None)
            if isinstance(b, list):
                for i, s in enumerate(b):
                    if isinstance(s, (ast.Assign, ast.AugAssign, ast.Raise, ast.Return)) or isinstance(s, ast.Expr) and not isinstance(s.value, ast.Constant): yield s.lineno, s, *put(n, name, [*b[:i], ast.Pass(), *b[i + 1:]]), 'left out'
SOURCE = {f: open('%s/meaninglore/%s' % (ROOT, f), encoding='utf-8').read() for f in sorted(os.listdir(ROOT + '/meaninglore')) if f.endswith('.py') and f != '__init__.py'}       # read once, so the package can be worked on meanwhile
def plan(): return [(f, m[0], i) for f, s in SOURCE.items() for i, m in enumerate(mutants(ast.parse(s)))]        # (file, line, number)
def text_of(f, i):              # -> (the file with that mistake, before, after)
    tree = ast.parse(SOURCE[f])
    for j, (_, n, do, undo, *what) in enumerate(mutants(tree)):
        if j == i: was = ast.unparse(n); do(); return ast.unparse(tree), was, what[0] if what else ast.unparse(n)
def copy_to(d):
    for x in ('meaninglore', 'tests', 'docs', 'examples', 'README.md'): (shutil.copytree if os.path.isdir('%s/%s' % (ROOT, x)) else shutil.copy)('%s/%s' % (ROOT, x), '%s/%s' % (d, x))
def judge(d, f, new):           # the test that notices, or None
    path = '%s/meaninglore/%s' % (d, f)
    try:
        open(path, 'w', encoding='utf-8').write(new)
        for t in TESTS:
            for again in (False, True):         # one that hangs or is killed gets a second chance: it may not be the mistake's fault
                p = subprocess.Popen([sys.executable, 'tests/' + t[0], *t[1:]], cwd=d, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, env={**os.environ, 'PROCS': '1', 'PYTHONDONTWRITEBYTECODE': '1'})
                try: code = p.wait(120)
                except subprocess.TimeoutExpired: code = -1
                if code < 0:            # with the processes it started, or they go on forever
                    try: os.killpg(p.pid, signal.SIGKILL)
                    except ProcessLookupError: pass
                    p.wait()
                if code >= 0: break
            if code: return t[0]
    finally: open(path, 'w', encoding='utf-8').write(SOURCE[f])
if __name__ == '__main__':
    a = sys.argv[1:]; ms = [m for m in plan() if len(a) < 3 or m[0] == a[2]]; rng = random.Random(int(a[1]) if len(a) > 1 else 0); cpus = CPUS; start = time.time()
    if not a or a[0] != 'all': ms = rng.sample(ms, min(len(ms), int(a[0]) if a else 100))
    with tempfile.TemporaryDirectory() as tmp:
        dirs = ['%s/%d' % (tmp, i) for i in range(cpus)]
        for d in dirs: os.mkdir(d); copy_to(d)
        by = judge(dirs[0], 'model.py', SOURCE['model.py'])
        if by: print('%s fails before anything is changed' % by); sys.exit(1)
        free = list(dirs); caught = {}; alive = []
        def one(m):
            f, line, i = m; new, was, now = text_of(f, i); d = free.pop()
            try: by = judge(d, f, new)
            finally: free.append(d)
            return m, was, now, by
        with ThreadPoolExecutor(cpus) as pool:
            for (f, line, _), was, now, by in pool.map(one, ms):
                if by: caught[by] = caught.get(by, 0) + 1
                else: alive.append((f, line, was, now))
    for f, line, was, now in sorted(alive): print('%s:%d  %s\n    -> %s' % (f, line, was[:150], now[:150]))
    share = len(alive) / len(ms); print('%d mistakes, %d noticed (%s), %d not: %.0f%%, and %.0f%% is allowed. %.0f s' % (len(ms), len(ms) - len(alive), ', '.join('%s %d' % (k[5:-3], v) for k, v in sorted(caught.items(), key=lambda x: -x[1])), len(alive), 100 * share, 100 * ALLOWED, time.time() - start))
    sys.exit(share > ALLOWED)
