"""Clashes and consequences whose answers were worked out by hand.      python3 tests/test_solver.py"""
import sys, os, multiprocessing
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE)]
try: import z3
except ImportError: print('z3-solver is not installed, so this test is skipped'); sys.exit(0)
from meaninglore import Document, read, solve
from words import LOGS, HOUSE, DOORS, GATES, BANK, CPUS
A = "The server must answer every request within 200 ms after the request."
B = "During every maintenance, the server must not answer any request."
A2 = "The server must answer every request that arrives outside every maintenance within 200 ms after the request."
A3 = "The server must answer every request."
L = "Every answer must be at least 20 ms after the request of the answer."
C = "When a request fails, its sender must retry the request within 10 s after the failure, exactly 3 times in that period."
D = "Every 2 retries of the same request must be at least %d s apart."
LOCK = "When Ana enters the vault, every door must already be locked."
ENTER = "Ana must enter the vault."
PAY = "When the bank asks a client, the client must pay the bank with a size of at least 3 euros within 10 s after the request."; EARN = BANK.replace('AMOUNTS\n', 'client earns bank | noun income\n  raises the balance of the client by 1 euro\nAMOUNTS\n')
def rich(n, words=BANK): return words + 'START\nThe balance of Ana is %s euros.\n' % n
PAIR = "KINDS\ncharacter\ndoor\nNAMES\nAna, the thief: character\nthe oak door: door\nEVENTS\ncharacter opens door | noun opening\n%scharacter sings to character | noun song\n"
SHUT = PAIR % "  needs the door is not locked\ncharacter unlocks door | noun unlocking\n  ends the door is locked\n" + "STATES\ndoor is locked\nSTART\nThe oak door is locked.\n"
EARNS = SHUT.replace('ends the door is locked\n', 'ends the door is locked\n  raises the purse of the guard by 1 euro\n').replace('START\n', 'AMOUNTS\ncharacter has purse in euros\nSTART\nThe purse of Ana is 0 euros.\nThe purse of the thief is 0 euros.\n').replace('character unlocks', 'guard unlocks').replace('character\ndoor\n', 'character\nguard: character\ndoor\n', 1).replace('Ana, the thief: character', 'Ana: guard\nthe thief: character')
HEARD = PAIR % "character judges opening | noun judgement\n" + "STATES\ncharacter knows opening\n"
SHOP = "KINDS\nclient\nshop\nNAMES\nAna: client\nBo: shop\nEVENTS\nclient pays shop | noun payment\n  lowers the balance of the client by the size of the payment\n  raises the balance of the shop by the size of the payment\nshop refunds client | noun refund\n  lowers the balance of the shop by the size of the refund\n  raises the balance of the client by the size of the refund\nclient asks shop | noun request\nAMOUNTS\nclient or shop has balance in euros\npayment or refund has size in euros\nSTART\nThe balance of Ana is 5 euros.\nThe balance of Bo is 5 euros.\n"
HUM = "KINDS\ncharacter\nsong\nNAMES\nAna: character\nthe ballad: song\nSTATES\ncharacter hears song\ncharacter hears of song\n"
SING = ["The thief must not unlock any door.", "When the thief opens the oak door, Ana must sing to the thief within 5 s after the opening.", "Ana must not sing to the thief."]
SLOW = "KINDS\ncharacter\ndoor\nNAMES\nAna, the thief: character\nthe oak door: door\nEVENTS\ncharacter guards door | noun watch | lasting\n  starts the door is locked\ncharacter opens door | noun opening\nSTATES\ndoor is locked\n"
WAIT = PAIR % "  needs the door is locked\n  ends the door is locked\ncharacter locks door | noun locking\n  starts the door is locked\n" + "STATES\ndoor is locked\nSTART\nThe purse of Ana is 0 euros.\nAMOUNTS\ncharacter has purse in euros\n"
WATCH = "When the thief opens the oak door, Ana must guard the oak door within 10 s after the opening."
KEYS = HOUSE.replace("NAMES\n", "NAMES\nthe old key: key\n") + "START\nThe baker has the old key.\n"
THIEF = "KINDS\nguard\nrobber\ndoor\nNAMES\nAna: guard\nthe thief: robber\nthe oak door: door\nEVENTS\n"
LU = THIEF + "guard locks door | noun locking\n  starts the door is locked\nrobber unlocks door | noun unlocking\n  ends the door is locked\nSTATES\ndoor is locked\nSTART\nThe oak door is locked.\n"
WAKE = "KINDS\ncharacter\nNAMES\nAna, the thief: character\nEVENTS\ncharacter sings | noun song\ncharacter or song wakes character | noun waking\n"
SIX = (PAIR % "").replace("the oak door", "the oak door, the red door, the blue door, the old door, the new door, the low door")
WINS = "KINDS\ncharacter\nNAMES\nAna, the thief: character\nEVENTS\ncharacter earns | noun income\n  raises the purse of the character by 1 euro\ncharacter loses | noun loss\n  sets the purse of the character to 0 euros\ncharacter wins | noun win\n  sets the purse of the character to 5 euros\nAMOUNTS\ncharacter has purse in euros\n"
HARD = ['When the thief wakes Ana, Ana must wake the thief within 2 ms after the waking.', 'Ana must not wake any character.']
REGRET = PAIR % "" + "STATES\ncharacter regrets opening\n"; CODE = WAKE.replace("KINDS\n", "KINDS\ncode\n").replace("NAMES\n", "NAMES\nthe code: code\n") + "STATES\ncharacter knows code\n"
STUDY = "KINDS\ncharacter\ndoor\nNAMES\nAna, the thief: character\nEVENTS\ncharacter opens door | noun opening\ncharacter studies | noun study\n  starts the character knows every opening\ncharacter sings | noun song\n  needs the character knows every opening\nSTATES\ncharacter knows opening\n"
DEED = "KINDS\ncharacter\ndeed: event\nopening: deed\nlocking: deed\nNAMES\nAna: character\nEVENTS\ncharacter studies | noun study\n  starts the character knows every deed\nSTATES\ncharacter knows deed\ncharacter knows of opening\n"
TRICK = "KINDS\ncharacter\nplace\nNAMES\nAna, the thief: character\nthe vault, the attic: place\nEVENTS\ncharacter tricks character | noun trick\n  starts every character believes that the thief is in the vault\nSTATES\ncharacter is in place\ncharacter believes that\n"
MOPE = [REGRET.replace("STATES\n", "character mopes | noun mope\n  %s\nSTATES\ncharacter is awake\n" % x) + "START\nAna is awake.\n" for x in ("starts the character regrets every opening", "needs the character regrets every opening")]
JUDGE = THIEF + "guard prepares door | noun preparation\nrobber judges preparation | noun judgement | lasting\nguard sings | noun song\n"
LOCKED = PAIR % "" + "STATES\ndoor is locked\n"; TALL = "KINDS\ncharacter\nNAMES\nAna, the thief: character\nAMOUNTS\ncharacter has height in cm\nSTART\nThe height of Ana is 3 cm.\n"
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
    # amounts: what comes in is chosen by the others, what we send by us
    (LOGS, [A3, "Every answer must be smaller than its request."], 'the server', [0, 1]), (LOGS, [A3, "The size of every answer must be at most the size of the request of the answer."], 'the server', None),
    (LOGS, [A3, "Every answer must be larger than its request.", "No answer may be larger than 5 MB."], 'the server', [0, 1, 2]), (LOGS, [A3, "Every answer must be larger than its request.", "No answer may be larger than 5 MB.", "No request may be larger than 4 MB."], 'the server', None),
    (DOORS + 'START\nAna has a height of 170 cm.\nThe oak door has a height of 200 cm.\n', ["Ana must open every door that is taller than Ana.", "Ana must not open the oak door."], 'Ana', [0, 1]), (DOORS + 'START\nAna has a height of 170 cm.\nThe oak door has a height of 100 cm.\n', ["Ana must open every door that is taller than Ana.", "Ana must not open the oak door."], 'Ana', None),
    (LOGS, ["During every maintenance that lasts more than 1 s, the server must not answer any request.", A], 'the server', [0, 1]), (LOGS, ["During every maintenance that lasts more than 1 s, the server must not answer any request.", A, "Every maintenance must last at most 1 s."], 'the server', None),
    # shares and averages, "unless", the first one, clauses in a time phrase, "must not", leaving one out
    (LOGS, ["At least 90% of requests must be answered.", "The server must not answer any request."], 'the server', [0, 1]), (LOGS, ["The server must answer at least 50% of requests.", "No request that is larger than 5 MB may be answered."], 'the server', [0, 1]),
    (LOGS, [A3, "The average size of all answers must be at most 5 MB.", "Every answer must be larger than 6 MB."], 'the server', 'unknown'),
    (LOGS, [A3, "The server must not answer any request unless the request is larger than 5 MB."], 'the server', [0, 1]), (LOGS, ["The server must answer every request unless the request is smaller than 5 MB.", "No request that is smaller than 5 MB may be answered."], 'the server', None),
    (LOGS, ["The server must answer every request and must not answer any request that is larger than 5 MB."], 'the server', [0]), (LOGS, ["The server must log the first request.", "The server must not log any request."], 'the server', [0, 1]),
    (LOGS, ["When a request fails for the second time, the server must log the request within 1 s after the failure.", "The server must not log any request."], 'the server', [0, 1]),
    (LOGS, [A3, "When the server answers a request, the server must not answer it within 5 s after the answer."], 'the server', None), (LOGS, [A3, "When the server answers a request, the server must answer the request within 5 s after the answer.", "The server must not answer any request more than twice."], 'the server', None),       # an answer isn't after itself. Two at the same moment are each within 5 s after the other
    (HOUSE + 'START\nThe vault has a temperature of 3 °C.\n', ["The temperature of the vault must be at least 5 °C.", "Ana must enter the vault.", "Ana must not enter the vault."], 'Ana', 'stuck'),          # no one can keep the first
    (DOORS, ["Ana must open the oak door.", "While a door is locked, Ana must not open it.", "Ana must not unlock any door."], 'Ana', [0, 1, 2]), (DOORS + 'START\nThe oak door has a height of 200 cm.\n', ["Ana must open the oak door.", "While a door is locked, Ana must not open it.", "Ana must not unlock any door."], 'Ana', [0, 1, 2]),         # an amount says nothing about how states begin
    (HOUSE, ["Before the thief enters the vault, Ana must enter the kitchen."], 'Ana', [0]), (HOUSE, ["Ana must enter the kitchen within 2 min after the thief enters the vault."], 'Ana', None),
    (HOUSE, ["Every guard that is not Ana must open every door.", "No guard may open any door."], 'guard', [0, 1]), (HOUSE, ["Every guard that is not Ana must open every door.", "No guard that is not Ana may open any door."], 'guard', [0, 1]), (HOUSE, ["Every guard that is not Ana must open every door.", "No character may open any door unless the character is a guard."], 'guard', None),
    (LOGS.replace('noun retry', 'noun retry\n  needs every request is marked') + 'STATES\nrequest is marked\nserver is ready\nSTART\nThe server is ready.\n', ["Every request must be retried."], 'client', [0]),
    (BANK, [PAY], 'Ana', [0]), (rich(20), [PAY], 'Ana', None), (rich(4), [PAY], 'Ana', None), (rich(7), [PAY], 'Ana', [0]),       # a charge can leave 2 euros of 7, but there is none of 4
    (rich(2, EARN), [PAY], 'Ana', None), (rich(2, EARN), [PAY, "Ana must not earn the bank."], 'Ana', 'unknown'), (rich(3), [PAY, "Ana must always have a balance of at least 1 euro."], 'Ana', [0, 1]), (rich(4), [PAY, "Ana must always have a balance of at least 1 euro."], 'Ana', None),
    (rich(0, BANK.replace('size in euros', 'size in euros | can be negative')), [PAY.replace('3', '60'), "Ana must not pay the bank with a size of less than -1 euro."], 'Ana', 'unknown'),         # paying less than nothing makes Ana richer
    (rich(9), ["Ana must have a balance of less than 5 euros now."], 'Ana', None), (rich(9), ["Ana must have a balance of less than 4 euros now.", "Ana must not pay the bank."], 'Ana', 'unknown'),         # how many of our own events a balance takes isn't worked out
    (SHUT, SING, 'Ana', None), (SHUT, SING + ["Ana must not unlock any door."], 'Ana', None), (SHUT, SING[1:], 'Ana', [0, 1]), (SHUT, SING + ["Ana must unlock the oak door."], 'Ana', 'unknown'),        # only we could unlock it, so the thief can't open it unless we help. If we have to, the program can't tell
    (HEARD, ["When the thief judges an opening, Ana must sing to the thief within 5 s after the judgement.", "Ana must not sing to the thief."], 'Ana', [0, 1]),         # what they do can still be about something of ours
    (EARNS, ["The purse of Ana must be at least 1 euro now.", *SING[1:]], 'Ana', 'unknown'),        # nor if we have to unlock it to earn something
    (SHOP, ["When a client asks a shop, the shop must refund the client with a size of at least 3 euros within 5 s after the request."], 'Bo', 'unknown', 2),         # both sides change the same balance
    (LOCKED, ["The oak door must never be locked.", "Ana must sing to the thief."], 'Ana', None), (LOCKED, ["The oak door must never be locked.", *SING[1:]], 'Ana', [1, 2]),        # no one can lock it, so it isn't up to Ana
    (WAIT,
        ["When the thief opens the oak door, Ana must lock the oak door within 1 s after the opening.", "Ana must lock the oak door exactly once."], 'Ana', 'unknown'),         # the thief can wait for the one time
    # whichever one Ana makes, the thief can spoil it. Without one there is nothing to judge. She has to earn before she can pay. The third rule only matters once she sings twice
    (THIEF + "guard prepares door | noun preparation | lasting\n  starts the preparation is ready\nrobber spoils preparation | noun spoilage\n  needs the preparation is ready\nguard sings | noun song\nSTATES\npreparation is ready\nguard is awake\nSTART\nAna is awake.\n",
        ["Ana must prepare the oak door.", "When the thief spoils a preparation, Ana must sing within 1 ms after the spoilage.", "Ana must not sing."], 'Ana', 'unknown'),
    (JUDGE,
        ["When a judgement starts, Ana must sing within 1 ms after the start of the judgement.", "Ana must not sing."], 'Ana', None),
    (THIEF + "guard earns | noun income\n  raises the purse of the guard by 1 euro\n  starts every door is open\nguard pays | noun payment\n  lowers the purse of the guard by 1 euro\nrobber enters door | noun entry\n  needs the door is open\nguard sings | noun song\nSTATES\ndoor is open\nguard is awake\nAMOUNTS\nguard has purse in euros\nSTART\nAna is awake.\nThe purse of Ana is 0 euros.\n",
        ["Ana must pay.", "When the thief enters the oak door, Ana must sing within 1 s after the entry.", "Ana must not sing."], 'Ana', 'unknown'),
    ("KINDS\nguard\nrobber\nNAMES\nAna: guard\nthe thief: robber\nEVENTS\nguard sings | noun song\nrobber whistles | noun whistle\n",
        ["When the thief whistles, Ana must sing exactly 1 ms after the whistle.", "When the thief whistles, Ana must sing exactly 2 ms after the whistle.", "Every 2 songs of the same guard must be at least 2 ms apart."], 'Ana', [0, 1, 2]),
    (WAIT, ["The oak door must be locked now."], 'Ana', None), (WAIT, ["When the thief opens the oak door, Ana must lock the oak door within 5 s after the opening.", "Ana must lock the oak door."], 'Ana', None),         # but not when Ana may lock it again: that takes room for a second locking
    (SLOW, [WATCH, "No watch by Ana may last less than 20 s."], 'Ana', [0, 1]),         # all of it has to be within the 10 s
    (LOGS, ["At least 50% of answers must be smaller than 1 MB."], 'the server', None), (HOUSE, ["Ana must always believe that the thief is awake.", "Ana must never believe that the baker is awake."], 'Ana', None),
    (HEARD, ["The thief must open the oak door.", "The thief must never know any opening."], 'the thief', None),         # nobody knows at the start what is still to come
    (LU, ["When the thief unlocks the oak door, the oak door must then be locked."], 'Ana', [0]),         # Ana can't lock it at that very moment
    (LU, ["When the thief unlocks the oak door, Ana must lock the oak door within 2 ms after the unlocking.", "When the thief unlocks the oak door, Ana must not lock the oak door after the unlocking.", "The oak door must be locked now."], 'Ana', [1, 2]),
    (EARNS, [*SING[1:], "Ana must open the oak door exactly once."], 'Ana', 'unknown'),         # to open it once she has to unlock it
    (SIX, ["Ana must open every door.", "Every 2 openings by the same character must be at least 2 ms apart.", "The thief must not open any door.", "When a character opens a door, the character must sing to the thief exactly 1 ms after the opening."], 'Ana', None),         # 6 songs, more than it starts with
    (WAKE, ["Ana must sing.", "Every 2 songs of the same character must be at least 2 ms apart."], 'Ana', [1]), (WAKE, ["When a character sings, the character must not sing after the song."], 'Ana', [0]),         # the thief can sing twice
    (WINS, ["When the thief loses, Ana must lose within 2 ms after the loss.", "Ana must not lose.", "The purse of Ana must be at least 30 euros now."], 'Ana', [0, 1]),         # it can't tell for all three, but it can for the first two, wherever the hard one stands
    *[(WAKE, rs, 'Ana', c) for rs, c in ((['Ana must sing at least 30 times.', *HARD], [1, 2]), ([*HARD, 'Ana must sing at least 30 times.'], [0, 1]))],
    (WAKE.replace('character\nNAMES\nAna, the thief: character', 'character\nguard: character\nNAMES\nAna: guard\nthe thief: character'), ['Every 2 songs of the same guard must be at least 2 ms apart.'], 'Ana', None),         # two songs of the thief don't break it
    ('KINDS\ncharacter\nrobber: character\ndoor\nNAMES\nAna: character\nthe thief: robber\nthe oak door: door\nEVENTS\ncharacter prepares door | noun preparation\nrobber judges preparation | noun judgement\n', ['There must be no judgement of any preparation.', 'The thief must judge a preparation by the thief.'], 'Ana', 'stuck'),         # the thief's preparations are not up to Ana
    ('KINDS\nguard\nrobber\nred song: event; by (robber)\nblue song: event; by (robber)\nduet: red song, blue song\nNAMES\nAna: guard\nthe thief: robber\nEVENTS\nguard sings | noun song\n', ['Every red song must be a duet.', 'Every blue song must be a duet.', 'For every red song, for every blue song after the red song, Ana must sing.', 'Ana must not sing.'], 'Ana', [2, 3]),         # a duet is a red song and a blue one, so there have to be two
    ('KINDS\nguard\nNAMES\nAna: guard\nEVENTS\nguard sings | noun song\n', ['For every guard G that is not Ana, for every guard H that is not Ana that is not G, Ana must sing.', 'Ana must not sing.'], 'Ana', [0, 1]),         # two guards besides Ana
    ('KINDS\nguard\ndoor\nNAMES\nAna: guard\nEVENTS\nguard sings | noun song\n', ['For every door D, for every door that is not D, Ana must sing.', 'Ana must not sing.'], 'Ana', [0, 1]),
    ('KINDS\nguard\ndoor\nNAMES\nAna: guard\nthe oak door: door\nEVENTS\nguard locks door | noun locking\n  starts the door is locked\nguard sings | noun song\nSTATES\ndoor is locked\n', ['Ana must not lock the oak door.', 'The oak door must be locked now.', 'Ana must sing at least 30 times.'], 'Ana', [0, 1]),
    (SIX, ["For every door, there must be a character that opened the door."], 'character', None), (LOGS, [A3, "At least 50% of answers must be smaller than 1 MB.", "Every answer must be larger than 2 MB."], 'the server', 'unknown'),
    (WAKE, ["When the thief sings, the song must wake Ana within 1 s after the song.", "No song by the thief may wake Ana."], 'Ana', None),         # what a song of the thief's does isn't up to Ana
    (JUDGE, ["The thief must not judge any preparation.", "Ana must prepare the oak door."], 'Ana', None)]         # nor is what he does to something of hers
FOLLOWS = [     # word list, rules, claim, does it follow?
    (LOGS, [A], A.replace('200', '300'), 'yes'), (LOGS, [A], A.replace('200', '100'), 'no'), (LOGS, [A], "Every request must be answered.", 'yes'),
    (KEYS, [], "The baker must have a key.", 'yes'), (KEYS, [], "The thief must have a key.", 'no'),
    (HOUSE, ["The average purse of all characters must be at most 4 euros at the end of every story night."], "The average purse of all characters must always be at most 4 euros.", 'no'),
    (SLOW, ["The oak door must never be locked."], "The thief must not guard the oak door.", 'yes'), (SLOW, ["The thief must not guard the oak door."], "The oak door must never be locked.", 'no'),         # locked at the end of the watch
    (LOGS, ["There must be an admin that approves every deploy."], "Every deploy must be approved by an admin.", 'yes'), (LOGS, ["Every deploy must be approved by an admin."], "There must be an admin that approves every deploy.", 'no'),
    (HUM, ["Ana must hear the ballad now."], "Ana must hear of the ballad now.", 'no'),        # only what is known is also known of
    (LOGS, [B], "No answer by the server may happen during any maintenance.", 'yes'), (LOGS, ["The server must log every request exactly once."], "The server must log every request at most twice.", 'yes'),
    (HOUSE, ["Every door must always be locked."], "Every door must be locked throughout every story night.", 'yes'), (HOUSE, ["Every door must be locked throughout every story night."], "Every door must be locked at the end of every story night.", 'yes'),
    (HOUSE, ["Every door must be locked at the end of every story night."], "Every door must be locked throughout every story night.", 'no'), (HOUSE, ["No character may unlock any door."], "While a door is locked, no character may unlock it.", 'yes'),
    (HOUSE, ['When Ana locks a door, the door must be locked throughout the 10 s after the locking.'], 'When Ana locks a door, the door must be locked throughout the 5 s after the locking.', 'yes'), (HOUSE, ['When Ana locks a door, the door must be locked throughout the 5 s after the locking.'], 'When Ana locks a door, the door must be locked throughout the 10 s after the locking.', 'no'),
    (LOGS, [], "No request may fail.", 'no'), (LOGS + 'STATES\nrequest is open\nEVENTS\nclient greets server | noun greeting\n  starts every request is open\n', [], "When a client greets a server, every request must then be open.", 'yes'),
    (LOGS, ["No request may be larger than 2 MB."], "Every request must be smaller than 2.5 MB.", 'yes'), (LOGS, ["No request may be larger than 2.5 MB."], "Every request must be smaller than 2.5 MB.", 'no'),
    (LOGS, ["No request may be larger than 2 MB."], "The average size of all requests must be at most 2 MB.", 'yes'), (LOGS, ["The average size of all requests must be at most 2 MB."], "No request may be larger than 2 MB.", 'no'), (LOGS, ["At least 50% of requests must be answered."], "Every request must be answered.", 'no'),
    (HOUSE, ["No character may open any door."], "Only a guard may open a door.", 'yes'), (HOUSE, ["Only a guard may open a door."], "The thief must not open any door.", 'yes'),         # the word list says the thief is a character, not a guard
    (BANK, [], "When the bank charges Ana, Ana must already have a balance of at least 5 euros.", 'yes'), (BANK, [], "When the bank charges Ana, Ana must already have a balance of at least 6 euros.", 'no'), (EARN, [], "When the bank charges Ana, Ana must already have a balance of at least 5 euros.", 'no'),        # an income can come at the same moment
    (BANK, ["Ana must always have a balance of at least 2 euros."], "When the bank charges Ana, Ana must already have a balance of at least 7 euros.", 'yes'), (rich(9), [], "Ana must always have a balance of at most 9 euros.", 'yes'), (rich(9, EARN), [], "Ana must always have a balance of at most 9 euros.", 'no'),
    (HOUSE, ["Ana must be at least 5 cm taller than the thief."], "Ana must be at least 3 cm taller than the thief.", 'yes'), (HOUSE, ["Ana must be at least 5 cm taller than the thief."], "Ana must be at least 6 cm taller than the thief.", 'no'), (HOUSE, ["Ana must be at least 5 cm taller than the thief."], "The thief must be shorter than Ana.", 'yes'), (HOUSE, ["Ana must not be more than 5 cm taller than the thief."], "Ana must be taller than the thief.", 'no'),
    (HOUSE, ["The thief must be exactly 5 cm shorter than Ana."], "Ana must be exactly 5 cm taller than the thief.", 'yes'),
    (HOUSE, [], "When a character unlocks a door, the door must not then be locked.", 'yes'), (WINS, [], "When a character earns, the purse of the character must then be at least 1 euro.", 'yes'),         # no one locks it, or loses it all, at that very moment
    (HOUSE + "START\nThe vault has a warmth of -5 °C.\n", [], "Ana must air the vault.", 'no'), (KEYS.replace('STATES\n', 'STATES\ncharacter wants key\n'), [], "The baker must want the old key now.", 'no'),         # START says that the baker has it, no more
    (REGRET, [], "The thief must never regret any opening.", 'no'), (REGRET, [], "When the thief opens the oak door, Ana must not already regret the opening.", 'no'), (CODE, [], "The thief must never know the code.", 'no'),         # only what happens can't be known before it does
    (STUDY, [], "When Ana sings, the thief must not open any door after the song.", 'no'), (DEED, ["There must be no opening."], "No character may know of any deed now.", 'yes'), (DEED, ["There must be no opening."], "No character may know any deed now.", 'no'),
    (TRICK, [], "When the thief tricks Ana, Ana must then believe that the thief is in the vault.", 'yes'), (TRICK, [], "When the thief tricks Ana, Ana must then believe that the thief is in the attic.", 'no'),
    (LOGS, ["When a request fails, the server must log the request within 3 s before the failure."], "When a request fails, the server must log the request within 2 s before the failure.", 'no'),
    (LOGS, ["There must be a request that is larger than 1 MB."], "There must be at most 3 requests, and there must be a request that is larger than 1 MB.", 'no'), (LOGS, ["The average size of all requests must be at least 1 MB."], "There must be at most 3 requests, and the average size of all requests must be at least 1 MB.", 'no'),
    (LOGS, [], "The average size of all requests must be at most 5 MB.", 'no'), (WINS, [], "The purse of the thief must be at least 1 euro now.", 'no'), (TALL.replace("height in cm\n", "height in cm\ncharacter has width in cm\n"), [], "The width of Ana must be 3 cm.", 'no'),
    (WINS, ["Ana must win.", "The purse of Ana must be exactly 0 euros now."], "Ana must lose.", 'yes'), (TRICK, [], "Ana must never believe that the thief is in the attic.", 'no'), (LOGS.replace('sender (client)', 'sender (client)\nurgent request: request'), [], "Every request must be an urgent request.", 'no'),
    (MOPE[0], [], "When the thief opens the oak door, Ana must not already regret the opening.", 'no'), (MOPE[1], [], "When Ana mopes, the thief must not open any door after the mope.", 'yes'),         # "every opening" is all of them, also those to come: only what is known is about the past
    (LOGS, ["When a request fails, the server must log the request within 2 s before the failure."], "When a request fails, the server must log the request before the failure.", 'no'),         # at the same moment is within the 2 s, but not before
    (SLOW, ["When the thief guards the oak door, Ana must open the oak door within 2 s after the end of the watch."], "When the thief guards the oak door, Ana must open the oak door within 2 s after the start of the watch.", 'no'),
    (LOGS, ["During every maintenance, the server must not answer any request."], "Between the start of every maintenance and the end of the maintenance, the server must not answer any request.", 'yes'), (LOGS, ["Between the start of every maintenance and the end of the maintenance, the server must not answer any request."], "The server must not answer any request.", 'no')]
TELLS = [       # word list, rules, claim, what the history that breaks the claim says about how things are before anything happens
    (LOCKED, [], "The oak door must not be locked now.", ['at the start, the oak door is locked']), (LOCKED + 'START\nThe oak door is locked.\n', [], "The oak door must not be locked now.", []), (TALL, [], "The height of the thief must not be 2 cm.", ['the height of the thief is 2 cm']),
    (LU.replace('the oak door: door', 'the oak door, the red door: door').replace('The oak', 'The red'), [], "The oak door must not be locked now.", []),         # it gets locked later
    (PAIR % "", [], "There must be at most 1 door.", ['also there: door 1'])]
def one(job):
    kind, words, rules, x, want, *size = job; d = Document(words + 'RULES\n' + '\n'.join(rules)); assert not d.problems, d.problems; fs = [f for _, _, f in d.rules]
    if kind == 'clash':
        r, h, core = solve.trap(d, fs, [x], *size); ok = (r, core) == (('none', None) if want is None else (want, None) if want in ('unknown', 'stuck') else ('clash', want)); got = r, core
        if r == 'clash': ok = ok and not all(h.true(fs[i]) for i in core)          # as long as 'we' do nothing, one of them is broken
    else:
        claim = read(d.words, x).formula; r, h = solve.follows(d, fs, claim, 2); ok = r == ('no' if kind == 'tells' else want); got = r,
        if kind == 'tells' and h: got = [l for l in solve.tell(d, h) if ' ms ' not in l]; ok = got == want
        if r == 'no': ok = ok and all(h.true(f) for f in fs) and not h.true(claim)       # the example holds up without the solver
    return ok, kind, rules, x, got, want, solve.tell(d, h) if h and not ok else ''
if __name__ == '__main__':
    jobs = [('clash', *j) for j in CLASHES] + [('follows', *j) for j in FOLLOWS] + [('tells', *j) for j in TELLS]
    with multiprocessing.get_context('fork').Pool(CPUS) as pool: out = pool.map(one, jobs, 1)
    for ok, *x in out: ok or print('WRONG', *x, sep='\n   ')
    print('%d of %d as worked out by hand' % (sum(o[0] for o in out), len(out))); sys.exit(not all(o[0] for o in out))
