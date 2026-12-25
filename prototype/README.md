# Prototype

The throwaway prototype behind the [design draft](../docs/design-draft.md). Run every script from this folder. Scripts marked Z3 need `z3-solver` (see `requirements.txt`).

## The language

| File | What it does |
| --- | --- |
| `core.py` | Typed lambda terms, normal forms, antecedent resolution, printing |
| `lang.py` | The grammar, version 3: 104 rules with one meaning each, labels, the five adopted rules that refuse two readings, facts that last and the lines of a story file. `pin()` in it is only a proposal |
| `lang_v1.py` | The first version, 48 rules, kept as it was for comparison (`features.py` uses it), without the bug fixes made in `lang.py` |
| `brackets.py` | A trial, not adopted: finds every bracketing of a sentence, and types discard the impossible ones. See [Brackets and types](../docs/brackets-and-types.md) |
| `log.py` | Evaluates a claim on a small log and returns a counterexample |
| `facts.py` | Reads a story file and reports gaps, contradictions and broken rules. With `--at 6` it lists what's true at the end of scene 6 |
| `stories/` | A riddle example four ways and an account that locks, all made up |
| `check.py` (Z3) | Bounded checks: consistency and trap search |

## Tests and trials

| Command | What it checks | Recorded output |
| --- | --- | --- |
| `python3 t1.py` | Accepted and refused sentences | |
| `python3 deriv.py` | Prints one typed derivation | |
| `python3 scope.py` | Which determiner orders change meaning under inverse scope | |
| `python3 regress.py` | One check per bug found in the first code reviews. The solver checks in it run only if Z3 is installed | |
| `python3 suite.py` | The 59 test sentences compile. It also lists the rules they don't use, which are the ones for stories | `results-sentences.txt` |
| `python3 ambig.py 14` | Independent search for duplicate derivations, up to 14 tokens | `results-ambiguity.txt` |
| `python3 features.py` | A feature-based restatement of the first grammar | `results-features.txt` |
| `python3 labels_test.py` | Adopted wordings, refusals and pins | `results-labels.txt` |
| `python3 brackets_test.py` | The bracket trial against `lang.py`, hand-written checks and a sweep. About 25 seconds on 4 cores | `results-brackets.txt` |
| `python3 histories.py 6000 200 SEED` (Z3) | Log checker and solver against the answer key on random histories. Use `0` in place of `200` to skip the solver | `results-histories.txt` (seeds 1, 2 and 3) |
| `python3 mutants.py PART 4 700` | Whether the histories expose 19 planted errors, in four parts, 0 to 3 | `results-planted-errors.txt` |
| `python3 facts.py stories/NAME.story` | Reports for each example story | `results-story-examples.txt` |
| `python3 facts_test.py 20000 SEED` | Random stories against the story answer key | `results-story-histories.txt` (seeds 1, 2 and 3) |
| `python3 facts_cases.py` | Stories worked out by hand, refusals, and whether the tests use every grammar rule | `results-story-cases.txt` |
| `python3 facts_mutants.py` | Whether the story tests expose 15 planted errors | `results-story-planted-errors.txt` |
| `python3 unclear.py` | How often the readings the key's author found unclear change the verdict | `results-unclear-readings.txt` |
| `python3 morph.py` | Word forms accepted today, and a trial of the proposed spelling rules | |
| `python3 check.py` (Z3) | The draft's contradiction and trap results | `results-checks.txt` |
| `python3 labels_trap.py`, `labels_retry.py` (Z3) | The same traps in the adopted wordings | `results-labels-trap.txt` |
| `python3 retry2.py` (Z3) | Variants of the retry rule | |
| `python3 sorts.py` (Z3) | Small checks behind the proposed sort hierarchy | |

Supporting files: `worlds.py` makes the random histories, and `z3fixed.py` runs the solver on one fixed history.

## The answer keys

`oracle.py` holds the expected answers for 33 sentences. A separate agent wrote it from `READING_RULES.md`, `HISTORY_FORMAT.md` and the sentences alone, and was told not to open the prototype. The checks for the other 26 sentences are in `suite.py`, written by hand by the prototype's author, which is weaker evidence.

`facts_oracle.py` is the key for stories. Another separate agent wrote it from `STORY_ANSWER_KEY_RULES.md` alone. The characters and places in the story tests have since been renamed, in the key and the tests alike, and the results didn't change.

## Notes on the recorded output

- Some lists come from Python sets, so their order can change between runs: the sample strings in `results-features.txt`, and which unused label is named near the end of `results-labels.txt`. Setting `PYTHONHASHSEED` fixes it.
- The examples that `oracle.py` checks itself against when run directly aren't in this folder, so only its import works.
