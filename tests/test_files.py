"""Whole files and logs: what is reported, answered or refused. Each case was worked out by hand.      python3 tests/test_files.py"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.dirname(HERE)]
from meaninglore import Document, Problem, Refused, read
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
R = {'event': 'request', 'id': 'r1', 't': DAY + 3600000, 'sender': 'ann'}
# name, file, log or None, then what to expect: a part of the refusal, or the reports as (kind, line), or answers to questions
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
 ('a verb with forms of its own', 'KINDS\ncharacter: person\nkey\nNAMES\nAna: character\nthe pin: key\nEVENTS\ncharacter finds key | noun find\ncharacter flees | noun flight\nSCENES\n1 Ana finds the pin\n2 Ana flees\nQUESTIONS\nWho found the pin?\nWho fled?\n', None, {'Who found the pin?': 'Ana', 'Who fled?': 'Ana'}),
]
def check(file, log, want):
    try: d = Document(file, log=None if log is None else [r if isinstance(r, str) else json.dumps(r) for r in log])
    except (Problem, Refused) as e: return want if isinstance(want, str) and want in str(e) else str(e)
    if d.problems: why = ' '.join(p[2] for p in d.problems); return want if isinstance(want, str) and want in why else why
    if isinstance(want, dict): return {q: a and d.answer_text(read(d.words, q, None, 'QUESTION')) for q, a in want.items()}
    return [r[:2] for r in d.reports()]
if __name__ == '__main__':
    bad = 0
    for name, *case in CASES:
        got = check(*case)
        if got != case[2]: bad += 1; print('WRONG', name, 'expected: %s' % (case[2],), 'got: %s' % (got,), sep='\n   ')
    print('%d files, %d wrong' % (len(CASES), bad)); sys.exit(bool(bad))
