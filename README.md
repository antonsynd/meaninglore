# meaninglore

Meaninglore is a part of English in which every accepted sentence has exactly one meaning. A program can then check a story or a log against rules written in it, and check the rules against each other.

A sentence with two meanings is refused, and each meaning is shown with the brackets that pick it out:

```
The server must log every request that has a token during a maintenance.
  it has 2 readings:
    The server must log every [request that has a token during a maintenance].
    The server must log [every request that has a token] during a maintenance.
```

Paste one back, or reword. Most sentences need no brackets.

It is an early version, tried only on made-up examples.

## Try it

Python 3 is enough (tried on 3.13), except for `clash` and for scenes that can be skipped or picked, which need `pip install -r requirements.txt`.

```
python3 -m meaninglore check examples/riddle.txt                              # who knows what, scene by scene
python3 -m meaninglore check examples/service.txt --log examples/service.jsonl  # rules against a log
python3 -m meaninglore check examples/parcels.txt --log examples/parcels.jsonl  # weights, prices, shares and averages
python3 -m meaninglore check examples/vault.txt                               # scenes that can be skipped, and who knows who did it
python3 -m meaninglore check examples/market.txt                              # a choice, and money that changes hands
python3 -m meaninglore read examples/service.txt                              # say back what each rule means
python3 -m meaninglore words examples/service.txt                             # every form of every word
python3 -m meaninglore clash examples/service.txt --for "the server"          # can the server always keep the rules?
```

The first one finds two problems in a small story:

```
scene 4, the apprentice explains the riddle
  gap: rule 1 needs "the apprentice knows the riddle", which first holds after scene 6, the baker tells the riddle to the apprentice
scene 8, the apprentice explains the riddle
  contradiction: rule 1 needs "the apprentice knows the riddle", which stopped at scene 7, the apprentice forgets the riddle
```

The last one finds that "answer every request within 200 ms" and "answer nothing during maintenance" can't both be kept, and shows when.

## What's here

| Path | What it is |
| --- | --- |
| [`docs/language.md`](docs/language.md) | The language: how a sentence is read, the word list, every form, what is refused |
| [`docs/decisions.md`](docs/decisions.md) | What was decided and why, how to undo it, and what was removed |
| [`docs/design-draft.md`](docs/design-draft.md) | The first design, kept for its research |
| [`meaninglore/`](meaninglore/) | The program |
| [`examples/`](examples/) | Four short stories, some with scenes that can be skipped or picked, a longer one in six parts and again in 28 chapters, an account that locks, and two services with a log |
| [`tests/`](tests/) | The tests, and answer keys written by others |

In `meaninglore/`: `words.py` reads the word list, `grammar.py` holds the grammar, `reading.py` finds the readings, `meaning.py` and `resolve.py` turn a tree into a formula, `model.py` says whether a formula is true of a history, `document.py` checks a whole file, `solve.py` asks the solver, and `say.py` says a formula back.

## Tests

```
python3 tests/test_sentences.py   # what about 1000 sentences mean, or why they are refused
python3 tests/test_keys.py        # verdicts against the answer keys, on random logs and stories
python3 tests/test_states.py      # states and time against checks written by hand
python3 tests/test_solver.py      # clashes worked out by hand
python3 tests/test_clash.py       # clashes in random stories, against trying every answer
python3 tests/test_paths.py       # scenes that can be skipped or picked: the solver against running every path
python3 tests/test_fuzz.py        # random sentences: crashes, brackets, and solver against evaluator. About a minute
python3 tests/test_files.py       # whole files and logs: reports, answers and refusals
python3 tests/test_docs.py        # the examples in the docs
python3 tests/test_properties.py  # what has to be true of any sentence and any history. Half a minute
python3 tests/test_mutants.py     # plants 100 small mistakes and sees whether the other tests notice. About two minutes
```

`test_mutants.py` accepts that up to 20% of the mistakes go unnoticed, because some change nothing that matters. `test_mutants.py 300 5` tries 300 with another seed, and `all` tries every one, which takes hours.

## Limits

- One meaning doesn't mean the meaning you had in mind. `read` helps to check that.
- It finds only the readings its grammar knows about. A second meaning outside it goes unnoticed.
- `clash` tries small worlds. "No clash found" isn't a proof.
- No person has yet tested whether the sentences and the brackets are easy to read. An AI reader that saw only the English judged 144 small cases, and all its answers matched.
