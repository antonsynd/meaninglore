# What to write
`facts_oracle.py`, plain Python 3, no imports beyond the standard library. It is an answer key: given a story as JSON, it says what is wrong with it. Write it from this page alone.

## A story (JSON object)
- `start`: list of facts true before scene 1. Each fact is a list: `["knows", person, clue]`, `["in", person, place]` or `["lost", clue]`.
- `scenes`: list of lines in story order. `scene` never decreases. Lines with the same scene number happen one after another, in the order listed.
  - event line: `{"scene": 4, "event": "explanation", "by": "apprentice", "of": "riddle"}` (`to` as well for telling; no `by` for loss)
  - claim line: `{"scene": 5, "claim": ["knows","baker","riddle"], "value": true}`: the writer states that this fact is true (or, with `value` false, not true) at that point. A claim changes nothing.

People: apprentice, baker, innkeeper. Clues: riddle, letter. Places: market, harbor.

## Facts last
A fact is false unless it is in `start` or an event started it. It then stays true until an event ends it, and stays false until an event starts it again. An event's needs are judged just before it happens. If an event both ends and starts something, the ending comes first. An event whose needs fail still has its effects.

| event | reads as | needs | starts | ends |
|---|---|---|---|---|
| telling | by tells of to to | by knows of | to knows of | |
| finding | by finds of | of is not lost | by knows of | |
| recovery | by recovers of | of is lost | by knows of | of is lost |
| forgetting | by forgets of | | | by knows of |
| explanation | by explains of | | | |
| loss | of vanishes | | of is lost | |
| arrival | by enters of (a place) | | by is in of | |
| departure | by leaves of (a place) | by is in of | | by is in of |

## Rules (sentences the writer adds)
- R1: When the apprentice explains a clue, the apprentice must already know the clue.
- R2: When a character explains a clue, the clue must not already be lost.
- R3: Every explanation must come after a finding of the same clue. (Any finder; it must be an earlier line.)
- R4: At every moment, every character must be in at most 1 place.
- R5: When a character X tells a clue to a character Y, Y must not already know the clue. (X and Y may be the same person.)
- R6: When the letter vanishes, the innkeeper must not explain the letter within 2 scenes after the loss. (From the loss on: later lines of the same scene and scenes up to and including loss scene + 2. Earlier lines of the same scene don't count.)
"Already" means just before the event happens.

## Reports
`reports(story)` returns a sorted list of distinct lists `[kind, line_index, source, fact]`:
- `line_index` is the 0-based index in `scenes`.
- For a failed need: source `"need"`, fact = the fact as a list. For a failed claim: source `"claim"`. For R1, R2, R5: source `"R1"` etc., with the fact that the rule is about.
  - kind `"gap"`: the needed state has never been so up to that point (a needed fact that was never true yet).
  - kind `"contradiction"`: it was so at some earlier time, and something made it otherwise. A fact needed to be NOT true that is true is always a contradiction (it was not true at some earlier time), also when it is in `start`.
- R3 and R6: kind `"broken"`, source `"R3"`/`"R6"`, line_index = the explanation's line, fact = null.
- R4: kind `"broken"`, source `"R4"`, fact = `["in", person, null]`, line_index = the line whose event made that person be in more than one place, reported only when they go from at most one place to more than one. If the start facts already break it, line_index is -1.
Sort with `key=repr`.

`true_after(story, scene)` returns the sorted (key=repr) list of facts true once every line with a scene number up to and including `scene` has happened.
