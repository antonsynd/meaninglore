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
23. **Beliefs hold one plain fact,** with no "every" or "a" inside.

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
34. **Optional scenes are parked** ([issue 6](https://github.com/antonsynd/meaninglore/issues/6)). The plan is one yes-or-no variable per optional scene, given to the solver, so that a rule is checked for every path at once. The solver has to learn scene numbers and dates first.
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
