# meaninglore

Meaninglore is a small subset of English in which every accepted sentence has exactly one meaning. A program can then check rules written in it for contradictions, and check a log of events against them.

```
The server must not answer any request during any maintenance.
```

This is refused, because "during any maintenance" could describe the answer or the request. The error offers one rewrite for each:

```
During every maintenance, the server must not answer any request.
The server must not answer any request that arrives during any maintenance.
```

It is an early experiment: a design draft and a throwaway prototype. It was called Univoc until December 24, 2026.

## What's here

| Path | What it is |
| --- | --- |
| [`docs/design-draft.md`](docs/design-draft.md) | The design draft: grammar, meaning rules, choice of logic, checks, related work and open choices |
| [`prototype/`](prototype/) | A Python prototype: the grammar, a log checker, a bounded solver check with Z3, and their tests |
| [`intro/`](intro/) | "Meaninglore 101", a one-file web page with a story to repair, and the runs behind it. Open `intro/index.html` in a browser |

## What's decided and what isn't

**Adopted**, and in the prototype's grammar:

- Bare plurals such as "Clients retry" are refused.
- Labels and their shorthand say which reading you mean.
- Four rules refuse wordings that have two readings.

**Proposed**, neither adopted nor part of the grammar:

- a rule for "it"
- a hierarchy of sorts
- making word forms from one entry per word
- pins for text you can't reword (`pin()` in `lang.py` is a trial)
- story features: facts that last, who knows what, causes, optional scenes

## Running it

The grammar, the log checker and most of the tests need only Python 3:

```
cd prototype
python3 t1.py                   # accepted and refused sentences with their formulas
python3 labels_test.py          # the adopted wordings against hand-written checks
python3 histories.py 7000 0 1   # random histories against the answer key
```

The solver checks also need Z3:

```
python3 -m pip install -r prototype/requirements.txt
cd prototype
python3 check.py                # contradictions and traps
```

[`prototype/README.md`](prototype/README.md) lists every script and its recorded output.

## Limits

- It has only been run on made-up examples, never on real documentation, logs or code.
- Solver results hold up to a small number of events. They aren't proofs.
- One meaning per sentence doesn't show that the meaning is the one the author intended, and nobody has tested yet whether people find the sentences natural.
