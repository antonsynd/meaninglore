# Decisions

Started Dec 30, 2026. Each entry says what was decided, why, and how to undo it. They were made on the owner's behalf and can all be changed. "Restore from" names a commit in this repository.

## The shape of the language

1. **Brackets are optional and settle attachment only.** They are asked for when a sentence has several groupings. Requiring them everywhere would make plain sentences hard to read. To require them: refuse in `readings()` (`reading.py`) whenever more than one tree was found.
2. **A loose grammar finds every reading, and types discard the impossible ones.** This replaces the list of known risky wordings, which missed cases. The cost is that a grammar gap can hide a reading, so the grammar should err on the loose side.
3. **A refused wording still counts as a reading.** Otherwise "must not log any request during a maintenance" would quietly become "any [request during a maintenance]", because "a" isn't allowed after "not".
4. **The first quantifier is the widest, and orders that readers turn round are refused.** Brackets don't change scope. The alternative is a mark for wide scope, which isn't English. See `scope_problem()` in `meaning.py`.
5. **When in doubt, refuse with a suggestion.** Some refused sentences have an obvious meaning to most people. That is the conservative side, and a rule can be relaxed later without changing the meaning of accepted text.

## What there is

6. **Four basic kinds: entity, time, quantity and claim.** A state is a claim with its time left open, a question is a claim with an entity left open, a tag is a claim about an entity that never changes, and a location is an entity in a role.
7. **Kinds and tags are the same thing.** A kind can have several parents, like a type with several traits. "Every animal" works because a tag is also a noun. There is no "must not have this tag".
8. **Events are entities.** They can be counted and referred to: "3 retries", "the failure". A maintenance is a lasting event.
9. **"By" is who does it and "of" is what it happens to.** All other roles are prepositions. An intransitive verb doesn't need marking as unergative or unaccusative: the word list says who can do it.
10. **One word, one sense,** except that a participle can also be a state. Then "is locked" is the state, and the action needs "by".
11. **States and fixed facts are separate sections.** "If" goes with fixed facts, "While" with states and "When" with events, so each word tells the reader which it is.
12. **Names have exactly the kinds listed.** If the thief is a character and nothing more, then the thief isn't a guard.

## Time

13. **A state needs a time phrase,** and "during" isn't enough.
14. **States change only at events.** A moment is a gap between two neighbouring points in time. "Already" is the gap just before the event and "then" the one just after.
15. **In one event, endings come before starts,** so entering a room can end being in any room first.
16. **An action after "When" needs a time limit.** Without one, a rule can't be broken by any log that is still running.
17. **"At least 10 s after a ..." is refused.** One of them could be that far away, or all.
18. **A time phrase with "a" in front is refused:** "After a failure, ..." can mean one of them or every one.

## Reference and mood

19. **"It" is allowed for things, never for people.** Every thing mentioned earlier that fits is a reading. "They" isn't allowed.
20. **"The request" needs exactly one earlier request in the same sentence.** Two are told apart with labels: "a character X".
21. **"Must" is a requirement and the past is a report,** with the same conditions for being true. The plain present is refused for actions.
22. **"Anyone", "nobody" and so on are of the built-in kind `person`.**
23. **Beliefs hold one plain fact,** with no "every" or "a" inside. (Changed by 60.)

## Checks

24. **`clash` splits the world into those who keep the rules and everyone else.** Rules that only concern the others are assumed kept. Before reporting a clash, it tries again with more room for the first group, so that a clash isn't only a shortage of moves in a small world.
25. **What the solver assumes** is listed at the top of `solve.py`, for example that nothing about a request happens before the request.
26. **The answer keys written by others were kept** in `tests/keys/`. Four sentences of one key had to be reworded, because their own wording is now refused as having two meanings.
27. **Python for now, Rust later.** The owner would prefer Rust. The wording rules still change often, and speed isn't a problem yet. Once they settle, a Rust version can be checked against the same keys and tests.

## Added in the first round of reviews

28. **A form belongs to one word, and a word of the language itself can't be a kind.** "Found" as a form of both "find" and "found" would give a sentence two meanings that brackets can't show. The word list is refused instead.
29. **"With" can't be both a part of an event and something it has.** "An answer with a token" would be both. The word list is refused, because no wording of the sentence would settle it.
30. **A log is checked against the word list,** and a line that doesn't fit stops the check. A typo that is skipped would make a rule look kept.
31. **A date is a whole day.** Before, it was its first millisecond, so "on 2026-01-05" matched almost nothing.
32. **`clash` holds someone to a rule only if something they can do changes whether it's kept.** START counts as given. When the solver runs out of time, the answer is "unknown", never "clash".
33. **Two wordings that differ only in where a condition stands are one reading.** "A door that is red" and "a door, and it is red" give the same formula, so nobody is asked to choose.
34. **Optional scenes were parked** at first, and are in now: see 69.
35. **Mutation testing passes with up to 20% unnoticed.** Many of those mistakes only make things slower or change the wording of a hint. Lower `ALLOWED` in `tests/test_mutants.py` as the tests get better.

## Added in the second round of reviews

36. **The limit on time after "When" goes with each rule, not with the sentence.** "The server must log it within 10 s after the failure, and no client may retry it after the failure" needs a last moment for the first half only. "There must be a client that retries it" needs one too.
37. **A time in front of a "When" is refused.** "During every maintenance, when a request fails, ..." can limit the failure or the rule.
38. **"Or" next to "and" is refused** unless "each" says who chooses: "Ana and the thief opened or locked the door". So is "a" before two things: "gave a key to the thief and the baker" can be one key or two.
39. **A name takes no description.** It already stands for one thing, so in "Ana saw the thief with the brass key" the key belongs to the seeing. Refusing this would also refuse "Ana opened the oak door with the brass key", which nobody misreads.
40. **Log times are whole milliseconds, and events in the same one are at the same time,** whatever the order of the lines. The order only decides which change of a state comes last.
41. **`clash` works out how many events the rules can ask for** and says "unknown" when that is more than it can try. Before, "every character must enter every room" looked impossible because the solver ran out of events.
42. **A mistake counts as noticed only when a test fails,** or hangs or is killed twice in a row.

## Added with the story in 28 chapters

43. **A list in START, in a scene or in the word list means each of them:** "Wren, Tobin and Petra reach Highfold" is three arrivals, in that order. In a "When" clause a list is still refused, because there "together" and "each" are two rules. In a scene the word list has no event that several do together, so only "each" is left. A list after an event's verb, a list with "not" or "no", and two lists in one line are refused. To undo it: take the `DS` and `WHOS` rules out of `grammar.py`.
44. **Common irregular verbs are built in** (`IRREGULAR` in `words.py`), because "finded" and "writed" went unnoticed in a word list and made "found" an unknown word. `| past` and `| participle` still win. Lie and hang have two sets of forms, so the word list has to say which.
45. **A rule that names a time is reported at the last thing that happened in time,** when no event can be blamed: for "before scene 3" that is in scene 2, and for "after scene 3" it is the last event of all. It used to be reported at "the start".
46. **`examples/map-chapters.txt` breaks one of its own rules on purpose:** a village comes back on one person's word, which is what the story turns on.
47. **`read` says "a place (place 2)", not "another place",** because two "a place" in one sentence can be the same one. To rule that out, add a rule: "the great map must not drop the place".

## Added with amounts and nine smaller steps

Issues [9](https://github.com/antonsynd/meaninglore/issues/9) to [18](https://github.com/antonsynd/meaninglore/issues/18).

48. **"That is not Ana" compares names, and two names are never the same** ([10](https://github.com/antonsynd/meaninglore/issues/10)). "Who is Ana?" and "Ana must be Ana" say nothing, so they are refused. "Not Ana or the thief" needs a bracket, because "or" can also join the whole phrase.
49. **"Where" stays refused, and the hint names the kind to ask for:** "Which room is Ana in now?" ([9](https://github.com/antonsynd/meaninglore/issues/9)). A room, a town and a van can all be an answer to "where", so the word list can't choose.
50. **Amounts never change** ([14](https://github.com/antonsynd/meaninglore/issues/14)). A balance or a stock would need a rule for how each event changes it. That can come later as "an event raises the balance by ...", next to "starts" and "ends". Numbers are exact fractions, so 0.1 + 0.2 is 0.3.
51. **Units are only labels, except those of time.** The program doesn't know that 1 GB is 1000 MB, or 1024. Comparing them is refused.
52. **A missing amount stops the check,** but only when a rule or a question needs it. Reading it as 0, or as "the rule is kept", would hide a mistake. This is like a line in a log that doesn't fit (30).
53. **An amount below 0 is refused unless the word list allows it,** so `clash` doesn't find clashes with a height of -1 cm.
54. **Shares, averages and totals** ([15](https://github.com/antonsynd/meaninglore/issues/15)). A rule about a share or an average of nothing is kept, like "every" with nothing there. In a question, in a report and after "unless" there has to be something, or a rule would be lifted exactly when nothing happened. A share gets the same checks as a number: "at least 50% of guards must always be awake" could be the same guards or others each time. With a time in front it is refused, because it could be a share of all, or of those in that time. "Most" is refused: people take it for more than half, or for nearly all. `clash` answers "unknown" when keeping an average would depend on how many events we add ourselves.
55. **"The first ..." is for things that happen,** and counts what the words describe ([11](https://github.com/antonsynd/meaninglore/issues/11)). Two at the same moment are both the first, because a log gives no other order. A rule about the third is kept when there are two; a question about it is answered with "no" or "none". "For the first time" next to another time is refused: the first ever, or the first in that time. So is "the first failure" where a request is already being talked about: it could be the first of all or of that request. When there is no first one, the whole rule about it is kept, also "at most 2 doors during the first outage".
56. **"How long" gives each stretch, and a log also gives the total** ([12](https://github.com/antonsynd/meaninglore/issues/12)). A story answers with its scenes: "from scene 1 until scene 2". A log may start after a state began and end before it does, so then the answer says "at least".
57. **"Must ... and must not ..." is read as two rules** ([13](https://github.com/antonsynd/meaninglore/issues/13)), so what is inside the first can't be reached from the second. A time at the end can belong to one or both, so it needs a bracket. "No guard must ... and must ..." is refused.
58. **"Before the thief enters the vault" means each time** ([17](https://github.com/antonsynd/meaninglore/issues/17)). One earlier event is enough for all of them. With "must not ... before" it is refused: if the thief never enters, it can mean forbidden for good, or not forbidden at all. "After" without a limit is refused, because it could be the first time or the last. So is a clause about something that lasts, which could count from its start or its end.
59. **"Unless" only lifts the rule** ([18](https://github.com/antonsynd/meaninglore/issues/18)). Some people also hear the opposite rule in it: "don't open it unless it's an emergency, and then do". That would add something the sentence doesn't say. It takes a state or something that never changes. For an event it would have to say when that has to happen, so "When ..." is better.
60. **What someone believes can be about every door or a door** ([16](https://github.com/antonsynd/meaninglore/issues/16)). "Every" is one belief for each. "A" is a particular one: there is a door that they believe is locked. The other reading, a belief that some door is locked without knowing which, can't be written, and the page says so. "No", numbers and "not" with "every" are refused inside a belief. "Knows who" is left out: it needs beliefs about what happened, and those are not in the word list. It is in now: see 66 to 68.
61. **Nothing comes after itself.** "When the server answers a request, the server must not answer it within 5 s after the answer" is about another answer. Before this, the answer itself counted, 0 s after itself, so the rule could never be kept and `clash` found clashes that weren't there.
62. **"Taller than every guard" means every other guard** when it is said of a guard. No one is taller than themselves, so the literal reading could never be kept. "At least as" and "the same as" need no exception.
63. **An explanation puts who, what and when next to the noun:** "there is a log of the request by the server", not "there is a log where the log is by the server", which sounds like a place. "For at least 2 admins: there is an approval of the deploy by the admin" is about each of them.
64. **Lists are read flat, and a sentence can be too long** ([21](https://github.com/antonsynd/meaninglore/issues/21)). A list of 400 names used to go 400 levels deep and crash. A rule or a question has at most 400 words, because the time to read one grows with the cube of its length. Lists in scenes and under START have no limit.
65. **"What is the size of the first request?" lists both when two were first at the same moment** ([20](https://github.com/antonsynd/meaninglore/issues/20)), as in 55. "How long did a maintenance last?" is refused, because it doesn't say which one.
66. **Knowing what happened is knowing the event** ([19](https://github.com/antonsynd/meaninglore/issues/19)). "Character knows opening" is a state like any other, so seeing, telling and forgetting need nothing new. Who knows an opening knows who did it, to what and when. Knowing that the vault was opened, but not by whom, can't be said. It would need a state for each part, for example "character knows opener".
67. **"Ana knows who opened the vault" means all who did, and at least one.** With only one of two openers known, people disagree whether it is so, and "all" is the reading that can't hide a gap. "Must never know who" is refused, because the opposite of "all" is "not all", and nobody means that. See also 71. An earlier opening of the same door by the same person counts, because "knows that Bo opened the door" is then true. For the one that has just happened, say "must then know the opening". Nobody knows an opening that is still to come, and START can't say that someone knows every opening. Only "know", "remember" and "recall" take "who ...": "admires who opened it" is about the person. "Knows that Ana or the thief opened it" is refused: it could be knowing which, or only that it was one of them. Doing something doesn't make you know it: the word list says so, with "starts the character knows the opening".
68. **A scene names an earlier event by what it was,** and it has to be the only one that fits. "The opening" is not quietly the last one. "The first opening" is refused when that can be a scene that is skipped, because then it is another one.
69. **Optional scenes are checked with the solver** ([6](https://github.com/antonsynd/meaninglore/issues/6)). Each mark is one yes-or-no variable, everything else is given, and the solver looks for a choice that breaks a line or a rule. What it finds is run by the plain evaluator, and that writes the report. `test_paths.py` compares it with running every path. Only what doesn't fail anyway is reported, once, with the fewest scenes skipped. Each thing that a scene needs or says counts on its own ([25](https://github.com/antonsynd/meaninglore/issues/25)), so one that is missing doesn't hide another. A rule counts as one thing. A scene that names an event from a skipped scene is a gap, and is then left out too, because nobody sees an opening that never happened. An amount that nobody gave is reported when leaving scenes out makes a rule depend on it. The exit code is 1 when a path goes wrong. Scenes of which exactly one is played are not in: with two marks, "both" and "neither" count as paths too.
70. **Reports and answers call an event in a story by its scene:** "the opening in scene 2", not "opening 5". In a log they keep its id.
71. **"Knows that someone opened it" is refused,** and so are "that it was opened" and "that Ana opened a door". Whoever finds the vault open knows that someone opened it, but not who. The word list only has knowing the opening, with who and what, so the program can't tell these apart. (With "knows of opening" in the word list, the first two are accepted: see 74.) It was accepted at first, and was even the suggestion for "must never know who". That suggestion is now "For every character X, ... must never know that X opened it", or "any opening of it". "Everyone who opened it" and "the one who opened it" are not used for this, because knowing a person is being acquainted with them. For the one, add a rule: "Exactly 1 character must open the vault."
72. **A choice is a list of names, and scenes say which one they belong to** ([22](https://github.com/antonsynd/meaninglore/issues/22)). `CHOICES` has "the roof, the cellar or the front door", and a scene has "(if the roof)". Exactly one is picked, so "none of them" has to be a name of its own, like "the front door" when it has no scenes. Marks stand next to each other for a choice inside a choice, instead of nested blocks. That keeps one scene to one line. Two marks that can't both be so are refused, and so is a choice that no scene uses. Scene numbers only have to go up between scenes that can be in the same story.
73. **With a choice there is no main story,** so `check` doesn't report one first. It says what has to be picked and skipped for each thing that goes wrong, with as few scenes skipped as possible, and names every pick for which that is enough and that it hasn't named yet. If the numbers in a report depend on another choice, that one is named too. A question is answered once for each pick that changes the answer, with nothing skipped. With more than 64 ways to pick, only the first of each choice is answered, and it says so. A report then has the numbers of the first ones, and names them if they matter.
74. **"Knows of an opening" is knowing that it happened, but not who did it** ([23](https://github.com/antonsynd/meaninglore/issues/23)). It is a state in the word list, so the author says which events lead to it. Knowing an opening includes knowing of it (so the word list has to let the same ones know of it), and forgetting that it happened includes forgetting who did it. Otherwise "Ana knows who opened it, but not that it was opened" would be possible. "Knows that someone opened the door" and "that the door was opened" mean this state if the word list has it, and are refused as in 71 if not. Only who did it can be left out. "That a guard opened it" and "that Ana opened a door" are still refused, because the word list has no way to know just that much.
75. **"5 cm taller than" needs "exactly" or "at least",** like "2 doors" ([24](https://github.com/antonsynd/meaninglore/issues/24)). "At most 5 cm taller" is refused: some readers let the other one be shorter, and some don't. "Must not be more than 5 cm taller" has only the first meaning.
76. **An amount changes only if an event in the word list raises, lowers or sets it** ([24](https://github.com/antonsynd/meaninglore/issues/24)). Then it needs a time in every sentence, like a state, so "Ana must be richer than Bo" is refused with "say when". An amount that nothing changes takes no time, as before. By how much has to be a number or an amount that never changes. Otherwise two events at the same moment would depend on each other. "Sets" has to be alone in its event for the same reason.
77. **Taking more than there is, is a contradiction,** as if the event had a line under "needs". It isn't cut off at 0, because that would hide the mistake. "Can be negative" in the word list allows it.
78. **In `clash`, what the others do has to be possible even if we do nothing.** Otherwise the solver takes from us what we would first have had to earn, or lets a thief open a door that only we could unlock, and never do. This counts for everything that an event needs, states as well as amounts. If the rules ask us for such an event, there can be a clash that this hides, so then the answer is "unknown" and not "none". What we do early can make something of theirs impossible: locking the door before the thief comes is a way to keep the rules. If more and more of our own events could help to reach an amount, the answer is "unknown", because how many it takes isn't worked out.
79. **"In the vault or the kitchen throughout every story night" is refused.** It can mean one room for all of it, or a room at each moment. The words that come before the time are the wider ones, so it was accepted with the first meaning, but most readers take the second. With the time in front, "Throughout every story night, Ana must be in the vault or the kitchen", it has only the second. In the same way, "know every clue at some moment during every story night" is refused: it can be one moment for all clues, or one for each.
80. **What someone knows of "every opening" is every one so far.** "Starts the character knows every opening" is about the openings up to then, and not those that come later. Something that is still going on counts, and is known once it's over. "Ana must then know every opening" and "needs the character knows every opening" are also about those that are over by then. Otherwise a scene added later would break a rule that was kept. That isn't so for "the first opening", which is one opening, for "every opening after scene 2", which says which ones, and for "For every opening X, ... know X", which is about each of them. Nobody knows an opening that is still to come (see 67), and that now also counts for "Which openings does Ana know now?" and for what a scene needs.

## Removed

All of it can be brought back from commit `b015b1b`, for example with `git checkout b015b1b -- prototype`.

| What | Why |
| --- | --- |
| `prototype/` | Replaced by the `meaninglore/` package. Its answer keys moved to `tests/keys/` |
| `prototype/brackets.py` and `docs/brackets-and-types.md` | The bracket trial became the language |
| `intro/`, the "Meaninglore 101" page | It teaches the old wording and its results come from the old prototype. A new page can be written once the language settles |
| `pin()`, the trial of pins for text that can't be reworded | Brackets do most of its work |
| "with an answer X such that X happens ..." | Brackets, or "each answer ..." |
| `THINGS` and `FACTS` in story files, and word forms listed one by one | `KINDS`, `NAMES`, `STATES` and `FIXED`, with regular forms worked out |

[`design-draft.md`](design-draft.md) stays for its research: the choice of logic, related work and the reasons behind the first version. Where it differs from [the language](language.md), the language page is right.
