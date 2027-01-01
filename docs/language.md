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
| Quantity | 3, 200 ms, 5 MB |
| Claim | True or false |

Everything else is built from these:

| | Is |
| --- | --- |
| Event | An entity with a time and roles: who did it, to what, with what, where |
| State ("the door is locked") | A claim with its time left open |
| Fixed fact ("the key fits the door") | A claim that never changes |
| Tag or kind ("animal") | A fixed fact about one entity |
| Amount ("the weight of the key") | A quantity that belongs to an entity. It never changes, unless the word list has an event that changes it |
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

AMOUNTS                                 # numbers. They never change either, unless an event raises, lowers or sets them
key has weight in g | verb weighs | more heavier | less lighter
room has temperature in °C | more warmer | less colder | can be negative
character or door has height in cm | more taller | less shorter

START
At the start, the baker knows the riddle.
The height of the baker is 170 cm.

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
- **An amount is measured in one unit,** written as one word (`in feet (foot)` if the singular is irregular). Leave out `in ...` for a plain number, such as a rating. `ms`, `s`, `min`, `h` and `day` are converted into each other, and no other units are. Two units that differ only in capitals (`MW`, `mW`) are refused, so write one out. An amount is never below 0 unless the line says `can be negative`.
- **Where an amount is given:** under START ("Ana has a height of 170 cm"), in a scene for what happens there ("Ana sells the pie with a price of 5 euros"), or in a log. One that is missing is never guessed: when a rule or a question needs it, the check stops and says which.
- `person`, `place`, `thing`, `event` and `lasting event` are built in.

- **An event can be known, told or seen.** "The opening" in the lines under "character opens door" is that opening. For a role that takes several kinds, give it a name: "character sees deed (opening or locking)" and "starts the character knows the deed".
- **A scene can name what happened before it:** "Ana sees the opening", "the opening of the vault by the thief", "the last opening". It has to be the only one that fits, or the line is refused and says which scenes it could mean.

```
EVENTS
character opens door | noun opening
    starts  the character knows the opening
teller (character) describes opening to listener (character) | noun description
    needs   the teller knows the opening
    starts  the listener knows the opening
STATES
character knows opening
SCENES
1  the thief opens the vault
2  the thief describes the opening to Ana
```

**Scenes that can be skipped** have a mark after the number. Those with the same name are skipped together.

```
2  (optional) the baker finds the key
3  (optional: the well) Ana enters the cave
5  (optional: the well) Ana finds the letter
```

`check` first reports what is wrong with every scene in the story. Then a solver looks at every choice of scenes. For each thing that only goes wrong when some are skipped, it gives one example, with as few scenes skipped as possible. A scene about something that was skipped, such as "Ana sees the opening", is reported as a gap and left out with it. If a scene needs several things, each is looked at on its own. What already fails with every scene in isn't looked at again, so fix that first. The answers to questions are for the story with every scene in it. See `examples/vault.txt`.

**Scenes of which only one side is played** belong to a choice. `CHOICES` has one choice on each line, and exactly one of its names is picked. A scene says which one it belongs to.

```
CHOICES
the roof, the cellar or the front door
SCENES
2  (if the roof) the thief opens the vault
3  (if the roof) (optional) Ana sees the opening
2  (if the cellar) the baker opens the vault
5  Ana accuses the thief
```

A side can have any number of scenes, or none, as "the front door" here. Each side counts its scenes on from what comes before it. A scene can have several marks and is played if all of them allow it. "The opening" in a scene only looks at what can be in the same story.

`check` then goes through everything that can be picked and skipped. It says what has to be picked for something to go wrong, as in "if 'the cellar' or 'the front door' is picked:". Without such a line, it goes wrong whatever is picked. A question is answered for each side if that makes a difference. See `examples/roof.txt`.

Instead of scenes, a log can be checked: one JSON object per line. Times are in whole ms.

```
{"event": "request", "id": "r1", "t": 0, "sender": "ann"}
{"event": "answer", "t": 120, "by": "the server", "of": "r1"}
{"event": "maintenance", "t": 900, "end": 1100}
{"fact": "has", "of": ["r1", "t1"]}
```

An amount of an event is a field on its line, `"size": 5.1`. For a thing it's a fact: `{"fact": "height", "of": "ann", "is": 170}`. The number is in the unit of the word list.

Every part of an event has to be there and has to be of the right kind, and what lasts needs an end. A line that doesn't fit the word list is refused, with its number. The effects of an event that lasts count from its end.

## Sentences

**Rules**

| Form | Example |
| --- | --- |
| must, must not, must never | The server must log every request. |
| No ... may | No client may retry any request within 6 s after the request. |
| Only ... may | Only a guard may open a door. |
| There must be, there must not be | There must be an admin that approves every deploy. |
| There must always be, there must never be | There must always be a guard in the vault. |
| must each | At least 2 admins must each approve a deploy. |
| must ... and must not ... | Ana must enter the vault and must not open any door. |
| ..., or ... | Ana must lock every door, or the thief must leave the vault. |
| ..., unless | The server must not answer any request unless the request has a token. |
| ... apart | Every 2 retries of the same request must be at least 6 s apart. |

**Conditions**

| Form | For | Example |
| --- | --- | --- |
| When | Something that happens | When a request fails, its sender must retry it within 10 s after the failure. |
| When ... starts, ends | Something that lasts | When a siren call starts, every door must already be locked. |
| While | Something that can change | While a door is locked, no character may open it. |
| If | Something that never changes | If a key is red, it must fit a door. |
| If ... has | Something that has happened by then | If Ana has entered the vault, the thief must not enter the vault. |
| For every | Anything | For every story night X, there must be a siren call during X. |

In a condition, "a request" means every one, and so does "any request".

**"Unless"** only lifts the rule. "Ana must not open any door unless Ana is awake" asks for nothing when Ana is awake. After it comes something that is so, or that has happened by then: "unless the baker has entered the kitchen". Under "must not", a state counts just before the action. With "always" or "at every moment", it counts at that moment. After two rules, brackets say whether it lifts one or both, or put "Unless ...," in front.

**"... has opened"** means that it happened and was over by then. By when depends on where it stands:

| Where | By when | Example |
| --- | --- | --- |
| What an action is about, or who does it | Just before the action | No character may open any door that the thief has opened. |
| After "only", "if" and "unless" | Just before the action | Only a guard that has entered the vault may open a door. |
| If ... has, and something that lasts | At every moment | If Ana has opened a door, the thief must be awake. |
| With "When" | Say "already" or "then" | When the thief opens a door, Ana must already have opened the door. |
| With "now" or "at the end of ..." | Then | Every door that Ana has opened must be locked now. |
| A question or a report with "has" | Now | Ana has not opened any door. |

Anywhere else it is refused, because it isn't clear by when. "... already opened" means the same as "has opened". Without "has", it is at any time, also later: "No character may open any door that the thief opened." For that reason "If Ana entered the vault, ..." is refused.

**"Or" between two rules** means at least one of them. A condition in front can go with the first or with both, so brackets say which, unless only one of them makes sense: "At every moment, [every door must be locked, or the thief must be in the vault]."

**"Must ... and must not ..."** are two rules about the same subject, one after the other. The words "the request" in the second half can't reach back into the first. Put it in front: "For every request, the server must log the request and must not answer it."

**Reports** use the past and are true or false in the same way: "The thief opened every door that Ana locked."

**Questions** start with who, what, which, how many or when, or are answered yes or no. And:

| Question | Answer |
| --- | --- |
| "Which room is Ana in now?" | The rooms |
| "How long was Ana in the vault?" | Each stretch, and in a log the total too. It says "at least" when it began before the log or goes on after it |
| "What is the height of Ana?" "What is the average size of all requests?" | An amount |
| "Who is the tallest guard?" "What is the height of the tallest guard?" | The one with the most, or all that share it |
| "Who opened the most doors?" "Which guard knows the most clues now?" | Whoever did it with the most of them, or "nobody" |
| "How many doors did each guard open?" "How many guards are in each room now?" | A number for each of them, also 0 |
| "How much taller is Ana than the thief?" "How much richer is Ana than the thief now?" | The difference. If it isn't so, "not at all" and the difference the other way round |
| "How much richer was Ana at the end of the last story night than at the start of the last story night?" | The difference between two moments |
| "How long was Ana awake during the first story night?" | All of it together, only within that time |
| "How long did the last maintenance last?" "What is the size of the first request?" | An amount of that one, "none" if there is no such one, and each of them if two were first at the same moment |
| "What percentage of requests failed?" | A share, with the counts |

**Beliefs** are about plain facts: "When the thief enters the vault, Ana must then believe that the thief is in the vault." What someone believes doesn't have to be so. "Ana must always believe that every door is locked" is one belief for each door, and "that a door is locked" is about one particular door. An event starts and ends a belief like any other state, so say which event tells them the truth: see `examples/bridge.txt`.

**Knowing what is so** needs the line "character knows that" under STATES. Then an event can start it, like a belief: "starts the character knows that the door is locked". It can only be known while it is so. Once the door is unlocked, nobody knows that it is locked, and when it is locked again, an event has to tell them again. Learning what isn't so does nothing.

| Form | True when |
| --- | --- |
| When the thief enters the vault, Ana must then know that the thief is in the vault. | Ana has learnt it, and it is so |
| For every door X, Ana must never know that X is locked. | Ana knows it of no door |
| Who knows that the thief is in the vault now? | The list of them, or "nobody" |
| Did Ana know that the baker was awake at the end of every story night? | "Was" is about that same moment |

"... know that a door is locked" is refused, because that can be without knowing which.

**Knowing what happened** needs a line such as "character knows opening" under STATES. Then someone knows single openings, with everything about them.

| Form | True when |
| --- | --- |
| For every door, Ana must always know who opened the door. | Someone has opened it by then, and for everyone who has, Ana knows of an opening by them |
| For every door, the baker must never know that the thief opened the door. | The baker knows of no opening of it by the thief |
| Ana must know the first opening at the end of every story night. | Ana knows that one opening |
| Ana must know every opening at the end of every story night. | Every one that is over by then |

"Must never know who ..." is refused: it can mean knowing none of them, or not all. For none, say "For every door, for every character X, Ana must never know that X opened the door", or "must never know any opening of the door".

**Knowing that it happened, but not who did it,** is a second state: "character knows of opening". Events start and end it like any other. Who finds the door open knows of the opening, and who sees it happen knows the opening.

```
EVENTS
character discovers opening | noun discovery
    starts  the character knows of the opening
character sees opening | noun sighting
    starts  the character knows the opening
STATES
character knows opening
character knows of opening
```

| Form | True when |
| --- | --- |
| For every door, Ana must always know that someone opened the door. | Someone has opened it by then, and Ana knows of such an opening |
| For every door, the baker must never know that anyone opened the door. | The baker knows of no opening of it |
| For every door, Ana must always know that the door was opened. | The same as "someone opened the door" |
| Which openings does Ana know of now? | Lists them |

Who knows an opening knows of it too, and who stops knowing of it stops knowing it. The program does both by itself. Without the line "character knows of opening", "... knows that someone opened the door" is refused, because it can be without knowing who.

"... knows that a guard opened the door" and "... knows that Ana opened a door" are refused: that can be without knowing which. What someone knows is one thing that happened, with names, and without "not", "or", "every" or "twice". Nobody knows it unless an event makes it so, not even the one who did it. An earlier opening by the same person counts too. For the one that has just happened, say "must then know the opening". "Remember" and "recall" work in the same way as "know". What is so can be known too: see **Knowing what is so** above.

## Who and how many

- `every`, `a`, `no`, `any` (after "not", "no", "never" or "only", in conditions, and in descriptions), and `exactly`, `at least`, `at most`, `more than`, `fewer than` with a number.
- **The first one in the sentence is the widest.** A phrase such as "the first failure" means one thing, like a name, so its place makes no difference. Orders that readers often turn round are refused: "A guard opened every door".
- "the request" needs exactly one request mentioned before it in the sentence. With two, use labels: "When a character gives a key to a character X, X must ...".
- "it" and "its" can mean any thing mentioned before it that fits. If two fit, the sentence is refused and both are listed. It never means a person.
- A name stands for one thing and takes no description, so in "saw the thief with the brass key" the key belongs to the seeing.
- Names carry over from one sentence to the next. "it" and "the request" don't.
- "Every guard that is not Ana must open a door" leaves one out. Two names are never the same person or thing.
- `everyone`, `someone`, `anyone`, `nobody` and `no one` are people.

## Amounts, shares and averages

These need a line under AMOUNTS, except for how long something lasts.

| Form | Example |
| --- | --- |
| has a ... of | Every request must have a size of at most 5 MB. |
| the ... of | The size of every answer must be less than 2.5 MB. |
| the word after `more` or `less` | Every answer must be smaller than its request. |
| the word after `verb` | Every deploy that costs more than 500 euros must be approved by an admin. |
| lasts | Every maintenance must last at most 2 h. |
| a share | At least 90% of requests must be answered within 200 ms after the request. |
| a share that is allowed | At most 5% of requests may fail. |
| the average, the total | The average delay of all answers must be at most 200 ms. |
| a difference, with that word | Every answer must be at least 2 MB smaller than its request. |
| a difference, with `more than` or `less than` | The height of Ana must be exactly 5 cm more than the height of the thief. |
| larger, greater or higher; smaller or lower | The height of Ana must be at least 5 cm larger than the height of the thief. |
| twice, half, ... times, ... % of | The size of every answer must be at most half the average size of all answers. |
| the word after `more` or `less`, with "the ...est" | The largest request must be answered within 5 s after the request. |
| is the ...est | Ana must be the tallest guard. |
| the number of | The number of guards in the vault must always be at least twice the number of guards in the kitchen. |
| more ... than, fewer ... than | Ana must open at least 2 more doors than the thief. |
| that ... the most ... | The guard that opened the most doors must be awake now. |
| for ... in total, for ... without a break | Ana must be awake for at least 2 h in total during every story night. |
| plus, minus | The height of Ana must be more than the height of the thief plus the height of the baker. |
| together | The height of Ana and the height of the thief must together be at most 400 cm. |

- The limits are "exactly", "at least", "at most", "more than" and "less than". A number alone is exact: "a height of 170 cm". For things that are counted, say "fewer than".
- Only the same unit can be compared.
- A difference takes "exactly", "at least" or "more than". "5 cm taller than" alone can mean two of these, so it is refused. So is "at most 5 cm taller than", because it leaves open whether being shorter is fine. If it is, say "must not be more than 5 cm taller than ...".
- "3 times larger than" is refused, because it can mean 3 times or 4 times as large. Say "at least 3 times the height of ...".
- "More than twice the height of ... plus 5 cm" needs brackets: twice which of the two?
- "Taller" gives "the tallest", "more expensive" gives "the most expensive". If several are the tallest, each of them is. If the amount can change, a time has to come first: "At the end of every story night, the richest guard must be awake."
- "... for at least 2 h" alone can mean one stretch or all of them together, so it takes "in total" or "without a break". It also takes a time to look at, such as "during every story night". In a story, which counts scenes, nothing lasts for a time, so there it is refused.
- "... open more doors" counts doors and not openings, like "opens 2 doors". For openings, say "the number of openings by Ana".
- "Ana must see more characters than ..." can also mean more than just the thief, so with a name alone it is refused. Add "does": "Ana must see more characters than the thief does." Then a time has to come first, because after "does" it could belong to the thief alone.
- Whoever opened the most doors opened at least one. If several opened as many, each of them counts. With a time in front, say in which time that counts: "At the end of every story night, the guard that opened the most doors during the story night must be awake."
- Said of a guard, "taller than every guard" means every other guard.
- A share of nothing and an average of nothing are kept: with no requests, "at least 90% of requests" asks for nothing. The total of nothing is 0.
- In a question, a report or after "unless", it is the other way round: a share or an average of nothing is never so.
- A share works like a number: for one that is the same all the time, say "must each ...". It is a share of everything the words describe, ever, so with a time in front it is refused. Say "For every maintenance, at most 50% of requests during the maintenance may fail."
- An average or a total is over everything the words describe: "the total size of all requests that failed".
- In `clash`, whoever causes an event chooses its amounts, and the others choose those of things, unless START gives them. START with only amounts says nothing about how states begin, so the others still choose that. When the rules that are not up to you can't all be kept, `clash` says so and stops.

**Amounts that change.** An event can raise, lower or set the amount of a thing. The lines go under the event, like "starts" and "ends".

```
EVENTS
payer (character) pays payee (character) | noun payment
    lowers  the purse of the payer by the worth of the payment
    raises  the purse of the payee by the worth of the payment
character retires | noun retirement
    sets    the purse of the character to 0 euros
AMOUNTS
character has purse in euros | more richer | less poorer
payment has worth in euros
START
The purse of every character is 10 euros.
```

Such an amount needs a time, like a state:

| Form | Example |
| --- | --- |
| always, never, throughout, at the end of | Ana must never have a purse of less than 5 euros. |
| already, then | When a character pays Ana, Ana must then be richer than the character. |
| while | While Ana is poorer than the thief, Ana must not pay any character. |
| in what an action has | Ana must not pay any character with a worth of more than the purse of Ana. |
| compared with what it was | At the end of every story night, Ana must be richer than at the start of the story night. |
| now, compared with what it was | The purse of Ana must be larger now than it was at the end of the last story night. |
| just before, just after, for one of two amounts | The worth of every payment must be at most half the purse of the payer of the payment just before the payment. |
| a question | What was the purse of Ana at the end of the last story night? |

- START, or the log, says how much it is at first. If nobody said, and it was never set, the check stops when something needs it.
- The change is an amount of the event or of a thing in it, or a number. It can't be an amount that changes itself.
- An event that takes more than there is, is reported as a contradiction, unless the amount can be negative. Everything goes on with the number that comes out.
- "Sets" has to be the only change of that amount in one event.
- In "with a worth of more than the purse of Ana", the purse counts just before the payment.
- The amounts of an event never change.
- In `clash`, the others can't take more than there is either. If you could need any number of your own events to reach an amount, the answer is that the solver can't tell.

## Time

| Phrase | For |
| --- | --- |
| within 10 s after ..., at least, at most, exactly 10 s after or before | events |
| after, before, during, outside every, between ... and | events |
| exactly once, at least 2 times, more than twice | events |
| before, after or within 10 s after someone does something | events, in rules |
| for the first, second or last time | events |
| the first answer of the request, the last deploy | things that happen |
| already, then | states and amounts that change, after "When ...": just before it, just after it |
| always, throughout, from ... until, at some moment during, at the end of, at the start of, now | states and amounts that change |
| At every moment, | states, in front |

- Limits include their ends. Exactly 10 s after is within 10 s.
- **Times of day and days of the week** need to know where the clocks are. The word list says so under ZONE, with a line such as Europe/Berlin, UTC or +02:00. Dates then follow the same clocks. "Every deploy must happen between 9:00 and 17:00." "No deploy may happen on a Friday." "Every request must be answered on a weekday." A weekday is Monday to Friday, both ends of "between" count, and "between 22:00 and 6:00" goes past midnight. Something that lasts has to be in that time as a whole, so it can go on from Monday into Tuesday "on a weekday", but not from Friday into Saturday. Where only a part of it could be in that time, say when it starts: "No maintenance may start on a Friday."
- "Every admin must approve a deploy between ..." is refused with times of day, because it can mean once or every day, and so is a number: "at most 3 deploys on a Friday" can be for each Friday or ever. "At least 90% of deploys must happen on a weekday" is fine, because it is about each deploy. A question for a number counts all of them together: "How many requests failed on a Friday?" So are public holidays and "2 working days". A story counts scenes, so it has no clocks.
- A date like 2026-01-31 is the whole day, in UTC unless the word list has a ZONE. To measure from it, give the time too: 2026-01-31T14:00, or 2026-01-31T14:00+02:00 for another time zone. A time that comes twice because the clocks go back, or not at all, is refused without the +02:00.
- A story counts in its own unit, so it has no seconds or dates. With DAYS, a week is 7 days.
- A state needs a time, and "during" isn't enough: it could be all the time or some of it. Say "throughout" or "at some moment during".
- An action that must follow a "When" needs a last moment: "within", "before" or "during". Only "after" isn't enough.
- "There must always be a guard in the vault" can be another guard from one moment to the next. For the same one all the time, say "There must be a guard that is always in the vault". "There must be a guard in the vault throughout ..." is refused, because it can be either.
- "every" in a time phrase in front comes first: "At the end of every story night, there must be a guard in the vault" allows a different guard each night.
- "any" in a time phrase in front can sound like one or every one, so it is refused. Start with "For every story night, ...".
- "within 10 s after the failure, exactly once in that period" counts only what falls inside the limit. "exactly once in total, within 10 s after the failure" allows nothing outside it either.
- "Ana must enter the kitchen before the thief enters the vault" is about each time the thief does. When the thief never does, it asks for nothing. With "after" it needs a limit, or "for the first time".
- A sentence with "for the second time" counts for whom and what it names: "When a request fails for the second time, ..." is about the second failure of that request. Of two at the same moment, each counts as the first. A rule about the third one is kept when there are only two.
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
| must not ... before the thief enters the vault | If the thief never does: always, or never. Turn it round: "Before Ana opens a door, the thief must ..." |
| unless the thief enters the vault, unless the thief entered the vault | When it has to happen is left open. Say "has entered" for by then |
| no guard must ... and must ... | Neither, or not both |
| the first answer of every request | The first of all, or one for each |
| Every request must be logged after the first failure | The first of all, or that request's own. Say "the first failure of the request", or start with "After the first failure, ..." |
| Only Ana may ... for the first time | Others may not be first, or may not do it at all |
| the total size of all answers by a server | Of each server, or of all together. Say "any server" for all |
| must not ... more than twice unless ... | Whether the lifted ones count too |
| Who entered the vault for the first time? | The first of all, or everyone who ever did |
| 5 cm taller than, at most 5 cm taller than | Exactly or at least, and whether shorter is fine |
| as tall as, most, half | Say "the height of ... must be the height of ...", "more than 50% of ..." |
| except, until on its own, soon, usually | Left open. Say it as a condition, a limit or a number |

## Not there yet

- An event that needs an amount to be high enough for another reason than not to go below 0.
- "before the thief entered the vault" in a report or a question. Say "before the entry".
- Who did something first of all, and an order for things that don't happen, such as "the first door".
- "How long" about several things at once.
- Beliefs with "no", "not every" or a number, and the same inside what someone knows.
- Knowing only a part of what happened, such as who did something but not to what, or that it was a guard.
- Rules and questions about what is picked or skipped, such as "If the roof is picked, ...", and "why".
- Very long sentences: a rule or a question has at most 400 words. A list in a scene or under START can have any length.
- Scene numbers, dates and times of day in `clash`.
