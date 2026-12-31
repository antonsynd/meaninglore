# The language

Meaninglore is a part of English in which every accepted sentence has exactly one meaning that a program can check. This page is the reference. [Decisions](decisions.md) says why it is this way and how to change it.

## How a sentence is read

1. A loose grammar finds every way to group the words. Wordings that the language refuses still count as a way to read the sentence, so a refused reading can't quietly turn into a different accepted one.
2. The word list rules out readings whose parts don't fit: a door can't answer a request.
3. Readings that come to the same formula are merged.
4. One left: accepted. Several: refused, and each is shown with the fewest square brackets that single it out.

```
The server must log every request that has a token during a maintenance.
  it has 2 readings:
    The server must log every [request that has a token during a maintenance].
    The server must log [every request that has a token] during a maintenance.
```

Paste one back, or reword. **Brackets are optional** and only say which words belong together. They must match a phrase, and can be nested.

Brackets don't settle everything. "Ana must tell a clue to at least 2 characters" has one grouping but could mean one clue or several. Such wordings are refused with a suggestion.

`python3 -m meaninglore read FILE "a sentence"` says any sentence back with everything spelled out.

## What there is

| Basic kind | Examples |
| --- | --- |
| Entity | A person, a door, a place, and also an event: "the answer", "3 retries" |
| Time | An interval. An instant is an interval whose start is its end |
| Quantity | 3, 200 ms |
| Claim | True or false |

Everything else is built from these:

| | Is |
| --- | --- |
| Event | An entity with a time and roles: who did it, to what, with what, where |
| State ("the door is locked") | A claim with its time left open |
| Fixed fact ("the key fits the door") | A claim that never changes |
| Tag or kind ("animal") | A fixed fact about one entity |
| Place | An entity in a role such as "in ..." |
| Question ("who knows the riddle?") | A claim with an entity left open |

## A document

One text file, in sections. `#` starts a comment. Only the sections you need have to be there, and the word list comes first.

```
KINDS
character: person                       # a character is a person
animal
pet
dog: animal, pet                        # more than one parent is fine
clue
room: place
door
key
client: person
request: event; sender (client)         # an event with a role
maintenance: lasting event              # has a start and an end
child (children): person                # an irregular plural

NAMES
the baker, the apprentice: character
the riddle: clue

EVENTS
character explains clue | noun explanation
teller (character) tells clue to listener (character) | noun telling
    needs   the teller knows the clue       # must hold just before
    starts  the listener knows the clue     # holds from then on
character forgets clue | noun forgetting
    ends    the character knows the clue

STATES                                  # can change
character knows clue
door is locked
character is in room
character believes that

FIXED                                   # never changes
character has key
key fits door | past fitted

START
At the start, the baker knows the riddle.

RULES
When the apprentice explains a clue, the apprentice must already know it.

SCENES                                  # or STEPS, or DAYS
4  the apprentice explains the riddle
6  the baker tells the riddle to the apprentice

QUESTIONS
Who knows the riddle at the end of scene 6?
```

- **Kinds are also the types.** A verb says which kinds can fill each role, and a word fits if its kind, or a parent of its kind, is allowed. "Every person must poop" is refused if only animals do.
- **One word, one sense.** A verb can't be both an event and a state. A participle can be a state as well ("locked"). Then "is locked" is the state, and the action has to say who does it: "is locked by Ana".
- **Forms are worked out,** also of common irregular verbs (tell, told). Give the others: `| past`, `| participle`, `| noun` (`| noun reply (replies)` if the plural is irregular), `| base`. `| lasting` makes the action last.
- **A form belongs to one word.** If "found" were a form of both "find" and "found", the word list would be refused. `python3 -m meaninglore words FILE` shows every form, so check it once.
- **A state holds only once something starts it,** in START or by an event. In one event, endings come before starts: "ends the character is in any room" and then "starts the character is in the room".
- **What a fact in the word list, START or a scene can say:** "every" stands for each of them, and "any" goes with "ends" and "not". An event starts and ends facts, so it never "starts the door is not locked".
- **A list means each of them, in START, in a scene and in the word list:** "the baker and the thief wake" is two wakings, in that order. A scene gives one thing after the verb: "the baker gives the pin to Ana and Bo" can be one gift or two, so it is refused. So are a list with "not" or "no", and two lists in one line.
- `person`, `place`, `thing`, `event` and `lasting event` are built in.

Instead of scenes, a log can be checked: one JSON object per line. Times are in whole ms.

```
{"event": "request", "id": "r1", "t": 0, "sender": "ann"}
{"event": "answer", "t": 120, "by": "the server", "of": "r1"}
{"event": "maintenance", "t": 900, "end": 1100}
{"fact": "has", "of": ["r1", "t1"]}
```

Every part of an event has to be there and has to be of the right kind, and what lasts needs an end. A line that doesn't fit the word list is refused, with its number. The effects of an event that lasts count from its end.

## Sentences

**Rules**

| Form | Example |
| --- | --- |
| must, must not, must never | The server must log every request. |
| No ... may | No client may retry any request within 6 s after the request. |
| Only ... may | Only a guard may open a door. |
| There must be, there must not be | There must be an admin that approves every deploy. |
| must each | At least 2 admins must each approve a deploy. |
| ... apart | Every 2 retries of the same request must be at least 6 s apart. |

**Conditions**

| Form | For | Example |
| --- | --- | --- |
| When | Something that happens | When a request fails, its sender must retry it within 10 s after the failure. |
| When ... starts, ends | Something that lasts | When a siren call starts, every door must already be locked. |
| While | Something that can change | While a door is locked, no character may open it. |
| If | Something that never changes | If a key is red, it must fit a door. |
| For every | Anything | For every story night X, there must be a siren call during X. |

In a condition, "a request" means every one, and so does "any request".

**Reports** use the past and are true or false in the same way: "The thief opened every door that Ana locked."

**Questions** start with who, what, which, how many or when, or are answered yes or no.

**Beliefs** are about one plain fact: "When the thief enters the vault, Ana must then believe that the thief is in the vault." What someone believes doesn't have to be so. An event starts and ends a belief like any other state, so say which event tells them the truth: see `examples/bridge.txt`.

## Who and how many

- `every`, `a`, `no`, `any` (after "not", "no", "never" or "only", in conditions, and in descriptions), and `exactly`, `at least`, `at most`, `more than`, `fewer than` with a number.
- **The first one in the sentence is the widest.** Orders that readers often turn round are refused: "A guard opened every door".
- "the request" needs exactly one request mentioned before it in the sentence. With two, use labels: "When a character gives a key to a character X, X must ...".
- "it" and "its" can mean any thing mentioned before it that fits. If two fit, the sentence is refused and both are listed. It never means a person.
- A name stands for one thing and takes no description, so in "saw the thief with the brass key" the key belongs to the seeing.
- Names carry over from one sentence to the next. "it" and "the request" don't.
- `everyone`, `someone`, `anyone`, `nobody` and `no one` are people.

## Time

| Phrase | For |
| --- | --- |
| within 10 s after ..., at least, at most, exactly 10 s after or before | events |
| after, before, during, outside every, between ... and | events |
| exactly once, at least 2 times, more than twice | events |
| already, then | states, after "When ...": just before it, just after it |
| always, throughout, from ... until, at some moment during, at the end of, at the start of, now | states |
| At every moment, | states, in front |

- Limits include their ends. Exactly 10 s after is within 10 s.
- A date like 2026-01-31 is the whole day, in UTC. To measure from it, give the time too: 2026-01-31T14:00, or 2026-01-31T14:00+02:00 for another time zone.
- A story counts in its own unit, so it has no seconds or dates. With DAYS, a week is 7 days.
- A state needs a time, and "during" isn't enough: it could be all the time or some of it. Say "throughout" or "at some moment during".
- An action that must follow a "When" needs a last moment: "within", "before" or "during". Only "after" isn't enough.
- "every" in a time phrase in front comes first: "At the end of every story night, there must be a guard in the vault" allows a different guard each night.
- "within 10 s after the failure, exactly once in that period" counts only what falls inside the limit. "exactly once in total, within 10 s after the failure" allows nothing outside it either.
- "from A until B" also says that B comes after A. "between A and B" works in either order.
- A rule that gives no order asks for none. "Every deploy must be approved by an admin" is kept by an approval that comes after the deploy.

## Reports

| Report | Means |
| --- | --- |
| Gap | Something is needed that hasn't been so yet at that point |
| Contradiction | Something is needed that stopped being so, or must not be so and is |
| Broken | Any other rule that isn't kept |

`clash` asks a different question: can the others behave so that someone can no longer keep the rules? It tries small numbers of everything with a solver and shows a history when it finds one. "No clash found" only covers the sizes it tried.

## Refused on purpose

Each comes with a suggestion.

| Wording | Why |
| --- | --- |
| should, can, may not, plain may | An option, or two meanings |
| Dogs bark. The server answers requests. | A habit, a rule or a report |
| not ... every, not ... a, not ... and | None, or not all |
| Ana and the baker opened a door | The same door, or one each. Say "must each ..." |
| When a dog poops 3 times | The third time, or each time |
| Ana and the baker opened or locked a door | Both the same, or each their own choice. Say "must each ..." |
| Ana gave a key to the thief and the baker | The same key, or one each |
| During every maintenance, when a request fails, ... | The failure is during it, or what must follow |
| 2 doors | Exactly, or at least |
| they, he, she, them | One or many, or no way to tell which. Repeat the noun |
| before a ..., after every ..., at least 10 s after a ... | The first, the last, some or each |
| unless, except, until on its own, soon, usually | Left open. Say it as a condition, a limit or a number |

## Not there yet

- Time compared with a clause: "before the thief enters". Say "before the entry", or turn it round with "When".
- "must ... and must not ..." in one sentence. Write two.
- Optional story scenes, quantities other than counts and lengths of time, "why", and claims inside beliefs beyond one plain fact.
- Scene numbers and dates in `clash`.
