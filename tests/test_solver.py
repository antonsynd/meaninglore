"""Clashes and consequences whose answers were worked out by hand.      python3 tests/test_solver.py"""
import sys, os, multiprocessing
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE)]
try: import z3
except ImportError: print('z3-solver is not installed, so this test is skipped'); sys.exit(0)
from meaninglore import Document, read, solve
from words import LOGS, HOUSE, DOORS, GATES, CPUS
A = "The server must answer every request within 200 ms after the request."
B = "During every maintenance, the server must not answer any request."
A2 = "The server must answer every request that arrives outside every maintenance within 200 ms after the request."
L = "Every answer must be at least 20 ms after the request of the answer."
C = "When a request fails, its sender must retry the request within 10 s after the failure, exactly 3 times in that period."
D = "Every 2 retries of the same request must be at least %d s apart."
LOCK = "When Ana enters the vault, every door must already be locked."
ENTER = "Ana must enter the vault."
CLASHES = [     # word list, rules, who, clash? (the numbers of the rules that clash), size of the world if not 1
    (LOGS, [A], 'the server', None), (LOGS, [A, B], 'the server', [0, 1]), (LOGS, [A2, B], 'the server', None), (LOGS, [A2, B, L], 'the server', [0, 1, 2]), (LOGS, [A, L], 'the server', None),
    (LOGS, [C, D % 6], 'client', [0, 1]), (LOGS, [C, D % 5], 'client', None),        # retries at 0, 5 and 10 s just fit
    (LOGS, [C, D % 5], 'client', [0, 1], 2),        # ... but not when the same request fails again right after them. The solver found this one
    (LOGS, [B, A.replace('.', ', each answer outside every maintenance.')], 'the server', [1]),
    (HOUSE, [ENTER, LOCK, "Ana must not lock any door."], 'Ana', [0, 1, 2]), (HOUSE, [ENTER, LOCK], 'Ana', None),
    (HOUSE, ["When the thief enters the vault, Ana must enter the vault within 1 h after the entry.", "Ana must not enter the vault."], 'Ana', [0, 1]),
    (HOUSE, ["Ana must know the letter at the end of every story night.", "No one may tell the letter to Ana."], 'the baker', [1]),         # the baker can't stop the others
    (DOORS, ["The thief must open the oak door."], 'Ana', None),         # that is up to the thief
    (DOORS, ["When the oak door is opened, the kettle must poop within 10 s after the opening.", "The kettle must not poop."], 'the kettle', [0, 1]),     # poops: the doer is the only one in the event
    (DOORS + 'START\nAna is awake\n', ["Ana must be awake now.", "Ana must not wake Ana."], 'Ana', None), (DOORS + 'START\nthe thief is awake\n', ["Ana must be awake now.", "Ana must not wake Ana."], 'Ana', [0, 1]),
    (DOORS, ["Ana must open every door.", "Every door must be opened exactly once."], 'Ana', [1]),        # others can open it twice
    (GATES, ["When a lamp fails, Ana must unlock the side gate exactly 1 s after the failure."], 'Ana', None),         # the lamp may be locked at that very moment: that is another thing
    (HOUSE, ["Every character must enter every room."], 'character', None),        # six entries: more than the solver starts with
    (LOGS.replace('sender (client)', 'sender (client)\nurgent request: request'), ["There must be no urgent request.", "The server must answer every request.", "The server must not answer any request."], 'the server', [1, 2]),
    (LOGS.replace('request or deploy fails', 'request or client fails'), ["When a request fails, the server must answer the request within 10 s after the failure.", "The server must not answer any request."], 'the server', [0, 1]),
    (HOUSE.replace('noun opening', 'noun opening\n  needs the character is awake', 1).replace('NAMES', 'NAMES\nthe oak door: door') + 'START\nAna is awake.\n', ["Every character must open every door."], 'character', None),        # Ana can wake the others
    (LOGS.replace('noun retry', 'noun retry\n  needs every request is marked') + 'STATES\nrequest is marked\nserver is ready\nSTART\nThe server is ready.\n', ["Every request must be retried."], 'client', [0])]
FOLLOWS = [     # word list, rules, claim, does it follow?
    (LOGS, [A], A.replace('200', '300'), 'yes'), (LOGS, [A], A.replace('200', '100'), 'no'), (LOGS, [A], "Every request must be answered.", 'yes'),
    (LOGS, ["There must be an admin that approves every deploy."], "Every deploy must be approved by an admin.", 'yes'), (LOGS, ["Every deploy must be approved by an admin."], "There must be an admin that approves every deploy.", 'no'),
    (LOGS, [B], "No answer by the server may happen during any maintenance.", 'yes'), (LOGS, ["The server must log every request exactly once."], "The server must log every request at most twice.", 'yes'),
    (HOUSE, ["Every door must always be locked."], "Every door must be locked throughout every story night.", 'yes'), (HOUSE, ["Every door must be locked throughout every story night."], "Every door must be locked at the end of every story night.", 'yes'),
    (HOUSE, ["Every door must be locked at the end of every story night."], "Every door must be locked throughout every story night.", 'no'), (HOUSE, ["No character may unlock any door."], "While a door is locked, no character may unlock it.", 'yes'),
    (HOUSE, ['When Ana locks a door, the door must be locked throughout the 10 s after the locking.'], 'When Ana locks a door, the door must be locked throughout the 5 s after the locking.', 'yes'), (HOUSE, ['When Ana locks a door, the door must be locked throughout the 5 s after the locking.'], 'When Ana locks a door, the door must be locked throughout the 10 s after the locking.', 'no'),
    (LOGS, [], "No request may fail.", 'no'), (LOGS + 'STATES\nrequest is open\nEVENTS\nclient greets server | noun greeting\n  starts every request is open\n', [], "When a client greets a server, every request must then be open.", 'yes'),
    (HOUSE, ["No character may open any door."], "Only a guard may open a door.", 'yes'), (HOUSE, ["Only a guard may open a door."], "The thief must not open any door.", 'yes')]     # the word list says the thief is a character, not a guard
def one(job):
    kind, words, rules, x, want, *size = job; d = Document(words + 'RULES\n' + '\n'.join(rules)); assert not d.problems, d.problems; fs = [f for _, _, f in d.rules]
    if kind == 'clash':
        r, h, core = solve.trap(d, fs, [x], *size); ok = (r, core) == (('none', None) if want is None else ('clash', want)); got = r, core
    else:
        claim = read(d.words, x).formula; r, h = solve.follows(d, fs, claim, 2); ok = r == want; got = r,
        if h: ok = ok and all(h.true(f) for f in fs) and not h.true(claim)       # the example holds up without the solver
    return ok, kind, rules, x, got, want, solve.tell(d, h) if h and not ok else ''
if __name__ == '__main__':
    jobs = [('clash', *j) for j in CLASHES] + [('follows', *j) for j in FOLLOWS]
    with multiprocessing.get_context('fork').Pool(CPUS) as pool: out = pool.map(one, jobs, 1)
    for ok, *x in out: ok or print('WRONG', *x, sep='\n   ')
    print('%d of %d as worked out by hand' % (sum(o[0] for o in out), len(out))); sys.exit(not all(o[0] for o in out))
