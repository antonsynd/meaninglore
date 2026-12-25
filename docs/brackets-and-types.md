# Brackets and types

Dec 25, 2026 · A trial, not adopted. It sits beside the grammar in the [design draft](design-draft.md) and changes nothing there.

## Why

The draft's grammar has one tree per sentence, so it can't see that a sentence has two. Second readings are caught by regexes that list known wordings (`two()` in `lang.py`). This sentence gets past them, and is silently read as "log within 10 s":

```
When a request fails, the server must log every request that arrives during a maintenance within 10 s after the failure.
```

The trial turns this around: a loose grammar finds every bracketing, and types discard the impossible ones.

## How a sentence is read

1. Find every tree the loose grammar allows. Brackets in the text are optional, and each must match a phrase.
2. Discard the trees whose types don't fit.
3. Merge trees with the same formula.
4. One left: accept it. Several: refuse, and show each with the fewest brackets that single it out. The author can paste one back or reword.

```
... must log every request that arrives during a [maintenance within 10 s after the failure].
... must log every request that [arrives [during a maintenance] within 10 s after the failure].
... must log every [request that arrives during a maintenance] within 10 s after the failure.
```

Brackets say what attaches to what. They don't say who scopes over whom: left to right still decides that, and "one maintenance or several" keeps its own check.

## Types

Four basic kinds are enough. The rest are claims with something left open.

| Basic kind | Notes |
| --- | --- |
| Entity | Includes events, which can be counted and referred to: "3 retries", "the failure" |
| Time | An interval. An instant is an interval whose start is its end |
| Quantity | A count or a length: 3, 200 ms |
| Claim | True or false |

| Built from them | What is left open |
| --- | --- |
| State, such as "the baker knows the riddle" | A time |
| Question, such as "who knows the riddle?" | Whatever is asked for |
| Tag, such as "animal" | An entity. The answer never changes with time |
| Verb | An event and its roles |

- **A location** is an entity in a role, not a kind of its own.
- **A state is a special claim about time:** if it holds over an interval, it holds at every instant in it. "The server answered 3 requests" is also a claim about an interval, but it isn't true at each instant.
- **"During" with a state needs a choice:** throughout, or at some moment.
- **Events stay separate from claims.** A claim that something happened doesn't say how many times.
- **A time phrase fills an open time.** With none open, it can't attach. That is the main rule that removes bracketings.
- **A maintenance is a lasting event,** although the word list calls it a "state".

## Roles and tags

- Each verb lists its roles and what can fill them: a noun, or a tag that nouns have.
- Tags are flat: one tag doesn't imply another.
- No tag means it doesn't fit. A verb can't ask for the absence of a tag, so adding one can cause a refusal but can't silently change a meaning.
- Tags hold what never changes. "Alive" and "locked" are states.
- If only the word list ruled a reading out, the author is told, because a reader may still see it.

## Results

From `prototype/brackets_test.py`, recorded in `prototype/results-brackets.txt`:

- All 59 accepted test sentences keep their formula.
- All 23 test sentences refused for two readings are still refused, with no regex for attachment. Every reading was found but one, below.
- The sentence above gives three readings. Each matches a check written by hand on 3,000 random histories.
- In a sweep of 900 generated sentences, none that `lang.py` refuses for two readings got through. 84 that it accepts turn out to have several. Most of these are unnatural, so this isn't a rate for real text.
- All 1,680 bracketings offered are accepted and give their own reading.

## Limits

- **It finds only what the loose grammar allows.** Time phrases, counts and "with a N" are covered. A time phrase inside a "When" clause and coordination aren't.
- **Split phrases can't be bracketed.** In "log every request exactly 2 times during a maintenance", "during" can describe the request, but the count sits between them. The sentence is refused, without listing that reading.
- **One reading of a count has no brackets:** "within 200 ms exactly 1 time" as a count of everything. The refusal says to write "in total".
- **Two readings are dropped by rule,** and a reader might disagree: a phrase inside "every request ..." can't be measured from that same request, and "that arrives" can't stand alone.
- **Some refusals list a reading that adds little.** 180 of the 467 in the sweep include two that never differed on the histories.
- **States and questions as open claims** are described here, not built. Today "must already know" takes its time from the event, and a relation such as "has" has no time at all.
- **No reader has tried it.** Nobody has checked whether people find the brackets clear.
