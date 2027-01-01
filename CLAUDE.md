# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

Meaninglore is a controlled English in which every accepted sentence has exactly one meaning, so a program can check a story or a log against rules written in it. A sentence with several meanings is refused, and each meaning is shown with the brackets that pick it out.

`docs/language.md` is the reference for the language. `docs/decisions.md` says what was decided and why: read it before treating a refusal or an odd reading as a bug, and add an entry when you decide something new. `docs/design-draft.md` is history; where it differs from `language.md`, `language.md` is right.

## Commands

There is no build step, linter or test framework. Each test is a script that exits non-zero on failure. Install z3 first (`pip install -r requirements.txt`). Only `clash` and scenes marked `(optional)` or `(if ...)` need it, but without it `test_docs.py` and `test_files.py` crash, `test_solver.py`, `test_paths.py` and `test_clash.py` are skipped and still pass, and `test_fuzz.py` leaves out the comparison with the solver.

```
python3 -m meaninglore check FILE [--log LOG]          # also: read, ask, words, clash (see README.md)
python3 -m meaninglore read FILE "one sentence"        # what one sentence means with FILE's word list, or why it is refused

python3 tests/test_sentences.py [--update]             # sentences.txt: the meaning of each sentence, or the refusal
python3 tests/test_files.py                            # whole files and logs: reports, answers, refusals
python3 tests/test_docs.py [--update]                  # sentences quoted in the docs, and the output of the examples
python3 tests/test_states.py [histories] [seed]
python3 tests/test_solver.py
python3 tests/test_paths.py [stories] [seed]           # optional scenes and choices: the solver against running every path
python3 tests/test_keys.py [histories] [stories] [seed]   # a quick run: 40 40
python3 tests/test_clash.py [seconds] [seed]           # random stories: `clash` against trying every answer
python3 tests/test_properties.py [seconds] [seed]
python3 tests/test_fuzz.py [seconds] [seed]
python3 tests/test_mutants.py [how many|all] [seed] [file]   # plants mistakes in a copy of the package; 300 take about 5 minutes
```

The first six take seconds, so run them after any change. The random tests start one process per core, and their sizes and seconds are per process. `PROCS=2` limits that when running several side by side.

GitHub runs the quick tests and a minute of each random one on every push (`.github/workflows/tests.yml`), and long runs with planted mistakes every night (`nightly.yml`). The seed and the command of a nightly run are in its summary.

To try one sentence with the word lists the tests use (`LOGS`, `HOUSE`, `DOORS`, `GATES` in `tests/words.py`):

```
PYTHONPATH=.:tests python3 -c "
from meaninglore import Words, read; from meaninglore.say import Say; import words
w = Words(words.HOUSE); print(Say(w).of(read(w, 'Every guard must open a door.').formula))"
```

## How a sentence is read

`readings()` in `reading.py` drives this:

1. `grammar.py` is loose on purpose. The chart parser finds every tree that agrees with the brackets in the text. A gap in the grammar can hide a second meaning, so err on the loose side.
2. `scope_problem()` in `meaning.py` looks at each tree for wordings that readers take in two ways, and `Meaning` turns the tree into a formula. The formula forms are listed at the top of `meaning.py`.
3. `resolve.py` settles "the N", "it" and labels, and checks types.
4. Formulas that are the same after `canon` (`resolve.py`) are merged. One left: accepted. Several: `label()` finds the fewest brackets that single each one out.

Two exceptions carry the main distinction, and picking the wrong one is the easiest way to break the language:

- `Drop`: this tree can't be meant (wrong types, nothing to refer to). It disappears, and another tree may be accepted.
- `Unclear`: a reader could mean this, but it isn't settled. The whole sentence is refused, even if another tree is fine.

In between is the formula `('open', reason)`: something is left out, such as when a state holds. It counts as a reading, so it can make a sentence ambiguous, but it is never accepted.

When in doubt, refuse, with a suggestion that itself works when pasted back.

## Checking

`words.py` reads the word list, which decides the vocabulary, the types and what each event needs, starts and ends. `document.py` runs the scenes or loads a log into a `History` (`model.py`), then reports gaps, contradictions and broken rules. Time is a line of points, and a "moment" is a gap between two neighbouring points, so states change only at events. So do amounts, if the word list has an event that raises, lowers or sets them: such an amount carries a moment in the formula, and the others don't.

`solve.py` gives the same formulas to Z3 over small worlds. `trap()` is behind `clash`: can the others act so that someone can no longer keep the rules? It must answer "unknown" rather than report a clash that only comes from running out of time or events. `skips()` is behind optional scenes and choices: a story with everything given except which scenes are played (`Paths`). A path is the set of marks whose scenes are left out. `Document.paths()` runs what it finds through the evaluator, which writes the reports.

A new kind of formula has to be handled in `resolve.py` (types, and `canon` if it has more than one way to be written), `model.py`, `solve.py` and `say.py`. The evaluator and the solver are kept independent on purpose, because `test_fuzz.py` compares them; don't share truth rules between them.

## Tests

- `sentences.txt` and `examples.txt` hold expected output. After `--update`, read the diff line by line: the file records what was judged right, not what the program happens to say. Add new sentences to `sentences.txt` under a `## WORDLIST` heading and let `--update` fill in the answers.
- `tests/keys/` holds answer keys written by others who never saw this code. Don't change them to match the program.
- In `language.md`, from "Sentences" to "Reports", `test_docs.py` tries every table cell that is a sentence and every quoted text that starts with a capital letter. They have to be accepted with `LOGS` or `HOUSE`, unless they contain "...".
- `test_mutants.py` lets a share of `ALLOWED` go unnoticed. If it fails, add cases rather than raising the share.
- The history that `clash` prints can differ from run to run, so don't record it as expected output.

## Pull requests and reviews

Every change lands on `mainline` through a pull request, never by a direct push. Before it merges, every pull request, however small, has had:

1. `/simplify` on its diff
2. `/code-review` on its diff
3. a read-only review of its diff by GPT-Sol through the Codex CLI: `codex exec -s read-only` with the newest `*-sol` model. It never holds a pull request up: if Codex is out of usage, not installed or not logged in, record that and go on.

Settle the findings, then record the reviews in the message of the last commit, with the other trailers and one line each. If there is nothing left to commit, use `git commit --allow-empty`.

```
Review-Simplify: done; 2 applied, 1 declined
Review-Code: done; 3 found, 3 fixed
Review-Codex: done; gpt-6.2-sol; no findings
```

- Without Codex, the last line is `Review-Codex: unavailable; out of usage` (or whatever the reason is).
- Write `done` only for a review that ran on this change. A later commit that changes a file makes the lines stale; a clean merge of `mainline` does not. A squash message has to keep them.
- **Only the owner can skip a requirement**, each time in their own words. Never skip one on your own judgement; ask. Record it as `Review-Skip: simplify, codex-review; owner: "typo, just merge it"`. The names are `simplify`, `code-review`, `codex-review` and `pr` (a direct push to `mainline`). Like the other lines, it covers the change up to its commit, and only this pull request.
- `.claude/hooks/review_gate.py` holds this, as a Claude Code hook and in `.github/workflows/review-gate.yml`. The hook refuses changes to `mainline` outside a pull request and merges without the lines, and has the owner confirm each skip when it is pushed. It reads commands as they are written, so push and merge in plain commands. Don't work around it. The file is the same in all of the owner's repositories.
- What was skipped: `git log --grep='^Review-Skip:' --format='%h %s%n%(trailers:key=Review-Skip)'`

## Style

The code is dense: long lines, short names, syntax trees and formulas as plain tuples, and a comment at the end of the line where the reason isn't obvious. Match the file you're in. Messages to the user and the docs are in short, plain sentences.
