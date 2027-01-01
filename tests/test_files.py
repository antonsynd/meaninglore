"""Whole files and logs: what is reported, answered or refused. Each case was worked out by hand.      python3 tests/test_files.py"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE)]
from meaninglore import Document, Problem, Refused, read
PARCELS = '''KINDS
client: person
driver: person
van
parcel
order: event; sender (client)
break: lasting event
NAMES
the office: driver
the blue van: van
EVENTS
driver delivers order | noun delivery
driver loads parcel with van | noun loading
order fails | noun failure
STATES
van is locked
AMOUNTS
order or parcel has weight in kg | verb weighs | more heavier | less lighter
van has load in kg
delivery has delay in ms | more slower | less faster
order has price in euros | verb costs
van has temperature in °C | more warmer | less colder | can be negative
driver has rating
'''
TOWN = '''KINDS
character: person
door
key
room
NAMES
the baker, the thief: character
the gate: door
the attic, the hall: room
the pin: key
STATES
character is awake
door is locked
character is in room
FIXED
character has key
EVENTS
character opens door | noun opening
character locks door | noun locking
  starts the door is locked
character unlocks door | noun unlocking
  ends the door is locked
character wakes | past woke | noun waking
  starts the character is awake
'''
NAP = 'character naps | noun nap\n'
SHOP = '''KINDS
client
server
lamp
request: event; sender (client)
urgent request: request
NAMES
the server: server
FIXED
request has lamp
STATES
lamp is lit
EVENTS
server answers request | noun answer
client lights lamp | noun lighting | lasting
  starts the lamp is lit
client darkens lamp | noun darkening | lasting
  ends the lamp is lit
'''
SOON = 'RULES\nThe server must answer every request within 1 s after the request.\n'; DAY = 1767571200000       # 2026-01-05, midnight
O = lambda i, t, **k: {'event': 'order', 'id': 'o%d' % i, 't': t, 'sender': 'ann', **k}
ENGINE = 'KINDS\nengine\nNAMES\nE1, E2: engine\nAMOUNTS\n'
FEET = 'KINDS\ndoor\nwall\nNAMES\nthe gate: door\nthe east wall: wall\nAMOUNTS\n%s\n%s\nSTART\nThe gate has a height of 5 feet.\nThe east wall has a width of 6 feet.\nRULES\nThe height of the gate must be more than the width of the east wall.\nThe height of the gate must be at least 1 foot.\n'
SIZED = [O(1, 0, weight=2, price=10), O(2, 10, weight=3.5, price=20), O(3, 20, weight=0.5, price=5), {'event': 'delivery', 'of': 'o1', 'by': 'bo', 't': 50, 'delay': 50}, {'event': 'delivery', 'of': 'o2', 'by': 'bo', 't': 3010, 'delay': 3000}, {'event': 'failure', 'of': 'o3', 't': 30}, {'event': 'failure', 'of': 'o3', 't': 40}, {'thing': 'bo', 'kind': 'driver', 'rating': 4.5}]
CLUB = TOWN.replace('FIXED', 'character believes that\nFIXED') + 'AMOUNTS\ncharacter has height in cm | more taller | less shorter\nroom has temperature in °C | more warmer | less colder | can be negative\n'
KNOCKS = CLUB + 'EVENTS\nperson knocks | noun knock\nSTART\nthe baker has a height of 170 cm\nthe thief has a height of 210 cm\nthe attic has a temperature of 3 °C\nSCENES\n1 the baker knocks\n3 the baker knocks\nRULES\n'
VISIT = 'character enters room | noun entry\n  ends the character is in any room\n  starts the character is in the room\n'
STAY = CLUB.replace('AMOUNTS', VISIT + 'AMOUNTS') + 'START\nthe thief is in the hall\nthe thief is awake\nSCENES\n1 the baker enters the attic\n2 the baker enters the hall\n4 the thief enters the attic\n5 the baker enters the attic\n'
R = {'event': 'request', 'id': 'r1', 't': DAY + 3600000, 'sender': 'ann'}
VAULT = '''KINDS
character: person
door
NAMES
Ana, the thief, the baker: character
the oak gate, the iron gate: door
EVENTS
character opens door | noun opening
  needs the door is not locked
  starts the character knows the opening
character locks door | noun locking
  starts the door is locked
character unlocks door | noun unlocking
  ends the door is locked
character sees deed (opening or locking) | past saw | participle seen | noun sighting
  starts the character knows the deed
STATES
door is locked
character knows opening or locking | past knew | participle known
'''
RUMOUR = VAULT.replace('STATES\n', 'character discovers opening | noun discovery\n  starts the character knows of the opening\ncharacter forgets opening | noun forgetting\n  ends the character knows of the opening\ncharacter confuses opening | noun confusion\n  ends the character knows the opening\nSTATES\ncharacter knows of opening\n')
AWAKE = VAULT.replace('  needs the door is not locked\n', '  needs the door is not locked\n  needs the character is awake\n').replace('STATES\n', 'character wakes character2 (character) | noun waking\n  starts the character2 is awake\nSTATES\ncharacter is awake\n')
KNOWS = VAULT.replace('STATES\n', 'character studies | noun study\n  starts the character knows every opening\ncharacter boasts | noun boast\n  needs the character knows every opening\nSTATES\n')
CARE = 'KINDS\ncharacter: person\nNAMES\nAna, Bo: character\nEVENTS\ncharacter tends character2 (character) | noun tending | lasting\ncharacter sees tending | noun sighting\n  starts the character knows the tending\ncharacter studies | noun study\n  starts the character knows every tending\nSTATES\ncharacter knows tending\n'
BANK = '''KINDS
client: person
account
wage
NAMES
Ana, Bo: client
the pot, the jar: account
the pay: wage
EVENTS
client moves account to receiver (account) | noun move
  lowers the balance of the account by the size of the move
  raises the balance of the receiver by the size of the move
client drains account | noun drain
  sets the balance of the account to 0 euros
client feeds account | noun feeding
  raises the balance of the account by 5 euros
client halts | noun halt
  sets the balance of every account to 1 euro
client banks wage in account | noun deposit
  raises the balance of the account by the worth of the wage
AMOUNTS
account has balance in euros | more richer | less poorer
move has size in euros
wage has worth in euros
'''
MANY = ['guest %s%s' % (a, b) for a in 'abcdefghijklmnopqrst' for b in 'abcdefghijklmnopqrst']
# name, file, log or None, then what to expect: a part of the refusal, or the reports as (kind, line), or answers to questions, or a tuple of what goes wrong when scenes are skipped: (which, the reports)
OWED = BANK.replace('size in euros', 'size in euros | can be negative')
CASES = [
 # facts in a file
 ('START with "no"', TOWN + 'START\nno character is awake\n', None, "leave this out"),
 ('START with "any"', TOWN + 'START\nany character is awake\n', None, "'any' here can mean some or every"),
 ('needs "no"', TOWN + NAP + '  needs no door is locked\nSCENES\n1 the baker locks the gate\n2 the baker naps\n', None, [('contradiction', 1)]),
 ('needs "no", and it is so', TOWN + NAP + '  needs no door is locked\nSCENES\n2 the baker naps\n', None, []),
 ('needs "not any"', TOWN + NAP + '  needs the character is not in any room\nSTART\nthe baker is in the attic\nSCENES\n1 the baker naps\n', None, [('contradiction', 0)]),
 ('needs "any"', TOWN + NAP + '  needs the character is in any room\n', None, "'any' here can mean some or every"),
 ('needs "not every"', TOWN + NAP + '  needs every door is not locked\n', None, "none, or not all"),
 ('starts with "not"', TOWN + NAP + '  starts the character is not awake\n', None, "without 'not' or 'no'"),
 ('ends with "any"', TOWN + NAP + '  ends any door is locked\nSTART\nthe gate is locked\nSCENES\n1 the baker naps\nQUESTIONS\n', None, {'Is the gate locked now?': 'no'}),
 ('an event that changes a fixed fact', TOWN + NAP + '  starts the character has the pin\n', None, 'never changes'),
 ('a claim in a scene', TOWN + 'SCENES\n1 the baker wakes\n1 the baker is awake\n1 the thief is awake\n1 no character is awake\n', None, [('gap', 2), ('contradiction', 3)]),
 ('a rule that stops holding twice', TOWN + 'START\nthe gate is locked\nRULES\nAt every moment, the gate must be locked.\nSCENES\n1 the baker unlocks the gate\n2 the baker locks the gate\n3 the thief unlocks the gate\n4 the thief opens the gate\n', None, [('contradiction', 0), ('contradiction', 2)]),
 ('two things stop holding, one after the other', TOWN + 'START\nevery character is awake\nRULES\nAt every moment, every character must be in a room.\nSCENES\n1 the baker opens the gate\n', None, [('broken', None), ('broken', None)]),
 ('a need that is met later', TOWN + NAP + '  needs the character is awake\nSCENES\n1 the baker naps\n2 the baker wakes\n3 the baker naps\n', None, [('gap', 0)]),
 ('a need about something fixed', TOWN + NAP + '  needs the character has the pin\nSTART\nthe baker has the pin\nSCENES\n1 the baker naps\n2 the thief naps\n', None, [('broken', 1)]),
 ('two characters in one event', TOWN + 'character rouses character | noun rousing\n  starts the character is awake\n', None, 'could be 2 things in this event'),
 ('no room in this event', TOWN + NAP + '  starts the character is in the room\n', None, 'this event has no room'),
 ('someone in a scene', TOWN + 'SCENES\n1 every character wakes\n', None, 'line 26'),
 ('who does not fit', TOWN + 'SCENES\n1 the pin wakes\n', None, 'wants a character there'),
 ('a part that is missing', TOWN + 'character goes to room | past went | noun trip\nSCENES\n1 the baker goes\n', None, "say 'to ...' too"),
 ('a fact that does not fit', TOWN + 'START\nthe gate is awake\n', None, "doesn't let a door be 'awake'"),
 ('scenes out of order', TOWN + 'SCENES\n2 the baker wakes\n1 the thief wakes\n', None, 'scene 2 comes after scene 1'),
 # units
 ('a week is 7 days', TOWN + 'DAYS\n1 the baker locks the gate\n9 the thief unlocks the gate\nRULES\nWhen a character locks a door, the thief must unlock the door within 1 week after the locking.\n', None, [('broken', 0)]),
 ('a week is 7 days, just', TOWN + 'DAYS\n1 the baker locks the gate\n8 the thief unlocks the gate\nRULES\nWhen a character locks a door, the thief must unlock the door within 1 week after the locking.\n', None, []),
 ('no hours in days', TOWN + 'DAYS\n1 the baker locks the gate\nRULES\nThe thief must unlock the gate within 2 h after every locking.\n', None, 'counts in days'),
 ('no weeks in scenes', TOWN + 'SCENES\n1 the baker locks the gate\nRULES\nThe thief must unlock the gate within 1 week after every locking.\n', None, 'counts in scenes'),
 ('no dates in scenes', TOWN + 'SCENES\n1 the baker locks the gate\nRULES\nThe thief must unlock the gate before 2026-01-05.\n', None, 'has no dates'),
 # dates: the whole day
 ('on a date', SHOP, [R], {'Which requests happened on 2026-01-05?': 'r1', 'Which requests happened during 2026-01-05?': 'r1', 'Which requests happened after 2026-01-05?': 'none', 'Which requests happened before 2026-01-05?': 'none',
    'Which requests happened before 2026-01-06?': 'r1', 'Which requests happened after 2026-01-04?': 'r1', 'Which requests happened after 2026-01-05T00:30?': 'r1', 'Which requests happened after 2026-01-05T01:30?': 'none', 'Which requests happened on 2026-01-04?': 'none'}),
 ('a date that is none', SHOP + 'RULES\nThe server must answer every request before 2026-02-30.\n', [], 'is not a date'),
 ('so long after a day', SHOP + 'RULES\nThe server must answer every request within 10 s after 2026-02-20.\n', [], 'Give the time too'),
 # logs
 ('START holds for what the log adds', TOWN + 'START\nevery door is locked\n', [{'thing': 'd1', 'kind': 'door'}], {'Which doors are locked now?': 'the gate, d1'}),
 ('an effect counts from the end', SHOP, [{'event': 'lighting', 't': 0, 'end': 1000, 'by': 'ann', 'of': 'l'}, {'event': 'darkening', 't': 100, 'end': 500, 'by': 'ann', 'of': 'l'}], {'Which lamps are lit now?': 'l'}),
 ('an effect counts from the end, the other way', SHOP, [{'event': 'lighting', 't': 100, 'end': 500, 'by': 'ann', 'of': 'l'}, {'event': 'darkening', 't': 0, 'end': 1000, 'by': 'ann', 'of': 'l'}], {'Which lamps are lit now?': 'none'}),
 ('ids can be numbers', SHOP + SOON, [{'event': 'request', 'id': 7, 't': 0, 'sender': 'ann'}, {'event': 'answer', 't': 5, 'by': 'server', 'of': 7}], []),
 ('the parent has the role', SHOP + SOON, [{**R, 'event': 'urgent request'}], [('broken', 0)]),
 ('a fact in a log', SHOP + 'RULES\nThe server must answer every request that has a lamp.\n', [R, {**R, 'id': 'r2'}, {'fact': 'has', 'of': ['r1', 'l1']}], [('broken', 0)]),
 ('one end of a fact settles the other', SHOP + 'FIXED\nclient has lamp\n' + 'RULES\nThe server must answer every request that has a lamp.\n', [R, {'fact': 'has', 'of': ['r1', 'l1']}], [('broken', 0)]),
 ('the same ms, whatever the order of the lines', SHOP + SOON, [{'event': 'answer', 't': DAY + 3600000, 'by': 'server', 'of': 'r1'}, R], []),
 ('an id that is a name without "the"', SHOP, [{'thing': 'server', 'kind': 'server'}], "the id 'the server' is taken by a name"),
 ('an id that is a list', SHOP, [{**R, 'sender': ['ann', 'bob']}], 'is not an id'),
 ('a list for a line', SHOP, ['[1]'], 'log line 1'),
 ('no number', SHOP, ['{"event": "request", "t": NaN, "sender": "ann"}'], '"t" has to be a whole number'),
 ('a time zone', SHOP, [R], {'Which requests happened after 2026-01-05T03:30+02:00?': 'none', 'Which requests happened after 2026-01-05T02:30+02:00?': 'r1'}),
 ('something that lasts, before and after', SHOP, [{'event': 'lighting', 'id': 'e', 't': DAY + 1000, 'end': DAY + 5000, 'by': 'ann', 'of': 'l'}], {'How many lightings happened within 2 s after 2026-01-05T00:00?': '0', 'How many lightings happened within 5 s after 2026-01-05T00:00?': '1',
    'How many lightings happened within 3 s before 2026-01-05T00:00:06?': '0', 'How many lightings happened within 5 s before 2026-01-05T00:00:06?': '1', 'How many lightings happened before 2026-01-05T00:00:04?': '0'}),
 ('throughout something that starts later', SHOP + 'KINDS\nwatch: lasting event\nRULES\nEvery lamp must be lit throughout every watch.\n', [{'event': 'lighting', 't': 0, 'end': 5, 'by': 'ann', 'of': 'l'}, {'event': 'darkening', 't': 10, 'end': 20, 'by': 'ann', 'of': 'l'}, {'event': 'watch', 't': 100, 'end': 200}], [('contradiction', 2)]),
 ('an event that is a list', SHOP, [{'event': [], 't': 0}], "'[]' is not an event"),
 ('null for a line', SHOP, ['null'], 'log line 1'),
 ('an empty line', SHOP, ['', R], {'Which requests happened after 2026-01-05?': 'none', 'How many requests happened on 2026-01-05?': '1'}),
 ('part of a ms', SHOP, [{**R, 't': 1.5}], 'whole number'),
 ('a client that is a request too', SHOP, [R, {'event': 'answer', 't': DAY + 3600001, 'by': 'the server', 'of': 'ann'}], 'wants a request there'),
 ('an event for a thing', SHOP, [{'thing': 'x', 'kind': 'request'}], 'not a kind of thing'),
 ('the ends of two different facts', SHOP + 'KINDS\nfridge\nFIXED\nfridge has lamp\nclient has server\n', [{'thing': 'f', 'kind': 'fridge'}, {'fact': 'has', 'of': ['f', 'the server']}], "doesn't let a fridge 'have' a server"),
 ('two rules in one', SHOP + 'RULES\nThe server must answer every request, and no client may light any lamp.\n', [R, {'event': 'lighting', 't': 1, 'end': 2, 'by': 'ann', 'of': 'l'}], [('broken', 0), ('broken', 1)]),
 ('a condition', SHOP + 'RULES\nIf a request has a lamp, the server must answer it.\n', [R, {**R, 'id': 'r2'}, {'fact': 'has', 'of': ['r2', 'l1']}], [('broken', 1)]),
 ('not JSON', SHOP, ['{"event"'], 'log line 1 is not JSON'),
 ('neither event, thing nor fact', SHOP, [R, {'t': 5}], 'log line 2: say "event"'),
 ('no time', SHOP, [{'event': 'request', 'sender': 'ann'}], '"t" has to be a whole number'),
 ('a role is missing', SHOP, [{'event': 'answer', 't': 1, 'by': 'the server'}], "wants 'of' too"),
 ('a role too many', SHOP, [{**R, 'to': 'ann'}], "doesn't give 'request' a 'to'"),
 ('an unknown request', SHOP, [{'event': 'answer', 't': 1, 'by': 'the server', 'of': 'r5'}], "nothing in the log has the id 'r5'"),
 ('an unknown fact', SHOP, [R, {'fact': 'hsa', 'of': ['r1', 'l1']}], 'not under FIXED'),
 ('a state as a fact', SHOP, [{'fact': 'lit', 'of': ['l1']}], 'started by an event'),
 ('the same id twice', SHOP, [R, {**R, 't': DAY}], "the id 'r1' is taken by log line 1"),
 ('the wrong kind in a role', SHOP, [{**R, 'sender': 'the server'}], 'wants a client there'),
 ('an unknown kind', SHOP, [{'thing': 'x', 'kind': 'clinet'}], 'not a kind of thing'),
 ('ends before it starts', SHOP, [{'event': 'lighting', 't': 9, 'end': 1, 'by': 'ann', 'of': 'l'}], 'ends before it starts'),
 ('what lasts needs an end', SHOP, [{'event': 'lighting', 't': 9, 'by': 'ann', 'of': 'l'}], 'give an "end"'),
 ('a moment has no end', SHOP, [{**R, 'end': DAY + 7200000}], 'lasts'),
 ('a log for a story', TOWN + 'SCENES\n1 the baker wakes\n', [], 'takes no log'),
 # word lists
 ('no sentence', TOWN + 'START\nAt the start, .\n', None, 'line'),
 ('a role name that starts with a kind', 'KINDS\ncharacter\ndoor\nEVENTS\ncharacter process (character) opens door\n', None, []),
 ('a part of an event without its preposition', 'KINDS\ncharacter\ndoor\nEVENTS\ncharacter opens door door\n', None, 'expected a preposition'),
 ('an unknown kind in a parent', 'KINDS\ndoor: gate\n', None, "'gate' has to be listed before 'door'"),
 ('a name without a kind', 'KINDS\ncharacter\nNAMES\nAna\n', None, 'say what kind they are'),
 ('a word that is two things', 'KINDS\nleaf (leaves)\nleave (leaves)\n', None, "a form of both"),
 ('its own base form', 'KINDS\ncharacter\ndoor\nNAMES\nAna: character\nthe gate: door\nEVENTS\ncharacter axes door | base axe | noun axing\nRULES\nAna must axe the gate.\nSCENES\n1 Ana axes the gate\n', None, []),
 ('an unknown word in FIXED', 'KINDS\ndoor\nFIXED\ndoor has\n', None, 'line 4'),
 ('a kind listed twice', 'KINDS\ndoor\ndoor\n', None, 'listed twice'),
 ('a kind of itself', 'KINDS\ndoor: gate\ngate: door\n', None, ''),
 ('"with" in the event and in FIXED', SHOP.replace('answers request |', 'answers request with lamp |')+ 'FIXED\nanswer has lamp\n', [], 'two meanings'),
 ('an effect without an event', 'KINDS\ndoor\nEVENTS\n  starts the door is open\n', None, 'no event above'),
 ('a preposition twice', 'KINDS\ncharacter\nroom\ndoor\nEVENTS\ncharacter goes to room to door\n', None, "'to' is there twice"),
 ('a role name for the object only', 'KINDS\ncharacter\ndoor\nNAMES\nAna: character\nthe gate: door\nEVENTS\ncharacter opens target (door) | noun opening\nSCENES\n1 Ana opens the gate\n', None, {'What is the target of every opening?': None}),
 # several things in one line
 ('a list in START and in a scene', TOWN + "START\nthe baker and the thief are awake\nthe baker is in the hall\nSCENES\n1 the baker and the thief open the gate\n1 the baker and the thief are awake\nQUESTIONS\nWho is awake now?\nHow many openings happened after scene 0?\n", None, {'Who is awake now?': 'the baker, the thief', 'How many openings happened after scene 0?': '2'}),
 ('three in a list, with a comma before "and"', 'KINDS\ncharacter\nNAMES\nAna, Bo, Cy: character\nEVENTS\ncharacter waves | noun wave\nSCENES\n1 Ana, Bo, and Cy wave\n2 Ana, Bo and Cy wave\nQUESTIONS\nHow many waves happened after scene 0?\n', None, {'How many waves happened after scene 0?': '6'}),
 ('a list in what an event starts', 'KINDS\ncharacter\nNAMES\nAna, Bo: character\nSTATES\ncharacter is awake\nEVENTS\ncharacter wakes friend (character) | noun waking\n starts the character and the friend are awake\nSCENES\n1 Ana wakes Bo\nQUESTIONS\nWhich characters are awake now?\n', None, {'Which characters are awake now?': 'Ana, Bo'}),
 ('a list of people who believe something', 'KINDS\ncharacter\nclue\nNAMES\nAna, Bo: character\nthe note, the ring: clue\nSTATES\ncharacter is awake\ncharacter knows clue\ncharacter believes that\nSTART\nAna and Bo believe that Ana is awake\nAna knows the note and the ring\nQUESTIONS\nWhich characters believe that Ana is awake now?\nWhich characters know the ring now?\n', None, {'Which characters believe that Ana is awake now?': 'Ana, Bo', 'Which characters know the ring now?': 'Ana'}),
 ('each one in a list has to fit', TOWN + 'SCENES\n1 the baker and the pin wake\n', None, 'wants a character there'),
 ('each one in a list has its own needs', TOWN + NAP + ' needs the character is awake\nSTART\nthe baker is awake\nSCENES\n1 the baker and the thief nap\n', None, [('gap', 1)]),
 ('the same one twice in a list', TOWN + 'SCENES\n1 the baker and the baker wake\n', None, 'the same one twice'),
 ('a list after the verb', TOWN + 'character greets friend (character) | noun greeting\nSCENES\n1 the baker greets the baker and the thief\n', None, "can mean one greeting or several"),
 ('"not" with a list', TOWN + 'SCENES\n1 the baker and the thief are not awake\n', None, 'neither, or not both'),
 ('a list with a verb for one', TOWN + 'SCENES\n1 the baker and the thief wakes\n', None, "isn't a sentence"),
 ('how many of them happened, without a time', TOWN + 'QUESTIONS\nHow many openings happened?\n', None, "say when, such as 'happened after ...'"),
 # where a report goes
 ('the end of a scene, in the scene that broke it', TOWN + 'SCENES\n1 the baker wakes\n2 the baker locks the gate\n3 the baker opens the gate\n4 the baker unlocks the gate\nRULES\nAt the end of scene 3, the gate must not be locked.\n', None, [('contradiction', 2)]),
 ('during a scene, with nothing to point at', TOWN + 'SCENES\n1 the baker wakes\n3 the baker locks the gate\n4 the baker wakes\nRULES\nThe thief must open the gate during scene 3.\n', None, [('broken', 1)]),
 ('between two scenes', TOWN + 'SCENES\n1 the baker wakes\n3 the baker locks the gate\n4 the baker wakes\nRULES\nBetween scene 1 and scene 4, the thief must open the gate.\n', None, [('broken', 2)]),
 ('a list in a scene fact, one of them not so', TOWN + 'START\nthe baker is awake\nSCENES\n1 the baker and the thief are awake\n', None, [('gap', 1)]),
 ('"no" with a list', TOWN + 'SCENES\n1 the baker is in no room and the hall\n', None, 'neither, or not both'),
 ('a list on both sides', TOWN + 'START\nthe baker and the thief are in the hall and the attic\n', None, 'one with one'),
 ('a name with "and" in it is no list', 'KINDS\ncharacter\nroom\nNAMES\nAna, Cy: character\nthe hall, the hall and Cy: room\nEVENTS\ncharacter enters room | noun entry\nSCENES\n1 Ana enters the hall and Cy\n', None, []),
 ('late for "before scene 3"', TOWN + 'SCENES\n1 the baker wakes\n2 the baker wakes\n3 the baker wakes\n4 the baker wakes\nRULES\nThe thief must open the gate before scene 3.\n', None, [('broken', 1)]),
 ('late for "before the start of scene 3"', TOWN + 'SCENES\n1 the baker wakes\n2 the baker wakes\n3 the baker wakes\n4 the baker wakes\nRULES\nThe thief must open the gate before the start of scene 3.\n', None, [('broken', 1)]),
 ('late for "after scene 1"', TOWN + 'SCENES\n1 the baker wakes\n2 the baker wakes\n3 the baker wakes\n4 the baker wakes\nRULES\nThe thief must open the gate after scene 1.\n', None, [('broken', 3)]),
 ('late for "within 2 scenes after scene 1"', TOWN + 'SCENES\n1 the baker wakes\n2 the baker wakes\n3 the baker wakes\n4 the baker wakes\nRULES\nThe thief must open the gate within 2 scenes after scene 1.\n', None, [('broken', 2)]),
 ('late for "during scene 9"', TOWN + 'SCENES\n1 the baker wakes\n2 the baker wakes\n3 the baker wakes\n4 the baker wakes\nRULES\nThe thief must open the gate during scene 9.\n', None, [('broken', 3)]),
 ('at some moment in a scene', TOWN + 'SCENES\n1 the baker wakes\n2 the baker wakes\n3 the baker wakes\nRULES\nThe gate must be locked at some moment during scene 2.\n', None, [('broken', 1)]),
 ('at some moment in the scenes after one', TOWN + 'SCENES\n1 the baker wakes\n2 the baker wakes\n3 the baker wakes\n4 the baker wakes\nRULES\nThe gate must be locked at some moment during the 2 scenes after scene 1.\n', None, [('broken', 2)]),
 ('from one scene until another', TOWN + 'SCENES\n1 the baker wakes\n2 the baker wakes\n3 the baker wakes\n4 the baker wakes\nRULES\nThe gate must be locked from the start of scene 2 until the end of scene 3.\n', None, [('gap', 0)]),
 ('a rule about what has happened, with two ways to keep it', TOWN + 'SCENES\n1 the baker wakes\n2 the baker wakes\n3 the baker wakes\n4 the baker wakes\nRULES\nThe thief must [open the gate before scene 2] or [lock the gate before scene 4].\n', None, [('broken', 2)]),
 ('"no" twice in a fact', TOWN + NAP + ' needs no door is not locked\n', None, "only one of each"),
 ('"no" on both sides of a fact', TOWN + NAP + ' needs no character is in no room\n', None, "only one of each"),
 ('an event that starts a "not"', TOWN + NAP + ' starts the character is not awake\n', None, "say what the event ends without"),
 ('an event that ends a "not"', TOWN + NAP + ' ends the character is not awake\n', None, "say what the event starts without"),
 ('a part given twice in a scene', TOWN + 'character goes to room | noun trip\nSCENES\n1 the baker goes to the hall to the attic\n', None, "doesn't give 'go' a 'to ...'"),
 ('a part called by its kind', 'KINDS\ncharacter\ndoor\nNAMES\nAna: character\nthe gate: door\nSTATES\ndoor is locked\nEVENTS\ncharacter locks target (door) | noun locking\n starts the door is locked\nSCENES\n1 Ana locks the gate\nQUESTIONS\nIs the gate locked now?\n', None, {'Is the gate locked now?': 'yes'}),
 ('the number of a bad log line', SHOP, [{'event': 'request', 'id': 'r1', 't': 5, 'sender': 'ann'}, {'event': 'nothing', 't': 6}], 'log line 2'),
 ('a rule about a date, in a log out of order', SHOP + 'server restarts | noun restart\nRULES\nBetween 2026-01-01T09:00 and 2026-01-03T12:00, the server must restart.\n', [{'event': 'request', 'id': 'r1', 't': DAY - 2 * 86400000 + 36000000, 'sender': 'ann'}, {'event': 'request', 'id': 'r2', 't': DAY - 4 * 86400000 + 28800000, 'sender': 'ann'}, {'event': 'request', 'id': 'r3', 't': DAY - 3 * 86400000, 'sender': 'ann'}], [('broken', 0)]),
 ('a rule about a date, while something lasts', SHOP + 'server restarts | noun restart\nRULES\nDuring 2026-01-05, the server must restart.\n', [{'event': 'lighting', 't': DAY + 1000, 'end': DAY + 3 * 86400000, 'by': 'ann', 'of': 'l1'}], [('broken', 0)]),
 ('a past of its own gives the participle too', 'KINDS\ncharacter: person\ncity\nNAMES\nAna: character\nRome: city\nEVENTS\ncharacter rings city | past ringed | noun ringing\nSCENES\n1 Ana rings Rome\nQUESTIONS\nWas Rome ringed by Ana after scene 0?\n', None, {'Was Rome ringed by Ana after scene 0?': 'yes'}),
 ('a verb with two sets of forms', 'KINDS\ncharacter\nEVENTS\ncharacter lies | noun lie\n', None, 'two sets of forms'),
 ('and with one of them given', 'KINDS\ncharacter: person\nNAMES\nAna: character\nEVENTS\ncharacter lies | past lied | noun lie\nSCENES\n1 Ana lies\nQUESTIONS\nWho lied?\n', None, {'Who lied?': 'Ana'}),
 ('a list of places', TOWN + 'START\nthe baker is in the hall and the attic\nQUESTIONS\nIs the baker in the attic now?\nIs the baker in the hall now?\n', None, {'Is the baker in the attic now?': 'yes', 'Is the baker in the hall now?': 'yes'}),
 # amounts, in a story
 ('amounts under START', CLUB + 'START\nthe baker has a height of 170 cm\nthe height of the thief is 170.5 cm\nthe attic has a temperature of -3 °C\nRULES\nThe baker must be taller than the thief.\nQUESTIONS\nWhat is the height of the thief?\nWhat is the temperature of the attic?\nWho is taller than the baker?\nIs the baker shorter than the thief?\n', None, {'What is the height of the thief?': '170.5 cm', 'What is the temperature of the attic?': '-3 °C', 'Who is taller than the baker?': 'the thief', 'Is the baker shorter than the thief?': 'yes'}),
 ('an amount too small', CLUB + 'START\nthe baker has a height of 170 cm\nthe height of the thief is 170.5 cm\nRULES\nThe baker must be taller than the thief.\nThe thief must be taller than the baker.\n', None, [('broken', None)]),
 ('an amount nobody gave', CLUB + 'START\nthe baker has a height of 170 cm\nRULES\nThe baker must be taller than the thief.\n', None, "the thief has no height, and a rule or a question needs it"),
 ('an amount given twice', CLUB + 'START\nthe baker has a height of 170 cm\nthe height of the baker is 180 cm\n', None, 'the baker has a different height elsewhere'),
 ('the same amount given twice', CLUB + 'START\nthe baker has a height of 170 cm\nthe height of the baker is 170 cm\nRULES\nThe baker must be taller than 1 cm.\n', None, []),
 ('an amount below 0', CLUB + 'START\nthe baker has a height of -3 cm\n', None, 'never below 0'),
 ('an amount in another unit', CLUB + 'START\nthe baker has a height of 3 °C\n', None, "gives 'height' in cm"),
 ('an amount for a kind without it', CLUB + 'START\nthe gate has a height of 3 cm\n', None, "doesn't give a door a height"),
 ('an amount in a scene, for a thing', CLUB + 'SCENES\n1 the baker has a height of 5 cm\n', None, 'START'),
 ('events with amounts', PARCELS.replace(' ms', ' km') + 'NAMES\nBo: client\nthe big box: parcel\nEVENTS\nclient mails parcel | noun mailing\nAMOUNTS\nmailing has fee in euros\nRULES\nNo mailing may have a fee of more than 5 euros.\nSCENES\n1 Bo mails the big box with a fee of 7 euros\n2 Bo mails the big box with a fee of 1 euro\nQUESTIONS\nHow many mailings have a fee of exactly 1 euro?\nWhat is the total fee of all mailings?\nWhat is the average fee of all mailings?\n', None, {'How many mailings have a fee of exactly 1 euro?': '1', 'What is the total fee of all mailings?': '8 euros', 'What is the average fee of all mailings?': '4 euros'}),
 # ... and in a log
 ('amounts in a log', PARCELS + 'RULES\nNo order may weigh more than 3 kg.\nEvery order that costs more than 15 euros must be delivered by a driver that has a rating of at least 4.\nEvery delivery must have a delay of at most 2 s.\n', SIZED, 'the office has no rating'),
 ('... with the last one given', PARCELS + 'RULES\nNo order may weigh more than 3 kg.\nEvery order that costs more than 15 euros must be delivered by a driver that has a rating of at least 4.\nEvery delivery must have a delay of at most 2 s.\n', [*SIZED, {'fact': 'rating', 'of': 'the office', 'is': 1}], [('broken', 1), ('broken', 4)]),
 ('sums, averages and shares', PARCELS, SIZED, {'What is the total weight of all orders?': '6 kg', 'What was the average weight of orders that were delivered?': '2.75 kg', 'What is the average weight of all orders?': '2 kg', 'What percentage of orders failed?': 'about 33.3333% (1 of 3)', 'What percentage of breaks happened after 2026-01-01T10:00?': 'there are none', 'What is the average delay of all deliveries?': '1525 ms', 'What is the average load of all vans?': "the blue van has no load, and a rule or a question needs it"}),
 ('rules about sums, averages and shares', PARCELS + 'RULES\nThe total weight of all orders must be at most 6 kg.\nThe total weight of all orders must be less than 6 kg.\nThe average price of all orders must be more than 11 euros.\nAt least 60% of orders must be delivered.\nAt least 67% of orders must be delivered.\nAt most 33% of orders may fail.\nAt most 34% of orders may fail.\nAt least 90% of breaks must be after the first delivery.\n', SIZED, [('broken', None)] * 3),
 ('an average of nothing', PARCELS + 'RULES\nThe average delay of all deliveries must be at most 1 s.\nThe total weight of all orders must be at most 1 kg.\nQUESTIONS\nWhat is the average delay of all deliveries?\nWhat is the total weight of all orders?\n', [], {'What is the average delay of all deliveries?': 'none', 'What is the total weight of all orders?': '0 kg'}),
 ('an amount that is no number', PARCELS, [O(1, 0, weight='2 kg')], '"weight" has to be a number of kg'), ('an amount that is true', PARCELS, [O(1, 0, weight=True)], '"weight" has to be a number of kg'),
 ('an amount below 0 in a log', PARCELS, [O(1, 0, weight=-1)], "never below 0"), ('a field nobody knows', PARCELS, [O(1, 0, wieght=1)], "doesn't give 'order' a 'wieght'"),
 ('a missing amount that no rule needs', PARCELS + 'RULES\nNo order may cost more than 5 euros.\n', [O(1, 0, price=3)], []), ('a missing amount that a rule needs', PARCELS + 'RULES\nNo order may cost more than 5 euros.\n', [O(1, 0, weight=3)], 'o1 has no price'),
 ('an amount as a fact', PARCELS + 'RULES\nThe blue van must be colder than -2 °C.\n', [{'fact': 'temperature', 'of': 'the blue van', 'is': -2.5}], []), ('a fact that is not cold enough', PARCELS + 'RULES\nThe blue van must be colder than -2 °C.\n', [{'fact': 'temperature', 'of': 'the blue van', 'is': -2}], [('broken', None)]),
 ('two facts that differ', PARCELS, [{'fact': 'load', 'of': 'the blue van', 'is': 2}, {'fact': 'load', 'of': 'the blue van', 'is': 3}], 'two different loads'),
 ('how long an event lasts', PARCELS + 'RULES\nEvery break must last at most 1.5 min.\n', [{'event': 'break', 't': 0, 'end': 90000}, {'event': 'break', 't': 100000, 'end': 190001}], [('broken', 1)]),
 # the word list
 ('an amount named twice', PARCELS + 'van has load in kg\n', None, 'listed twice'), ('a unit of two words', PARCELS + 'van has size in square feet\n', None, 'write a unit as one word'), ('more, for two amounts', PARCELS + 'van has size in m | more heavier\n', None, 'one word, one sense'), ('an amount called like a kind', PARCELS + 'van has parcel in kg\n', None, 'one word, one sense'), ('an amount without "has"', PARCELS + 'van size in m\n', None, 'write an amount as'),
 # the first and the last, how long, clauses in a time phrase, unless
 ('an average of nothing lifts nothing', PARCELS + 'RULES\nEvery order must be delivered unless the order is heavier than the average weight of all parcels.\nEvery order must be delivered unless at least 90% of parcels are heavier than 5 kg.\nEvery order that is not heavier than the average weight of all parcels must be delivered.\n', [O(1, 0, weight=2), O(2, 5, weight=3)], [('broken', 0), ('broken', 1)] * 2),
 ('a share of nothing, asked about', PARCELS, [], {'Did more than 50% of orders fail?': 'no', 'Which drivers delivered at least 90% of orders?': 'none', 'What percentage of orders failed?': 'there are none'}),
 ('no first one to measure from', PARCELS + 'RULES\nWithin 5 s after the end of the first break, the office must deliver an order.\nThe office must deliver [every order] during the second break.\nThe office must deliver every order between the first failure of the order and the last failure of the order.\nAt the end of the first break, the blue van must be locked.\nFrom the end of the first break until the start of the second break, the blue van must be locked.\n', [O(1, 0)], []),
 ('... and with one', PARCELS + 'RULES\nWithin 5 s after the end of the first break, the office must deliver an order.\nThe office must deliver [every order] during the second break.\nThe office must deliver every order between the first failure of the order and the last failure of the order.\nAt the end of the first break, the blue van must be locked.\n', [O(1, 0), {'event': 'break', 't': 10, 'end': 20}, {'event': 'failure', 'of': 'o1', 't': 30}], [('broken', 1), ('broken', 2), ('gap', 1)]),       # there is no second break, and nothing says whether the van is locked
 ('at most two of nothing', PARCELS + 'RULES\nThe office must deliver [at most 1 order] during the first break.\nThe office must deliver [exactly 1 order] during the first break.\nLess than 50% of orders must be delivered during the first break.\nThere must be a delivery during the first break.\n', [O(1, 0), O(2, 1)], []),
 ('... and of something', PARCELS + 'RULES\nThe office must deliver [at most 1 order] during the first break.\nThe office must deliver [exactly 1 order] during the first break.\nLess than 50% of orders must be delivered during the first break.\nThere must be a delivery during the first break.\n', [O(1, 0), O(2, 1), {'event': 'break', 't': 10, 'end': 20}, {'event': 'break', 't': 30, 'end': 40}, *[{'event': 'delivery', 'of': 'o%d' % i, 'by': 'the office', 't': 30 + i} for i in (1, 2)]], [('broken', 2)] * 2),
 ('at most two of something without an average', PARCELS + 'RULES\nAt most 1 order must be heavier than the average weight of all parcels.\nAt least 3 orders must be heavier than the average weight of all parcels.\n', [O(1, 0, weight=2), O(2, 5, weight=3)], []),
 ('units that differ only in capitals', ENGINE + 'engine has power in MW\nengine has draw in mW\n', None, 'differ only in capitals'), ('days next to ms', ENGINE + 'engine has age in days\nengine has lag in ms\n', None, []),
 ('feet (foot), then feet', FEET % ('door has height in feet (foot)', 'wall has width in feet'), None, [('broken', None)]), ('feet, then feet (foot)', FEET % ('wall has width in feet', 'door has height in feet (foot)'), None, [('broken', None)]),
 ('a line that ends too soon', CLUB + 'START\nthe baker has a height over\n', None, "'over' is not in the language"),
 ('where an unless rule is broken', KNOCKS + 'The baker must not knock unless the attic is warmer than 5 °C.\n', None, [('broken', 0), ('broken', 1)]), ('... and where it is lifted', KNOCKS + 'The baker must not knock unless the attic is warmer than 2 °C.\n', None, []),
 ('taller than every other one', KNOCKS + 'Every character must be taller than the baker.\nThe thief must be taller than every character.\n', None, []), ('... and not', KNOCKS + 'The baker must be taller than every character.\n', None, [('broken', None)]),
 ('taller than every other one, asked', KNOCKS, None, {'Is the thief taller than every character?': 'yes', 'Is the baker taller than every character?': 'no', 'Who is taller than every character?': 'the thief'}),
 ('a clause after must happen', PARCELS + 'RULES\nEvery delivery must happen within 5 s after the office delivers an order.\n', [], 'after each time, or after any of them'),
 ('nothing comes after itself', PARCELS + 'RULES\nWhen the office delivers an order, the office must not deliver it within 5 s after the delivery.\nWhen the office delivers an order, the office must deliver it within 5 s after the delivery.\n', [O(1, 0), {'event': 'delivery', 'of': 'o1', 'by': 'the office', 't': 9}], [('broken', 1)]),
 ('reports about an average of nothing', PARCELS + 'RULES\nThe average weight of all orders was less than 5 kg.\nThe average weight of all orders was not more than 5 kg.\n', [], [('broken', None)] * 2),
 ('people without a height', CLUB.replace('door\n', 'door\nghost: person\n', 1) + 'NAMES\nBoo: ghost\nSTART\nthe baker has a height of 170 cm\nthe thief has a height of 210 cm\n', None, {'Who is not shorter than 200 cm?': 'the thief', 'Who is shorter than 200 cm?': 'the baker'}),
 ('the first and the last', PARCELS + 'RULES\nThe first order must be delivered.\nThe last order must be delivered.\nEvery order must be lighter than the second order.\nWhen an order fails for the second time, the office must deliver the order within 1 h after the failure.\nNo order may fail for the second time.\nNo order may fail for the third time.\n', SIZED, [('broken', 2), ('broken', 6), ('broken', 6)]),
 ('the first of two at once', PARCELS + 'RULES\nThe first order must fail.\nThe second order must fail.\nThe third order must fail.\n', [O(1, 5), O(2, 5)], [('broken', 0), ('broken', 1)] * 2),
 ('which one was the last', PARCELS, SIZED, {'Which order failed for the second time?': 'o3', 'Which order failed for the third time?': 'none', 'Was the last order delivered?': 'no', 'Did a driver deliver the first order?': 'yes', 'Was the fourth order delivered?': 'no'}),
 ('how long, in a story', STAY + 'QUESTIONS\nHow long was the baker in the attic?\n', None, {'How long was the baker in the attic?': 'from scene 1 until scene 2, from scene 5 until now', 'How long was the thief in the hall?': 'from the start until scene 4', 'How long was the thief awake?': 'all the time', 'How long was the baker awake?': 'never'}),
 ('how long, in a log', SHOP + 'NAMES\nthe red lamp: lamp\n', [{'event': 'lighting', 't': DAY, 'end': DAY + 1000, 'by': 'ann', 'of': 'the red lamp'}, {'event': 'darkening', 't': DAY + 61000, 'end': DAY + 62000, 'by': 'ann', 'of': 'the red lamp'}, {'event': 'lighting', 't': DAY + 70000, 'end': DAY + 71000, 'by': 'ann', 'of': 'the red lamp'}, {'event': 'darkening', 't': DAY + 76000, 'end': DAY + 76500, 'by': 'ann', 'of': 'the red lamp'}], {'How long was the red lamp lit?': '66500 ms in total: 61 s, 5500 ms'}),
 ('before someone does something', STAY + 'RULES\nBefore the thief enters the attic, the baker must enter the hall.\nBefore the baker enters the attic, the thief must enter the attic.\nThe thief must enter the attic within 1 scene after the baker enters the hall.\nThe thief must not enter any room within 2 scenes after the baker enters the hall.\n', None, [('broken', 0), ('broken', 1), ('broken', 2)]),
 ('unless', STAY + 'RULES\nNo character may enter the attic unless the character is awake.\nThe thief must not enter the attic unless the baker is in the hall.\nThe baker must enter the attic unless the thief is a character.\nThe thief must always be in the hall unless the baker is in the attic.\n', None, [('broken', 0), ('broken', 3), ('broken', 2)]),
 ('must and must not', STAY + 'RULES\nEvery character must enter the attic and must not enter the hall.\n', None, [('broken', 1)]),
 ('what someone believes about each', CLUB + 'NAMES\nthe shed: door\nSTART\nthe baker believes that the gate is locked\nQUESTIONS\nDoes the baker believe that every door is locked now?\nDoes the baker believe that a door is locked now?\n', None, {'Does the baker believe that every door is locked now?': 'no', 'Does the baker believe that a door is locked now?': 'yes'}),
 ('which room, and leaving one out', STAY + 'QUESTIONS\nWhich room is the baker in now?\nWhich character that is not the thief entered the attic?\n', None, {'Which room is the baker in now?': 'the attic', 'Which character that is not the thief entered the attic?': 'the baker'}),
 ('a verb with forms of its own', 'KINDS\ncharacter: person\nkey\nNAMES\nAna: character\nthe pin: key\nEVENTS\ncharacter finds key | noun find\ncharacter flees | noun flight\nSCENES\n1 Ana finds the pin\n2 Ana flees\nQUESTIONS\nWho found the pin?\nWho fled?\n', None, {'Who found the pin?': 'Ana', 'Who fled?': 'Ana'}),
 # long lists, and amounts of the first and the last
 ('a long list', 'KINDS\ncharacter: person\nNAMES\n%s: character\nEVENTS\ncharacter wakes | past woke | participle woken | noun waking\n  starts the character is awake\nSTATES\ncharacter is awake\nSCENES\n1 %s and %s wake\nQUESTIONS\nHow many characters woke?\n' % (', '.join(MANY), ', '.join(MANY[:-1]), MANY[-1]), None, {'How many characters woke?': '400', 'Is guest tt awake now?': 'yes'}),
 ('a rule that is too long', 'KINDS\ncharacter: person\nNAMES\n%s: character\nEVENTS\ncharacter wakes | noun waking\nRULES\n%s and %s must each wake.\n' % (', '.join(MANY), ', '.join(MANY[:-1]), MANY[-1]), None, 'this is too long to read in one piece'),
 ('amounts of the first and the last', PARCELS, [*SIZED, {'event': 'break', 't': 100, 'end': 300}, {'event': 'break', 't': 5000, 'end': 9000}], {'How long did the first break last?': '200 ms', 'How long was the last break?': '4 s', 'How long did the third break last?': 'none'}),
 ('ids in a log stay as they are', PARCELS, [{**O(1, 5), 'id': 'pre-event-1'}], {'Which orders were not delivered?': 'pre-event-1'}),
 ('an amount of the one or the other', PARCELS + 'QUESTIONS\nWhat is the weight of the first order or the last order?\n', SIZED, 'ask about one thing at a time'),
 ('an amount of two at once', PARCELS, [{**O(1, 5), 'weight': 2}, {**O(2, 5), 'weight': 3}, {**O(3, 9), 'weight': 4}], {'What is the weight of the first order?': '2 kg (o1), 3 kg (o2)', 'What is the weight of the last order?': '4 kg', 'What is the weight of the second order?': '2 kg (o1), 3 kg (o2)', 'What is the weight of the fourth order?': 'none'}),
 # knowing what happened
 ('who knows who did it', VAULT + 'SCENES\n1 the thief opens the oak gate\n2 Ana sees the opening\n3 the baker opens the oak gate\n4 Ana sees the last opening of the oak gate\n5 the thief locks the iron gate\n6 the baker sees the locking\n6 the baker sees the opening by the thief\n', None, {'Who knew who opened the oak gate at the end of scene 1?': 'the thief',
    'Who knew who opened the oak gate at the end of scene 2?': 'Ana, the thief', 'Who knew who opened the oak gate at the end of scene 3?': 'nobody', 'Who knows who opened the oak gate now?': 'Ana, the baker', 'Who knows that the thief opened the oak gate now?': 'Ana, the thief, the baker', 'Who knows an opening of the oak gate now?': 'Ana, the thief, the baker',
    'Who knows who opened the iron gate now?': 'nobody', 'Who knows who locked the iron gate now?': 'the baker', 'Does Ana know that the thief locked the iron gate now?': 'no', 'Which openings does the thief know now?': 'the opening in scene 1', 'Which openings does Ana know now?': 'the opening in scene 1, the opening in scene 3'}),
 ('rules about knowing who did it', VAULT + 'RULES\nWhen a character opens the iron gate, the character must already know who opened the oak gate.\nThe baker must never know that the thief opened the oak gate.\nAt the end of scene 4, every character must know who opened the oak gate.\nSCENES\n1 the thief opens the oak gate\n2 the baker opens the iron gate\n3 the baker sees the first opening\n4 Ana sees the opening by the baker\n', None, [('broken', 1), ('broken', 2), ('broken', 3)]),
 ('two that did it at once', VAULT + 'SCENES\n1 Ana and the baker open the oak gate\n2 the thief sees the first opening\n3 the thief sees the opening by the baker\n', None, {'Did the thief know who opened the oak gate at the end of scene 2?': 'no', 'Does the thief know who opened the oak gate now?': 'yes', 'Which openings does the thief know now?': 'the first opening in scene 1, the second opening in scene 1'}),
 ('which opening is meant', VAULT + 'SCENES\n1 Ana opens the oak gate\n2 the baker opens the oak gate\n3 the thief sees the opening of the oak gate\n', None, "'the opening' could be 2 things: scene 1, scene 2"),
 ('two openings in one line', VAULT + 'SCENES\n1 the thief opens the oak gate\n2 the thief opens the iron gate\n3 the thief knows the opening of the oak gate and the opening of the iron gate\n', None, []),
 ('the same opening twice', VAULT + 'SCENES\n1 the thief opens the oak gate\n3 the thief knows the opening and the opening\n', None, 'this names the same one twice'),
 ('to whom', 'KINDS\ncharacter: person\nletter\nNAMES\nAna, Bo, the thief: character\nthe note: letter\nEVENTS\ncharacter sends letter to character | past sent | noun sending\ncharacter describes sending to character | noun description\nSCENES\n1 the thief sends the note to Ana\n2 Ana describes the sending to Bo\n', None, {'Who described [a sending] to Bo?': 'Ana'}),
 ('knowing what is still to come', VAULT.replace('starts  the character knows the deed', 'starts the character knows the deed').replace('  starts the character knows the deed\n', '  starts the character knows every opening\n') + 'SCENES\n1 the baker opens the iron gate\n1 Ana sees the opening\n2 the thief opens the oak gate\n', None, {'Did Ana know [that the thief opened the oak gate] at the end of scene 1?': 'no', 'Did Ana know who opened the oak gate at the end of scene 1?': 'no', 'Does Ana know that the thief opened the oak gate now?': 'no'}),
 ('nothing to know at the start', VAULT + 'START\nAna knows every opening\n', None, 'nothing has happened yet at the start'),
 ('a door called the opening', VAULT.replace('NAMES\n', 'NAMES\nthe opening: door\n') + 'SCENES\n1 Ana opens the oak gate\n2 Ana opens the oak gate\n3 the opening is not locked\n', None, []),
 ('a door called opening 0', VAULT.replace('NAMES\n', 'NAMES\nopening 0: door\n') + 'SCENES\n1 (optional) Ana opens the oak gate\n2 the thief opens opening 0\n', None, ()),
 ('admiring who did it', VAULT.replace('STATES\n', 'STATES\ncharacter admires opening\n') + 'QUESTIONS\nDoes Ana admire who opened the oak gate now?\n', None, 'could be about the person'),
 ('no one who knows who', VAULT + 'RULES\nThere must be no character that always knows who opened the oak gate.\n', None, "'no ... that knows who ...' can mean"),
 ('a room called the opening', 'KINDS\ncharacter: person\ndoor\nroom: place\nNAMES\nAna: character\nthe gate: door\nthe opening: room\nEVENTS\ncharacter opens door | noun opening\ncharacter enters room | noun entry\nSCENES\n1 Ana opens the gate\n2 Ana enters the opening\n3 Ana opens the gate\n4 Ana enters the opening\n', None, []),
 ('knowing that someone did it', VAULT + 'RULES\nAna must never know that anyone opened the oak gate.\n', None, "Say '... know any opening ...' or 'For every character X, ...'"),
 ('knowing that it was opened', VAULT + 'RULES\nAna must always know that the oak gate was opened.\n', None, 'knowing who did it, or only that it happened'),
 ('knowing that it was opened by someone named', VAULT + 'RULES\nAt the end of scene 2, Ana must know that the oak gate was opened by the thief.\nAt the end of scene 2, Ana must know that the oak gate was opened by the baker.\nSCENES\n1 the thief opens the oak gate\n2 Ana sees the opening\n', None, [('broken', 1)]),
 ('never knowing who, for each person', VAULT + 'RULES\nFor every character X, Ana must never know that X opened the oak gate.\nAna must never know any opening of the oak gate.\nFor every character X, the baker must never know that X opened the oak gate.\nFor every character X that opened the oak gate, Ana must know [that X opened the oak gate] at the end of scene 3.\nSCENES\n1 the thief opens the oak gate\n2 Ana sees the opening\n3 the baker opens the iron gate\n', None, [('broken', 1), ('contradiction', 1)]),
 ('nobody knows who', VAULT + 'QUESTIONS\nDoes nobody know who opened the oak gate now?\n', None, "'nobody knows who ...' can mean that nobody knows any of them"),
 ('a gate called the gate', VAULT.replace('door\n', 'door\ngate: door\n', 1).replace('NAMES\n', 'NAMES\nthe gate, the west gate: gate\n') + 'RULES\nFor every gate, Ana must know who opened the gate.\n', None, 'say when'),
 ('an opening that is still to come', VAULT + 'SCENES\n1 Ana opens the oak gate\n2 the thief sees the opening of the iron gate\n3 the baker opens the iron gate\n', None, 'nothing before this line is that opening'),
 ('nobody has opened it yet', VAULT + 'START\nAna knows the opening\n', None, 'say who or what by name'),
 ('a word list in which nobody can know it', 'KINDS\ncharacter: person\ndoor\nNAMES\nAna: character\nthe gate: door\nEVENTS\ncharacter opens door | noun opening\nSTATES\ncharacter knows door\nRULES\nAna must always know who opened the gate.\n', None, "Add a line such as 'character knows opening' under STATES"),
 # scenes that can be skipped
 ('a scene that is needed', VAULT + 'START\nthe oak gate is locked\nSCENES\n1 (optional) Ana unlocks the oak gate\n2 the thief opens the oak gate\n', None, ((((23,),), [('contradiction', 1)]),)),
 ('scenes that are skipped together', VAULT + 'START\nthe oak gate is locked\nSCENES\n1 (optional: the well) Ana unlocks the oak gate\n2 (Optional: The Well) the thief opens the oak gate\n', None, ()),
 ('either is enough', VAULT + 'START\nthe oak gate is locked\nSCENES\n1 (optional: the well) Ana unlocks the oak gate\n1 (optional: the attic) Ana unlocks the oak gate\n2 the oak gate is not locked\n', None, ((('the well', 'the attic'), [('contradiction', 2)]),)),
 ('a rule about scenes that are skipped', VAULT + 'RULES\nAna must open the oak gate before scene 3.\nThe thief must open the oak gate.\nSCENES\n1 (optional: the well) Ana opens the oak gate\n2 (optional: the attic) Ana opens the oak gate\n3 the baker opens the iron gate\n', None, ((('the well', 'the attic'), [('broken', None)]),)),
 ('what is seen has been skipped', VAULT + 'SCENES\n1 (optional: the well) Ana opens the oak gate\n2 the thief sees the opening\n3 (optional: the well) the baker sees the opening\n', None, ((('the well',), [('gap', 1)]),)),
 ('the first of what can be skipped', VAULT + 'SCENES\n1 (optional) Ana opens the oak gate\n2 Ana opens the iron gate\n3 the thief sees the first opening\n', None, "some of those can be left out, so 'the first opening' isn't always the same one"),
 ('a first one that cannot be skipped', VAULT + 'SCENES\n1 Ana opens the oak gate\n2 (optional) Ana opens the iron gate\n3 the thief opens the oak gate\n4 the baker sees the first opening\n5 the baker sees the last opening\n', None, ()),
 ('apart, with scenes skipped', VAULT + 'RULES\nEvery 2 openings of the same door must be at least 2 scenes apart.\nSCENES\n1 (optional) Ana opens the oak gate\n2 (optional) Ana opens the iron gate\n5 Ana opens the oak gate\n', None, ()),
 ('a line about an event', VAULT + 'SCENES\n1 the thief opens the oak gate\n2 (optional: the well) Ana sees the opening\n3 Ana knows the opening\n', None, ((('the well',), [('gap', 2)]),)),
 ('a line about an event that is skipped', VAULT + 'SCENES\n1 (optional: the well) the thief opens the oak gate\n3 the thief knows the opening\n', None, ((('the well',), [('gap', 1)]),)),
 ('an amount that is missing on one path', VAULT + 'AMOUNTS\nopening has noise in dB\nRULES\nThe noise of the first opening must be at most 3 dB.\nAna must open the oak gate.\nSCENES\n1 (optional: the well) Ana opens the oak gate with a noise of 3 dB\n2 the thief opens the iron gate\n', None, ((('the well',), [('gap', None), ('broken', None)]),)),
 ('a number as a name', VAULT + 'START\nthe oak gate is locked\nSCENES\n1 (optional: 24) Ana opens the iron gate\n2 (optional) Ana unlocks the oak gate\n3 the thief opens the oak gate\n', None, ((((24,),), [('contradiction', 2)]),)),
 ('a scene in which nothing happens', VAULT + 'RULES\nThe oak gate must be locked throughout scene 4.\nThe oak gate must be locked throughout scene 1.\nSCENES\n2 (optional: the well) Ana locks the oak gate\n6 Ana unlocks the oak gate\n', None, ((('the well',), [('gap', None)]),)),
 ('what is about a skipped scene goes with it', VAULT + 'RULES\nAna must open the oak gate.\nThe thief must see an opening.\nSCENES\n1 (optional: the well) Ana opens the oak gate\n2 the thief sees the opening\n3 (optional: the attic) Ana opens the oak gate\n', None, ((('the well',), [('gap', 1), ('broken', None)]), (('the well', 'the attic'), [('broken', None)]))),
 ('what hangs on what is skipped', VAULT.replace('STATES\n', 'character reports sighting | noun report\nSTATES\n') + 'SCENES\n1 (optional: the well) Ana opens the oak gate\n2 Ana sees the opening\n3 the thief reports the sighting\n', None, ((('the well',), [('gap', 1), ('gap', 2)]),)),
 ('a first one that hangs on what is skipped', VAULT.replace('STATES\n', 'character reports sighting | noun report\nSTATES\n') + 'SCENES\n1 (optional: the well) Ana opens the oak gate\n1 Ana locks the iron gate\n2 Ana sees the opening\n3 the baker sees the locking\n4 the thief reports the first sighting\n', None, "so 'the first sighting' isn't always the same one"),
 ('the same twice, both can be skipped', VAULT + 'SCENES\n1 (optional: the well) Ana opens the oak gate\n2 (optional: the attic) Ana opens the oak gate\n3 the thief sees the opening\n', None, 'Give this line the mark of the one you mean'),
 ('all of it in one optional part', VAULT + 'SCENES\n1 (optional: the well) Ana opens the oak gate\n2 (optional: the well) Ana opens the iron gate\n3 (optional: the well) the thief sees the last opening\n', None, ()),
 ('a mark that is not finished', VAULT + 'SCENES\n1 (optional:) Ana opens the oak gate\n', None, "write '(optional)' in front"),
 # knowing that something happened, but not who did it
 ('that someone opened it', RUMOUR + 'SCENES\n1 the thief opens the oak gate\n2 Ana discovers the opening\n3 the baker sees the opening\n4 the baker confuses the opening\n5 the thief forgets the opening\n', None, {
  'Who knew who opened the oak gate at the end of scene 2?': 'the thief', 'Who knew that someone opened the oak gate at the end of scene 2?': 'Ana, the thief', 'Who knew that the oak gate was opened at the end of scene 3?': 'Ana, the thief, the baker', 'Who knew that the thief opened the oak gate at the end of scene 3?': 'the thief, the baker',
  'Who knows who opened the oak gate now?': 'nobody', 'Who knows that someone opened the oak gate now?': 'Ana, the baker', 'Which openings does Ana know of now?': 'the opening in scene 1', 'Did anyone know that anyone opened the iron gate at the end of scene 5?': 'no'}),
 ('never know that anyone opened it', RUMOUR + 'RULES\nThe baker must never know that anyone opened the oak gate.\nAna must know that someone opened the oak gate at the end of scene 2.\nSCENES\n1 the thief opens the oak gate\n2 Ana discovers the opening\n3 the baker sees the opening\n', None, [('broken', 2)]),
 ('knowing it at the start', RUMOUR + 'START\nAna knows of every opening\nSCENES\n1 Ana opens the oak gate\n', None, 'nothing has happened yet at the start'),
 ('knowing of it, with a scene to skip', RUMOUR + 'RULES\nWhen Ana opens the iron gate, Ana must already know that someone opened the oak gate.\nSCENES\n1 the thief opens the oak gate\n2 (optional: the well) Ana discovers the opening\n3 (optional: the attic) Ana forgets the opening\n4 (optional) Ana sees the opening\n5 Ana opens the iron gate\n', None, ((((33,),), [('broken', 4)]),)),
 # amounts that change
 ('an amount that depends on another choice', BANK + 'START\nThe balance of every account is 6 euros.\nCHOICES\na or b\nc or d\nSCENES\n1 (if b) (if c) Ana moves the pot to the jar with a size of 7 euros\n2 (optional: x) (if d) Ana feeds the pot\n3 Ana moves the pot to the jar with a size of 7 euros\n', None, (((('if', 'a'), ('if', 'c')), [('contradiction', 2)]), ((('if', 'b'), ('if', 'c')), [('contradiction', 0), ('contradiction', 2)]), ((('if', 'd'), 'x'), [('contradiction', 2)]))),
 ('two at the same moment: who took too much', BANK, [{'fact': 'balance', 'of': 'the pot', 'is': 3}, {'fact': 'balance', 'of': 'the jar', 'is': 0}, {'event': 'move', 't': 1, 'by': 'Ana', 'of': 'the pot', 'to': 'the jar', 'size': 9}, {'event': 'feeding', 't': 1, 'by': 'Ana', 'of': 'the pot'}, {'event': 'feeding', 't': 2, 'by': 'Ana', 'of': 'the pot'}], [('contradiction', 2)]),
 ('a missing balance hides no other rule', BANK + 'RULES\nThere must be at least 1 feeding.\nCHOICES\na or b\nSCENES\n1 (if a) Ana moves the pot to the jar with a size of 3 euros\n2 (if b) Ana drains the pot\n', None, ((((), [('broken', None)])), ((('if', 'a'),), [('gap', None)]))),
 ('a line that hangs on one side of a choice', RUMOUR + 'CHOICES\na or b\nSCENES\n1 (if a) Ana opens the oak gate\n3 the baker sees the opening\n2 (if b) the thief opens the oak gate\n', None, (((('if', 'b'),), [('gap', 1)]),)),
 ('nobody knows what is still to come', RUMOUR.replace('STATES\n', 'character studies | noun study\n  starts the character knows of every opening\nSTATES\n') + 'SCENES\n1 the baker opens the iron gate\n2 Ana studies\n3 the thief opens the oak gate\n', None, {'Which openings did Ana know of at the end of scene 1?': 'none', 'Which openings did Ana know of at the end of scene 2?': 'the opening in scene 1', 'Which openings does Ana know of now?': 'the opening in scene 1'}),
 ('two needs, each from another scene that can be skipped', AWAKE + 'SCENES\n1 (optional: x) the baker wakes Ana\n2 the thief locks the oak gate\n3 (optional: y) the baker unlocks the oak gate\n4 Ana opens the oak gate\n', None, ((('y',), [('contradiction', 3)]), (('x',), [('gap', 3)]))),
 ('one need that is never met, and one that a skipped scene meets', AWAKE + 'SCENES\n2 the thief locks the oak gate\n3 (optional: y) the baker unlocks the oak gate\n4 Ana opens the oak gate\n', None, ((('y',), [('contradiction', 2)]),)),
 ('knowing what is still going on', CARE, [{'event': 'tending', 'id': 'a', 't': 1, 'end': 10, 'by': 'Ana', 'of': 'Bo'}, {'event': 'sighting', 't': 5, 'by': 'Ana', 'of': 'a'}, {'event': 'study', 't': 6, 'by': 'Bo'}, {'event': 'tending', 'id': 'b', 't': 12, 'end': 14, 'by': 'Ana', 'of': 'Bo'}], {'Which tendings does Ana know now?': 'a', 'Which tendings does Bo know now?': 'a'}),
 ('one rule goes wrong in too many ways to go through', VAULT + 'RULES\nThere must be exactly 2 openings.\nThere must be at least 1 opening.\nCHOICES\n' + ''.join('a%d or b%d\n' % (i, i) for i in range(5)) + 'SCENES\n' + ''.join('%d (if a%d) Ana opens the oak gate\n' % (i + 1, i) for i in range(5)), None, ('ends', ((None, [(None, 1)]),))),
 ('knowledge that comes when it is over', CARE + 'RULES\nWhen Ana sees a tending, Ana must then know the tending.\n', [{'event': 'tending', 'id': 'a', 't': 1, 'end': 10, 'by': 'Ana', 'of': 'Bo'}, {'event': 'sighting', 't': 5, 'by': 'Ana', 'of': 'a'}], [('gap', 1)]),
 ('every opening is every one so far', KNOWS + 'RULES\nWhen Ana opens the oak gate, Ana must then know every opening.\nSCENES\n1 the baker opens the iron gate\n1 Ana studies\n2 Ana opens the oak gate\n3 Ana boasts\n4 the thief opens the iron gate\n', None, []),
 ('... but not only those that Ana did', KNOWS + 'RULES\nWhen Ana opens the oak gate, Ana must then know every opening.\nSCENES\n1 the baker opens the iron gate\n2 Ana opens the oak gate\n3 Ana boasts\n', None, [('gap', 2), ('gap', 1)]),
 ('... and with scenes that can be skipped', KNOWS + 'SCENES\n1 the baker opens the iron gate\n2 (optional) Ana studies\n3 Ana boasts\n4 (optional) the thief opens the iron gate\n5 Ana knows every opening\n', None, ((((KNOWS.count('\n') + 3,),), [('gap', 2), ('gap', 4)]),)),
 ('an opening that a rule names outright, before it happens', KNOWS + 'RULES\nFor every opening after scene 2, Ana must know the opening at the end of scene 1.\nSCENES\n1 Ana studies\n3 the baker opens the iron gate\n', None, [('gap', 1)]),
 ('who knows any event knows of an opening', KNOWS.replace('character knows opening or locking | past knew | participle known\n', 'character knows event\ncharacter knows of opening\n') + 'SCENES\n1 the baker opens the iron gate\n2 Ana studies\n', None, {'Which openings does Ana know of now?': 'the opening in scene 1'}),
 ('a size that is missing, and could be less than nothing', OWED + 'START\nThe balance of the pot is 5 euros.\nThe balance of the jar is 0 euros.\nCHOICES\na or b\nSCENES\n1 (if a) Ana moves the pot to the jar\n', None, (((('if', 'a'),), [('gap', None), ('gap', None)]),)),
 ('a time that is about the door, not the opening', KNOWS + 'RULES\nAna must know every opening of a door that was locked throughout scene 2 at the end of scene 1.\nSCENES\n1 the thief locks the oak gate\n2 Ana studies\n3 the baker opens the oak gate\n', None, [('contradiction', 2)]),
 ('knows any deed, but knows of openings only', 'KINDS\ncharacter: person\ndeed: event\nopening: deed\nlocking: deed\nNAMES\nAna: character\nEVENTS\ncharacter studies | noun study\n  starts the character knows every deed\nSTATES\ncharacter knows deed\ncharacter knows of opening\n', [{'event': 'opening', 't': 1, 'id': 'a'}, {'event': 'locking', 't': 2, 'id': 'b'}, {'event': 'study', 't': 3, 'by': 'Ana'}], {'Which deeds does Ana know of now?': 'a', 'Which deeds does Ana know now?': 'a, b'}),
 ('who knows it knows of it', RUMOUR.replace('character knows of opening\n', 'cook knows of opening\n').replace('KINDS\n', 'KINDS\n').replace('character: person\n', 'character: person\ncook: character\n').replace('NAMES\n', 'NAMES\nBo: cook\n'), [], "write 'character knows of opening' under STATES as well"),
 ('what was paid back is not to blame', OWED + 'START\nThe balance of the pot is 5 euros.\nThe balance of the jar is 0 euros.\n', [{'event': 'move', 't': 3, 'by': 'Ana', 'of': 'the pot', 'to': 'the jar', 'size': 9}, {'event': 'move', 't': 3, 'by': 'Ana', 'of': 'the pot', 'to': 'the jar', 'size': -1}], [('contradiction', 0)]),
 ('less than nothing comes in', OWED + 'START\nThe balance of the pot is 5 euros.\nSCENES\n1 Ana moves the pot to the jar with a size of -1 euro\n', None, 'the jar has no balance'),
 ('a missing balance hides nothing that comes later', BANK + 'CHOICES\na or b\nSCENES\n1 (if a) Ana moves the pot to the jar with a size of 3 euros\n2 Ana drains the pot\n3 Ana moves the pot to the jar with a size of 3 euros\n', None, (((), [('contradiction', 2)]), ((('if', 'a'),), [('gap', None)]))),
 ('too many picks to go through each', BANK + 'START\nThe balance of the pot is 1 euro.\nRULES\nThe balance of the pot must be at least 100 euros now.\nCHOICES\n' + ''.join('a%d or b%d\n' % (i, i) for i in range(7)) + 'SCENES\n' + ''.join('%d (if a%d) Ana feeds the pot\n' % (i + 1, i) for i in range(7)), None, ('ends', (((), [('broken', 6, 1, None, "rule 1 is broken: The balance of the pot must be at least 100 euros now. (the balance of the pot is 36 euros), if for example 'a0', 'a1', 'a2', 'a3', 'a4', 'a5', 'a6' are picked")]),))),
 ('something of two kinds has what one of them has', BANK.replace('Ana, Bo: client', 'Bo: client\nAna: client, account').replace('  sets the balance of the account to 0', '  sets the balance of Ana to 0') + 'SCENES\n1 Bo drains the pot\n', None, {'What is the balance of Ana now?': '0 euros'}),
 ('a role that the word list lacks', VAULT + 'SCENES\n1 Ana opens the oak gate with the iron gate\n', None, "doesn't give 'open' a 'with ...'"),
 ('a balance', BANK + 'START\nThe balance of the pot is 10 euros.\nThe jar has a balance of 2 euros.\nThe worth of the pay is 7 euros.\nSCENES\n1 Ana moves the pot to the jar with a size of 8 euros\n2 Bo feeds the pot\n3 Bo drains the jar\n5 Ana banks the pay in the jar\n6 Bo moves the jar to the jar with a size of 3 euros\n7 Ana halts\n', None, {
  'What was the balance of the pot at the end of scene 1?': '2 euros', 'What was the balance of the jar at the end of scene 1?': '10 euros', 'What was the balance of the pot at the end of scene 2?': '7 euros', 'What was the balance of the jar at the end of scene 4?': '0 euros', 'What was the total balance of all accounts at the end of scene 6?': '14 euros',
  'What is the average balance of all accounts now?': '1 euro', 'Which account was richer than the pot at the end of scene 1?': 'the jar', 'How long was the jar poorer than the pot?': 'from the start until scene 1, from scene 3 until scene 5', 'Was the balance of the jar always at least 1 euro?': 'no', 'Was the balance of the jar 0 euros at the end of scene 3?': 'yes',
  'Was the pot at least 5 euros richer than the jar at the end of scene 3?': 'yes', 'Was the pot more than 7 euros richer than the jar at the end of scene 3?': 'no', 'How many accounts had a balance of exactly 7 euros at the end of scene 5?': '2'}),
 ('more than there is', BANK + 'START\nThe balance of every account is 3 euros.\nSCENES\n1 Ana moves the pot to the jar with a size of 3 euros\n2 Ana moves the pot to the jar with a size of 1 euro\n3 Ana feeds the pot\n', None, [('contradiction', 1)]),
 ('more than there is, with "can be negative"', BANK.replace('less poorer', 'less poorer | can be negative') + 'START\nThe balance of every account is 3 euros.\nRULES\nThe pot must always have a balance of at least 0 euros.\nSCENES\n1 Ana moves the pot to the jar with a size of 3 euros\n2 Ana moves the pot to the jar with a size of 1 euro\n3 Ana feeds the pot\n', None, [('broken', 1)]),
 ('a balance that nobody gave', BANK + 'SCENES\n1 Ana moves the pot to the jar with a size of 3 euros\n', None, 'the pot has no balance, and a rule or a question needs it'),
 ('a balance that is set needs no start', BANK + 'RULES\nThe balance of the pot must be 5 euros at the end of scene 2.\nSCENES\n1 Ana drains the pot\n2 Ana feeds the pot\n3 Ana feeds the jar\n', None, []),
 ('a size that nobody gave', BANK + 'START\nThe balance of every account is 3 euros.\nSCENES\n1 Ana moves the pot to the jar\n', None, 'the move in scene 1 has no size'),
 ('a balance in a log', BANK, [{'fact': 'balance', 'of': 'the pot', 'is': 5}, {'fact': 'balance', 'of': 'the jar', 'is': 0}, {'thing': 'a1', 'kind': 'account', 'balance': 1}, {'event': 'move', 't': 5, 'by': 'Ana', 'of': 'the pot', 'to': 'a1', 'size': 1.5}, {'event': 'drain', 't': 9, 'by': 'Ana', 'of': 'the pot'}], {'What is the balance of the pot now?': '0 euros', 'What was the balance of the pot at the end of 1970-01-01?': None, 'Which account has a balance of 2.5 euros now?': 'a1', 'How long was the pot richer than the a1?': None, 'How long was the balance of the pot more than 1 euro?': 'at least 4 ms'}),
 ('what takes too much is known only with a scene skipped', BANK + 'START\nThe balance of every account is 0 euros.\nSCENES\n1 (optional) Ana feeds the pot\n2 (optional: the well) Ana feeds the pot\n3 Ana moves the pot to the jar with a size of 5 euros\n', None, ((((28,), 'the well'), [('contradiction', 2)]),)),
 ('an amount that is set to another', BANK.replace('the balance of every account to 1 euro', 'the balance of the pot to the balance of the jar'), None, 'the balance can change itself'),
 ('set and raised', BANK.replace('  sets the balance of the account to 0 euros', '  sets the balance of the account to 0 euros\n  raises the balance of the pot by 1 euro'), None, 'has to be the only change'),
 ('raised to', BANK.replace('by 5 euros', 'to 5 euros'), None, "say 'raises the balance of ... by ...'"),
 ('raised by nothing', BANK.replace('by 5 euros', 'by 0 euros'), None, 'a number above 0'),
 ('set below 0', BANK.replace('to 0 euros', 'to -1 euros'), None, "'balance' is never below 0"),
 ('raised in another unit', BANK.replace('by 5 euros', 'by 5 cm').replace('AMOUNTS\n', 'AMOUNTS\nclient has height in cm\n'), None, "the word list gives 'balance' in euros"),
 ('raised without a unit', BANK.replace('by 5 euros', 'by 5'), None, "the word list gives 'balance' in euros"),
 ('raised by something else', BANK.replace('wage has worth in euros', 'wage has worth in g'), None, "aren't measured in the same unit"),
 ('raises something without a balance', BANK.replace('raises the balance of the account by 5 euros', 'raises the balance of the client by 5 euros'), None, "doesn't give a client a balance"),
 ('raises something that is no amount', BANK.replace('raises the balance of the account by 5 euros', 'raises the account by 5 euros'), None, "write it as 'raises the balance of the account by 5 euros'"),
 ('changes the amount of an event', BANK.replace('raises the balance of the account by 5 euros', 'raises the size of the move by 5 euros'), None, 'the size of an event never changes'),
 ('a balance in a scene', BANK + 'SCENES\n1 The balance of the pot is 5 euros\n', None, 'An event can change it'),
 ('what happens on every path counts too', BANK + 'START\nThe balance of the pot is 1 euro.\nCHOICES\na or b\nSCENES\n1 Ana feeds the pot\n2 (if a) Ana feeds the pot\n3 Ana moves the pot to the jar with a size of 9 euros\n', None, (((('if', 'b'),), [('contradiction', 2)]),)),
 ('a choice brings two openings too close', VAULT + 'RULES\nEvery 2 openings of the same door must be at least 3 scenes apart.\nCHOICES\na or b\nSCENES\n1 Ana opens the oak gate\n3 (if b) the thief opens the oak gate\n5 (if a) the thief opens the oak gate\n', None, (((('if', 'b'),), [('broken', 1)]),)),
 ('it needs what it ends', VAULT.replace('  ends the door is locked\n', '  needs the door is locked\n  ends the door is locked\n') + 'START\nthe oak gate is locked\nthe iron gate is locked\nCHOICES\na or b\nSCENES\n1 (if a) Ana unlocks the oak gate\n2 (if b) Ana unlocks the iron gate\n3 Ana unlocks the oak gate\n', None, (((('if', 'a'),), [('contradiction', 2)]),)),
 ('a line before the first section', 'Ana sleeps\n' + VAULT, None, 'line 1: start with a section such as KINDS'),
 ('weeks have seven days', VAULT + 'RULES\nEvery 2 openings of the same door must be at least 1 week apart.\nDAYS\n1 Ana opens the oak gate\n8 Ana opens the oak gate\n14 Ana opens the oak gate\n', None, [('broken', 2)]),
 ('brackets in a choice', VAULT + 'CHOICES\nthe roof (or so) or the cellar\nSCENES\n1 (if the cellar) Ana opens the oak gate\n', None, "write what can be picked as"),
 ('the first of what can be skipped', VAULT + 'SCENES\n1 (optional) Ana opens the oak gate\n2 the thief opens the oak gate\n3 the baker sees the first opening\n', None, "some of those can be left out, so 'the first opening' isn't always the same one"),
 ('one on each side, and no more', VAULT + 'CHOICES\na or b\nSCENES\n1 (if a) Ana opens the oak gate\n1 (if b) the thief opens the oak gate\n3 the baker sees the opening\n', None, 'write this line once for each'),
 ('no door in particular at the start', VAULT + 'START\nany door is locked\n', None, "'any' here can mean some or every"),
 ('no door is locked', VAULT + 'START\nthe iron gate is locked\nSCENES\n1 Ana locks the oak gate\n1 Ana unlocks the iron gate\n2 no door is locked\n', None, [('contradiction', 2)]),
 ('an amount of nothing in particular', BANK + 'START\nNo account has a balance of 3 euros.\n', None, "say 'every', or give a name"),
 ('something at the very end of a night, or at its very start', VAULT + 'KINDS\nnight: lasting event\nRULES\nThe oak gate must be locked at the end of every night.\nThe iron gate must be locked at the start of every night.\n',
    [{'event': 'night', 't': 0, 'end': 10}, {'event': 'locking', 't': 0, 'by': 'Ana', 'of': 'the iron gate'}, {'event': 'locking', 't': 10, 'by': 'Ana', 'of': 'the oak gate'}], [('gap', 0)]),
 ('an amount that nobody gave, in a story', BANK + 'RULES\nThe balance of the pot must be at least 1 euro now.\nSCENES\n1 Ana halts\n2 Ana drains the jar\n', None, []),
 ('... of a name', BANK + 'RULES\nThe balance of the pot must be at least 1 euro now.\nSCENES\n1 Ana drains the jar\n', None, "Say it under START: 'the balance of the pot is"),
 ('... of what happens in a scene', BANK + 'RULES\nEvery move must have a size of at least 1 euro.\nSCENES\n1 Ana moves the pot to the jar\n', None, "Say it in the scene: '... with a size of"),
 ('... of what happens in a log', BANK + 'RULES\nEvery move must have a size of at least 1 euro.\n', [{'event': 'move', 't': 1, 'by': 'Ana', 'of': 'the pot', 'to': 'the jar'}], 'on its line in the log'),
 ('a size twice', BANK + 'SCENES\n1 Ana moves the pot to the jar with a size of 3 euros with a size of 4 euros\n', None, 'this gives the size twice'),
 ('a size that it does not have', BANK + 'SCENES\n1 Ana feeds the pot with a size of 3 euros\n', None, "the word list doesn't give a feeding a size"),
 ('empty lines in a log', VAULT, ['', '  ', '{"event": "opening", "id": "o", "t": 1, "by": "Ana", "of": "the oak gate"}'], []),
 ('an amount that a thing does not have', BANK, [{'thing': 'Cy', 'kind': 'client', 'balance': 3}], "the word list doesn't give a client a balance"),
 ('a choice', VAULT + 'START\nthe oak gate is locked\nCHOICES\nthe roof, the cellar, or the front door\nSCENES\n2 (if the roof) Ana unlocks the oak gate\n3 (if The  Cellar) Ana opens the iron gate\n1 (if the cellar) Ana sees the opening\n4 the thief opens the oak gate\n', None, 'line 27: scene 3 comes after scene 1'),
 ('each side counts on its own', VAULT + 'START\nthe oak gate is locked\nCHOICES\nthe roof, the cellar, or the front door\nSCENES\n2 (if the roof) Ana unlocks the oak gate\n1 (if The  Cellar) Ana opens the iron gate\n1 (if the cellar) the thief sees the opening\n4 the thief opens the oak gate\n', None, (((('if', 'the cellar', 'the front door'),), [('contradiction', 3)]),)),
 ('wrong whatever is picked', VAULT + 'START\nthe oak gate is locked\nCHOICES\nthe roof or the cellar\nSCENES\n2 (if the roof) Ana opens the iron gate\n4 the thief opens the oak gate\n', None, (((), [('contradiction', 1)]),)),
 ('a choice and a scene to skip', VAULT + 'START\nthe oak gate is locked\nCHOICES\nthe roof or the cellar\nSCENES\n2 (if the roof) (optional: the well) Ana unlocks the oak gate\n2 (optional) (if the cellar) Ana unlocks the oak gate\n4 the thief opens the oak gate\n', None, (((('if', 'the roof'), 'the well'), [('contradiction', 2)]), ((('if', 'the cellar'), (26,)), [('contradiction', 2)]))),
 ('two choices', VAULT + 'START\nthe oak gate is locked\nCHOICES\nthe roof or the cellar\nthe rope or the ladder\nSCENES\n2 (if the roof) (if the rope) Ana unlocks the oak gate\n2 (if the cellar) Ana unlocks the oak gate\n4 the thief opens the oak gate\n', None, (((('if', 'the roof'), ('if', 'the ladder')), [('contradiction', 2)]),)),
 ('answers for each side', VAULT + 'CHOICES\nthe roof, the cellar or the front door\nthe rope or the ladder\nSCENES\n2 (if the roof) Ana opens the oak gate\n2 (if the front door) Ana opens the oak gate\n3 (if the rope) Ana opens the iron gate\n', None, ('answers', {'Who opened the oak gate?': [((('if', 'the roof', 'the front door'),), 'Ana'), ((('if', 'the cellar'),), 'nobody')], 'Who opened the iron gate?': [((('if', 'the rope'),), 'Ana'), ((('if', 'the ladder'),), 'nobody')], 'Who locked the oak gate?': [((), 'nobody')]})),
 ('answers that take both choices', VAULT + 'CHOICES\nthe roof or the cellar\nthe rope or the ladder\nSCENES\n2 (if the roof) (if the rope) Ana opens the oak gate\n', None, ('answers', {'Who opened the oak gate?': [((('if', 'the roof'), ('if', 'the rope')), 'Ana'), ((('if', 'the roof'), ('if', 'the ladder')), 'nobody'), ((('if', 'the cellar'), ('if', 'the rope')), 'nobody'), ((('if', 'the cellar'), ('if', 'the ladder')), 'nobody')]})),
 ('the opening on this side', VAULT + 'CHOICES\nthe roof or the cellar\nSCENES\n1 (if the roof) Ana opens the oak gate\n1 (if the cellar) the thief opens the oak gate\n2 (if the roof) the baker sees the opening\n2 (if the cellar) the baker sees the first opening\n', None, ()),
 ('the opening on another side', VAULT + 'CHOICES\nthe roof or the cellar\nSCENES\n1 (if the roof) Ana opens the oak gate\n2 (if the cellar) the baker sees the opening\n', None, 'an opening before this line is only there if something else is picked'),
 ('the opening on either side', VAULT + 'CHOICES\nthe roof or the cellar\nSCENES\n1 (if the roof) Ana opens the oak gate\n1 (if the cellar) the thief opens the oak gate\n2 the baker sees the opening\n', None, 'write this line once for each'),
 ('about one side only', VAULT + 'CHOICES\nthe roof, the cellar or the front door\nthe rope or the ladder\nSCENES\n1 (if the roof) Ana opens the oak gate\n2 (if the rope) the baker sees the opening\n', None, (((('if', 'the cellar', 'the front door'), ('if', 'the rope')), [('gap', 1)]),)),
 ('an amount on one side', VAULT + 'AMOUNTS\nopening has noise in dB\nRULES\nThe noise of the first opening must be at most 3 dB.\nCHOICES\nthe roof, the cellar or the front door\nSCENES\n1 (if the cellar) Ana opens the oak gate with a noise of 5 dB\n1 (if the roof) Ana opens the oak gate with a noise of 2 dB\n', None, (((('if', 'the cellar'),), [('broken', 0)]),)),
 ('both sides at once', VAULT + 'CHOICES\nthe roof or the cellar\nSCENES\n1 (if the roof) (if the cellar) Ana opens the oak gate\n', None, 'nobody would ever see this'),
 ('a side that is not there', VAULT + 'CHOICES\nthe roof or the cellar\nSCENES\n1 (if the rope) Ana opens the oak gate\n', None, "nothing under CHOICES is called 'the rope'"),
 ('a choice that is never used', VAULT + 'CHOICES\nthe roof or the cellar\nSCENES\n1 Ana opens the oak gate\n', None, "no scene says '(if the roof)'"),
 ('a choice of one', VAULT + 'CHOICES\nthe roof\nSCENES\n1 (if the roof) Ana opens the oak gate\n', None, 'write what can be picked as'),
 ('the same side twice', VAULT + 'CHOICES\nthe roof or the cellar\nthe rope or The roof\nSCENES\n1 (if the roof) Ana opens the oak gate\n', None, "'The roof' is there twice"),
 ('a side that is skipped', VAULT + 'CHOICES\nthe roof or the cellar\nSCENES\n1 (optional: the roof) Ana opens the oak gate\n', None, "Say '(if the roof)'"),
 ('questions are about the whole story', VAULT + 'SCENES\n1 (optional) Ana opens the oak gate\n', None, {'Who opened the oak gate?': 'Ana'}),
 ('the same guard, where an opening of another kind can be by anyone', 'KINDS\ncharacter\nguard: character\nopening: event; by (guard)\npublic opening: opening; by (character)\nunlocking: event; by (guard)\npublic unlocking: unlocking; by (character)\nNAMES\nthe thief: character\nRULES\nEvery 2 openings by the same guard must be at least 2 ms apart.\nEvery opening must come after an unlocking by the same guard.\n', [{'event': 'public unlocking', 't': 0, 'by': 'the thief'}, {'event': 'public opening', 't': 1, 'by': 'the thief'}, {'event': 'public opening', 't': 1, 'by': 'the thief'}], [('broken', 1), ('broken', 2)]),
# ---- what has happened by then, and "or" between two rules. Lines of a story count from 0
 ('or: one of the two is enough', VAULT + 'RULES\nAna must open the oak gate, or the thief must open the iron gate.\nAna must lock the iron gate, or the thief must not open the iron gate.\nEvery door must be locked now, or Ana must open a door.\nSCENES\n1 the thief opens the iron gate\n', None, [('broken', 0), ('broken', 0)]),
 ('has: only what came before', VAULT + 'RULES\nNo character may open any door that the thief has opened.\nIf Ana has opened the oak gate, the thief must not open any door.\nAna must not lock any door unless the baker has opened the door.\nSCENES\n1 the baker opens the oak gate\n2 Ana locks the oak gate\n3 Ana locks the iron gate\n4 Ana unlocks the iron gate\n5 the thief opens the iron gate\n6 Ana unlocks the oak gate\n7 Ana opens the oak gate\n8 Ana opens the iron gate\n9 the thief opens the oak gate\n', None, [('broken', 7), ('broken', 8), ('broken', 2)]),
 ('has: at a moment', VAULT + 'RULES\nWhen the thief opens a door, Ana must already have opened the door.\nEvery door that Ana has opened must be locked now.\nIf Ana has opened the oak gate, the iron gate must not be locked.\nAt the end of scene 2, if Ana has opened the iron gate, the iron gate must be locked.\nSCENES\n1 Ana opens the iron gate\n2 the thief opens the iron gate\n3 the thief opens the oak gate\n4 Ana locks the iron gate\n5 Ana opens the oak gate\n', None, [('broken', 2), ('gap', 4), ('contradiction', 4), ('gap', 1)]),
 ('has: questions', VAULT + 'SCENES\n1 Ana opens the iron gate\n2 Ana opens the iron gate\n3 the thief opens the oak gate\n', None, {'Which doors has Ana opened?': 'the iron gate', 'How many doors have been opened?': '2', 'Has the thief opened the oak gate?': 'yes', 'Had the thief opened the oak gate at the end of scene 2?': 'no', 'Has Ana opened the iron gate at least 2 times?': 'yes', 'Who has not opened any door?': 'the baker', 'Which doors had Ana opened at the end of scene 0?': 'none'}),
 ('has: an action that lasts counts once it is over', CARE + 'RULES\nIf Ana has tended Bo, Bo must not tend Ana.\nSCENES\n1 Ana tends Bo\n2 Bo tends Ana\n', None, [('broken', 1)]),
# ---- multiples, sums and what an amount was earlier
 ('sums of two accounts', BANK + 'START\nThe balance of the pot is 10 euros.\nThe jar has a balance of 4 euros.\nRULES\nThe balance of the pot and the balance of the jar must together always be exactly 14 euros.\nThe balance of the pot must always be at least twice the balance of the jar.\nAt the end of scene 2, the balance of the pot minus the balance of the jar must be at most 3 euros.\nSCENES\n1 Ana moves the pot to the jar with a size of 1 euro\n2 Ana moves the pot to the jar with a size of 1 euro\n', None, [('broken', 0)]),
 ('what it was before', BANK + 'START\nThe balance of the pot is 10 euros.\nThe jar has a balance of 4 euros.\nRULES\nThe size of every move must be at most half the balance of the pot just before the move.\nThe balance of the jar must be larger now than it was at the end of scene 2.\nThe balance of the pot must be at most 50% of the balance of the pot at the start of scene 1 now.\nSCENES\n1 Ana moves the pot to the jar with a size of 5 euros\n2 Ana moves the pot to the jar with a size of 3 euros\n3 Ana moves the jar to the pot with a size of 1 euro\n', None, [('broken', 1), ('broken', 2)]),
 ('how much more', BANK + 'START\nThe balance of the pot is 10 euros.\nThe jar has a balance of 4 euros.\nSCENES\n1 Ana moves the pot to the jar with a size of 5 euros\n2 Ana moves the jar to the pot with a size of 2 euros\n3 Bo drains the jar\n', None, {'How much larger was the balance of the pot than the balance of the jar at the end of scene 2?': 'not at all: they are the same', 'How much larger is the balance of the pot than the balance of the jar now?': '7 euros', 'How much poorer is the pot than the jar now?': 'not at all: 7 euros the other way round', 'How much poorer was the pot at the end of scene 1 than at the end of scene 0?': '5 euros', 'How much richer was the pot at the end of scene 1 than at the end of scene 2?': 'not at all: 2 euros the other way round', 'What was the balance of the pot plus the balance of the jar at the end of scene 1?': '14 euros', 'What is half the balance of the pot now?': '3.5 euros'}),
 ('the tallest', CLUB + 'START\nthe baker has a height of 170 cm\nthe thief has a height of 190 cm\nRULES\nThe tallest character must be awake now.\nThe baker must be the shortest character.\nThe tallest character must be the baker.\n', None, [('gap', None), ('broken', None)]),
 ('the richest', BANK + 'START\nThe balance of the pot is 10 euros.\nThe jar has a balance of 4 euros.\nRULES\nThe pot must always be the richest account.\nAt the end of scene 2, the poorest account must have a balance of at least 7 euros.\nSCENES\n1 Ana moves the pot to the jar with a size of 3 euros\n2 Bo feeds the jar\n3 Ana moves the jar to the pot with a size of 2 euros\n', None, {'Which account is the richest now?': 'the jar', 'Which account was the richest at the end of scene 0?': 'the pot', 'What is the balance of the poorest account now?': '9 euros', 'What was the size of the first move?': '3 euros'}),
 ('more than someone else', VAULT + 'RULES\nAna must open more doors than the thief.\nAna must not lock more doors than the baker.\nThe number of openings must be at most 3.\nAt the end of scene 2, the number of doors that Ana has opened must be at least 1.\nThe character that opened the most doors must not lock any door.\nSCENES\n1 the thief opens the oak gate\n2 the thief opens the oak gate\n3 Ana opens the oak gate\n4 Ana opens the iron gate\n5 Ana locks the iron gate\n', None, [('broken', None), ('broken', None), ('broken', 1), ('broken', 4)]),
 ('who did the most', VAULT + 'SCENES\n1 the thief opens the oak gate\n2 the thief opens the oak gate\n3 Ana opens the iron gate\n', None, {'Who opened the most doors?': 'Ana, the thief', 'Who locked the most doors?': 'nobody', 'Who knows the most openings now?': 'the thief', 'Who knew the most openings at the end of scene 1?': 'the thief', 'How many doors did each character open?': '1 (Ana), 1 (the thief), 0 (the baker)', 'How many characters opened each door?': '1 (the oak gate), 1 (the iron gate)', 'What is the number of openings by the thief?': '2', 'Did Ana open more doors than the thief?': 'no', 'Did Ana open more doors than the baker?': 'yes'}),
# ---- how long something was so within a period: lit from 1000 to 4000, from 6000 to 7000 and from 9000 on
*[('how long within a night', SHOP + 'KINDS\nnight: lasting event\nNAMES\nthe red lamp: lamp\nRULES\n%s\n' % rules, [{'event': 'night', 't': 0, 'end': 10000}, {'event': 'night', 't': 20000, 'end': 22000}] + [{'event': e, 't': t - 100, 'end': t, 'by': 'ann', 'of': 'the red lamp'} for e, t in [('lighting', 1000), ('darkening', 4000), ('lighting', 6000), ('darkening', 7000), ('lighting', 9000)]], want) for rules, want in [
 ('The red lamp must be lit for at least 5 s in total during the first night.\nThe red lamp must be lit for at most 5 s in total during the first night.\nThe red lamp must be lit for exactly 3 s without a break during the first night.\nThe red lamp must be lit for exactly 2 s in total during the last night.\nNo lamp may be lit for more than 4 s in total during the 7 s after the start of the first night.', []),
 ('The red lamp must be lit for more than 5 s in total during the first night.\nThe red lamp must be lit for at least 4 s without a break during the first night.\nThe red lamp must be lit for at least 3 s in total during every night.\nThe red lamp must be lit for 4 s in total during every night.', "say 'at least', 'at most' or 'exactly'"),
 ('The red lamp must be lit for more than 5 s in total during the first night.\nThe red lamp must be lit for at least 4 s without a break during the first night.\nThe red lamp must be lit for at least 3 s in total during every night.\nNo lamp may be lit for more than 2 s in total during any night.', [('broken', 0), ('broken', 0), ('broken', 1), ('broken', 0)]),
 ('The red lamp must be lit now.', {'How long was the red lamp lit during the first night?': '5 s', 'How long was the red lamp lit during the last night?': '2 s', 'Was the red lamp lit for more than 3 s without a break during the first night?': 'no'})]],
# ---- knowing what is so
*[('knowing what is so', VAULT.replace('STATES\n', 'STATES\ncharacter knows that\n').replace('EVENTS\n', 'EVENTS\ncharacter checks door | noun check\n  starts the character knows that the door is locked\n') + more, None, want) for more, want in [
 ('START\nthe oak gate is locked\nRULES\nAt the end of scene 1, Ana must know that the oak gate is locked.\nAt the end of scene 2, Ana must know that the oak gate is locked.\nAt the end of scene 3, Ana must know that the oak gate is locked.\nAt the end of scene 4, Ana must know that the oak gate is locked.\nAt the end of scene 5, Ana must know that the oak gate is locked.\nSCENES\n1 Ana checks the oak gate\n2 Ana unlocks the oak gate\n3 the thief locks the oak gate\n4 Ana checks the oak gate\n5 Ana checks the iron gate\n', [('contradiction', 1), ('contradiction', 2)]),
 ('START\nthe oak gate is locked\nSCENES\n1 Ana checks the oak gate\n1 Ana knows that the oak gate is locked\n1 the baker checks the iron gate\n1 the baker knows that the iron gate is locked\n2 Ana unlocks the oak gate\n2 Ana does not know that the oak gate is locked\n3 the thief locks the oak gate\n3 Ana knows that the oak gate is locked\n', [('gap', 3), ('contradiction', 7)]),
 ('START\nAna knows that the oak gate is locked\nSCENES\n1 Ana checks the oak gate\n', "START says that Ana knows that the oak gate is locked, but not that it is so"),
 ('START\nAna knows that the oak gate is not locked\nAna knows that the baker knows that the oak gate is not locked\nthe baker knows that the oak gate is not locked\nQUESTIONS\nWho knew that the oak gate was not locked at the end of scene 1?\nSCENES\n1 the thief opens the iron gate\n2 the thief locks the oak gate\n3 the thief unlocks the oak gate\n', {'Who knew that the oak gate was not locked at the end of scene 1?': 'Ana, the baker', 'Who knew that the oak gate was not locked at the end of scene 2?': 'nobody', 'Who knows that the oak gate is not locked now?': 'nobody', 'Did Ana know that the baker knew that the oak gate was not locked at the end of scene 1?': None, 'Who knew that the baker knows that the oak gate is not locked at the end of scene 1?': 'Ana', 'Who knows that the baker knows that the oak gate is not locked now?': 'nobody'})]],
# ---- clocks in Berlin: Friday 27 March 2026 at 9:00, at 17:00 and just after, Saturday at 0:00, and Monday at 8:59 and 9:00, when the clocks have gone forward
*[('clocks', VAULT + 'KINDS\nnight: lasting event\nZONE\n%s\n%s' % (zone, more), [{'event': 'opening', 'id': 'o%d' % i, 't': t, 'by': 'Ana', 'of': 'the oak gate'} for i, t in enumerate([1774598400000, 1774627200000, 1774627200001, 1774652400000, 1774853940000, 1774854000000])] + [{'event': 'night', 'id': 'n1', 't': 1774645200000, 'end': 1774674000000}, {'event': 'night', 'id': 'n2', 't': 1774904400000, 'end': 1774933200000}], want) for zone, more, want in [
 ('Europe/Berlin', '', {'Which openings happened on a Friday?': 'o0, o1, o2', 'Which openings happened on a weekday?': 'o0, o1, o2, o4, o5', 'Which openings happened between 9:00 and 17:00?': 'o0, o1, o5', 'Which openings happened between 17:00 and 24:00?': 'o1, o2, o3', 'Which openings happened between 17:00:01 and 9:00?': 'o0, o3, o4, o5', 'Which openings happened on a Sunday?': 'none', 'Which openings happened on 2026-03-27?': 'o0, o1, o2', 'Which openings happened after 2026-03-30T08:59?': 'o5', 'Which nights started on a Friday?': 'n1', 'Which nights ended on a Saturday?': 'n1'}),
 ('UTC', '', {'Which openings happened on a Friday?': 'o0, o1, o2, o3', 'Which openings happened between 9:00 and 17:00?': 'o1, o2', 'Which openings happened on 2026-03-27?': 'o0, o1, o2, o3'}), ('+01:00', '', {'Which openings happened between 9:00 and 17:00?': 'o0, o1', 'Which openings happened between 8:00 and 8:30?': 'o5'}), ('Berlin', '', 'is not a time zone'), ('UTC\n+01:00', '', 'one time zone is enough'),
 ('Europe/Berlin', 'RULES\nEvery night must happen between 22:00 and 6:00.\nNo opening may happen on a Friday.\nEvery opening must happen on a weekday.\nThe oak gate must always be locked on a Sunday.\nEvery night must start on a weekday.\n', [('broken', 7), ('broken', 0), ('broken', 1), ('broken', 2), ('broken', 3), ('gap', 6)])]],
 ('a whole day, and up to the end of the log', VAULT + 'ZONE\nEurope/Berlin\nSTART\nthe oak gate is locked\nRULES\nThe oak gate must be locked for at least 24 h in total on 2026-01-30.\n', [{'event': 'opening', 'id': 'a', 't': 1769684400000, 'by': 'Ana', 'of': 'the iron gate'}, {'event': 'opening', 'id': 'b', 't': 1769770800000, 'by': 'Ana', 'of': 'the iron gate'}, {'event': 'opening', 'id': 'c', 't': 1769943600000, 'by': 'Ana', 'of': 'the iron gate'}], []),
 ('how long, up to the end of the log', VAULT + 'ZONE\nEurope/Berlin\nSTART\nthe oak gate is locked\n', [{'event': 'opening', 'id': 'a', 't': 1769684400000, 'by': 'Ana', 'of': 'the iron gate'}, {'event': 'opening', 'id': 'b', 't': 1769770800000, 'by': 'Ana', 'of': 'the iron gate'}, {'event': 'opening', 'id': 'c', 't': 1769943600000, 'by': 'Ana', 'of': 'the iron gate'}], {'How long was the oak gate locked on 2026-02-10?': '0 ms', 'How long was the oak gate locked on 2026-01-30?': '1 day', 'How long was the oak gate locked during the 10 h after the last opening?': '0 ms'}),
 ('when the clocks change', VAULT + 'ZONE\nEurope/Berlin\n', [{'event': 'opening', 'id': 'a', 't': 1774745100000, 'by': 'Ana', 'of': 'the iron gate'}, {'event': 'opening', 'id': 'b', 't': 1774746600000, 'by': 'Ana', 'of': 'the iron gate'}, {'event': 'opening', 'id': 'c', 't': 1792889400000, 'by': 'Ana', 'of': 'the iron gate'}, {'event': 'opening', 'id': 'd', 't': 1792891200000, 'by': 'Ana', 'of': 'the iron gate'}], {'Which openings happened between 2:30 and 6:00?': 'b, c', 'Which openings happened between 0:00 and 2:30?': 'a, d', 'Which openings happened between 2:15 and 2:30?': 'd'}),
 ('tonight is not over yet', VAULT + 'ZONE\nEurope/Berlin\nSTART\nthe oak gate is locked\nRULES\nThe oak gate must always be locked between 22:00 and 6:00.\n', [{'event': 'unlocking', 'id': 'a', 't': 1769673600000, 'by': 'Ana', 'of': 'the oak gate'}, {'event': 'opening', 'id': 'b', 't': 1769684400000, 'by': 'Ana', 'of': 'the iron gate'}], []),
 ('open at night', VAULT + 'ZONE\nEurope/Berlin\nSTART\nthe oak gate is locked\nRULES\nThe oak gate must always be locked between 22:00 and 6:00.\n', [{'event': 'unlocking', 'id': 'a', 't': 1769673600000, 'by': 'Ana', 'of': 'the oak gate'}, {'event': 'opening', 'id': 'b', 't': 1769684400000, 'by': 'Ana', 'of': 'the iron gate'}, {'event': 'opening', 'id': 'c', 't': 1769724000000, 'by': 'Ana', 'of': 'the iron gate'}], [('contradiction', 1)]),
 ('locked at 9:00 sharp', VAULT + 'ZONE\nEurope/Berlin\nRULES\nThe oak gate must always be locked between 9:00 and 17:00.\n', [{'event': 'opening', 'id': 'a', 't': 1769673540000, 'by': 'Ana', 'of': 'the iron gate'}, {'event': 'locking', 'id': 'b', 't': 1769673600000, 'by': 'Ana', 'of': 'the oak gate'}, {'event': 'unlocking', 'id': 'c', 't': 1769702400001, 'by': 'Ana', 'of': 'the oak gate'}, {'event': 'opening', 'id': 'd', 't': 1769706000000, 'by': 'Ana', 'of': 'the iron gate'}], []),
 ('locked just after 9:00', VAULT + 'ZONE\nEurope/Berlin\nRULES\nThe oak gate must always be locked between 9:00 and 17:00.\n', [{'event': 'opening', 'id': 'a', 't': 1769673540000, 'by': 'Ana', 'of': 'the iron gate'}, {'event': 'locking', 'id': 'b', 't': 1769673600001, 'by': 'Ana', 'of': 'the oak gate'}, {'event': 'unlocking', 'id': 'c', 't': 1769702400001, 'by': 'Ana', 'of': 'the oak gate'}, {'event': 'opening', 'id': 'd', 't': 1769706000000, 'by': 'Ana', 'of': 'the iron gate'}], [('gap', 0)]),
 ('nobody is taller when there is nobody', 'KINDS\nguard: person\ndoor\nNAMES\nAna: guard\nAMOUNTS\nguard or door has height in cm | more taller | less shorter\nRULES\nNo door may be taller than Ana.\n', [], []),
 ('a night when the clocks change', VAULT + 'KINDS\nnight: lasting event\nZONE\nEurope/Berlin\nRULES\nEvery night must happen between 0:00 and 6:00.\nEvery night must happen between 2:05 and 2:30.\n', [{'event': 'night', 'id': 'n1', 't': 1792882800000, 'end': 1792900800000}, {'event': 'night', 'id': 'n2', 't': 1774742400000, 'end': 1774753200000}, {'event': 'night', 'id': 'n3', 't': 1792887000000, 'end': 1792890600000}], [('broken', 1), ('broken', 0), ('broken', 2)]),
 ('an amount that can be something else', VAULT + 'AMOUNTS\ndoor has height in cm | can be tall\n', None, 'can be negative'),
]
def check(file, log, want):
    try: d = Document(file, log=None if log is None else [r if isinstance(r, str) else json.dumps(r) for r in log])
    except (Problem, Refused) as e: return want if isinstance(want, str) and want in str(e) else str(e)
    if d.problems: why = ' '.join(p[2] for p in d.problems); return want if isinstance(want, str) and want in why else why
    def ask(q):
        try: return d.answer_text(read(d.words, q, None, 'QUESTION'))
        except Problem as e: return str(e).split('.')[0]
    if isinstance(want, dict): return {q: a and ask(q) for q, a in want.items()}
    if isinstance(want, tuple) and want[:1] == ('answers',): return ('answers', {q: d.answers(read(d.words, q, None, 'QUESTION')) for q in want[1]})
    if isinstance(want, tuple) and want[:1] == ('ends',): return ('ends', tuple(d.paths())[-len(want[1]):])
    if isinstance(want, tuple): return tuple((skip, [r[:2] for r in rs]) for skip, rs in d.paths())
    try: return [r[:2] for r in d.reports()]
    except Problem as e: return want if isinstance(want, str) and want in str(e) else str(e)
if __name__ == '__main__':
    bad = 0
    for name, *case in CASES:
        got = check(*case)
        if got != case[2]: bad += 1; print('WRONG', name, 'expected: %s' % (case[2],), 'got: %s' % (got,), sep='\n   ')
    print('%d files, %d wrong' % (len(CASES), bad)); sys.exit(bool(bad))
