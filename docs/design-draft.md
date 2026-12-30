# Meaninglore: an English subset with one meaning per sentence

Dec 24, 2026 · First draft

> **Superseded on Dec 30, 2026.** The language has changed since: see [the language](language.md) and [the decisions](decisions.md). This draft is kept for its research and reasons. The scripts it mentions are in commit `b015b1b`.

**What it’s for:** writing down anything you want to check for gaps and contradictions. Two uses run through this draft: documentation about software, and the story of a video game, where every character, place and event should make sense at any moment and follow from what came before. The prototype can check timing rules for software, and who knows what in a story, scene by scene. False beliefs and optional scenes aren’t covered yet.

**Recommendation:** compile a small English fragment into first-order logic over timestamped events, and refuse a risky sentence instead of silently picking a reading. This looks buildable. The grammar of a throwaway prototype, 104 rules, gives every accepted sentence one parse. It found two planted contradictions that an ordinary consistency check passes.

Meaninglore was called Univoc until Dec 24, 2026. Anything without a source link is my suggestion, unless it’s marked as adopted or rejected. The last section says what ran and what didn’t.

## One example, start to finish

Two ordinary lines of documentation look compatible:

- “All requests are answered within 200 ms.”
- “Requests aren’t answered during maintenance.”

In Meaninglore they become two claims, each with exactly one formula (τ is time in ms):

```
The server must answer every request within 200 ms after the request.
  ∀r:request. ∃a:answer. 0 ≤ τ(a) − τ(r) ≤ 200 ∧ of(a) = r ∧ by(a) = server

During every maintenance, the server must not answer any request.
  ∀m:maintenance. ¬(∃r:request. ∃a:answer. a during m ∧ of(a) = r ∧ by(a) = server)
```

1. **Ordinary consistency check:** passes. A world with no requests satisfies both claims, so a solver sees no contradiction.
2. **Trap search:** fails. It asks whether outside events can force the server to break a claim whatever it does. The solver’s answer is a request at 0 ms with maintenance from 0 to 200 ms.
3. **First repair:** “The server must answer every request *that arrives outside every maintenance* within 200 ms after the request.” The trap search now passes.
4. **Hidden assumption:** add “Every answer must be at least 20 ms after the request of the answer” and it fails again, with a request at 0 ms and maintenance from 20 to 200 ms. The repair had relied on instant answers.

Step 4 is the case for the language. The reviewer never sees a formula, only a request time and a maintenance window.

## What “no ambiguity” covers

Every accepted sentence has exactly one formula if four things hold:

- **One parse:** the grammar is LR(1) with no conflicts, which rules out a second parse at any sentence length.
- **One sense per word:** each word has one entry in a declared vocabulary, the *world file*.
- **One meaning per rule:** each grammar rule has exactly one semantic rule.
- **One antecedent:** each “the N” has exactly one earlier N in scope, or the sentence is rejected.

That is a guarantee about the language, not about the author. It can’t tell you that the formula is what you meant, or that “request” in the world file matches the thing in your code.

| Source of ambiguity | Example | What Meaninglore does | In the prototype |
| --- | --- | --- | --- |
| Word sense | “log” as noun or verb | Declared once; the preceding word decides noun or verb | Yes |
| Attachment | “answer every request that a client sends within 200 ms” | A phrase in front describes the action, and “that arrives during …” describes the noun. A phrase that could describe either is refused | Yes, for the patterns found so far |
| Quantifier scope | “An admin must approve every deploy” | Fixed left to right, and orders that readers often flip are banned | Yes |
| Negation | “Every request must not be logged” | Banned: “must not” needs a definite subject, and “any” is the only indefinite under it | Yes |
| Anaphora | “it”, “the request” with two requests | No pronouns so far, though a rule for “it” is proposed below; “the N” needs exactly one antecedent | Yes |
| Plurals | “Three replicas store the key” | Always distributive, always with a number; a group must be declared as a noun | Partly: no groups |
| Generics | “Clients retry”, “A client must retry” | Banned: no bare plurals, and “a” can’t be the subject of “must” | Yes |
| Tense and aspect | “has failed”, “is restarting” | Present only; the past is a named event (“after the failure”), a duration is a state (“during”) | Partly |
| Missing time anchor | “within 10 s” | Banned: “within 10 s after the failure”, both ends included | Yes |
| Modality | “should”, “can”, “may not” | “must” is a requirement, “may” a permission; “should”, “can” and “may not” are banned | Partly: no plain “may” |
| Conditionals | “if”, “unless” | “When” covers every such event, “If” covers a state; no “unless” | Partly: “When” only |
| Presupposition | “the sender of the request” | The world file must say every request has one sender | Yes |
| Vagueness | “fast” | Banned until a definition gives it a number | No |
| Coordination and focus | “A and B or C”, “only logs errors” | “or” is inclusive, mixing needs “both” or “either”, adverbial “only” is banned | No |

**Why “should” goes:** RFC 2119 lets a reader [ignore a SHOULD for valid reasons](https://www.rfc-editor.org/rfc/rfc2119), so breaking one never gives a verdict. The replacement is “must” plus the listed exceptions.

**Why wide scope must be spelled out:** English indefinites escape scope islands, the behavior Reinhart (1997) handles with choice functions. Meaninglore leaves that reading out. The wide version has its own form: “There is an admin X such that X must approve every deploy.”

### Considered and rejected

**Bare plurals, such as “Clients retry” (rejected Dec 24, 2026).** Meaninglore could have given them a fixed meaning. They stay banned for two reasons:

- **They are generics, not universals.** “Clients retry” says that clients typically retry, not that every client does. Generics tolerate exceptions: “Birds fly” stays true even though penguins don’t.
- **They can’t be checked against a log.** Because exceptions are allowed, no single run can prove the sentence false.

Reading them silently as “every” would give one formula, but not the one the English expresses. An author who means every client writes “Every client must …”.

### Proposed: a rule for “it”

**Status:** a proposal, not adopted, built or tested.

**The rule:** “it” is allowed only when exactly one earlier thing fits the verb. If two things fit, or none does, the sentence is refused. Meaninglore never picks the nearest one, unlike [Attempto](https://attempto.ifi.uzh.ch/site/docs/ace_interpretationrules.html), which takes the most recent match.

What fits would come from the world file, which has to list what each verb can apply to. The next section proposes how.

```
When a client sends a request, the server must answer it.
  Passes: only a request can be answered, so "it" is the request.

When a client sends a request with a token, the server must log it.
  Refused, if both requests and tokens can be logged:
  "it" could be the request or the token. Write "the request" or "the token".
```

This keeps one formula per sentence, since “it” becomes the one thing that fits or the sentence fails. As with “the N”, an earlier thing should count only if it’s still in scope. “The server must answer no request” leaves nothing for a later “it” to pick up.

**Cases the rule doesn’t settle yet:**

- **Clear to the parser, unclear to a reader.** If only requests can be logged, the second example passes, though a reader may still think of the token. Counting every earlier thing, whether or not it fits the verb, would be too strict: the first example would fail because of the client.
- **Events.** In “When a request fails, the server must log it”, does the failure count as an earlier thing, or only the request?
- **Time phrases.** In “within 200 ms after it” there is no verb to do the filtering, only the need for something with a time.
- **Changes to the world file.** Letting “answer” apply to more things can make an accepted sentence fail. Changing what it applies to could change what “it” means.
- **Other pronouns and reach.** “They”, “its” and “itself” need their own rules, as does “it” across two sentences.

### Proposed: a hierarchy of sorts

**Status:** a proposal, not adopted or built. I checked the logic of a few small cases with Z3, outside the prototype.

Meaninglore is close to having a type system, and the rule for “it” needs one. Logicians call this order-sorted logic, and its algebra already [allows a partial order of sorts with multiple inheritance](https://cs.ox.ac.uk/publications/publication3860-abstract.html). Sorts have subsorts, and a verb that takes a sort also takes everything below it.

The declarations would sit in the world file and be written in Meaninglore:

```
Every dog is an animal.
Every cat is an animal.
No dog is a cat.

Every service dog is a dog.
Every service dog is a worker.
```

If “make a sound” takes an animal, then dogs, cats and service dogs all fit. The same goes for systems: with “Every health check is a request”, a deadline on every request covers health checks too.

**The rules:**

- **Subsorts are explicit.** Nothing is a subsort because its name suggests it.
- **Several parents are fine.** The only shape needed is a hierarchy with no loops.
- **Separation is explicit.** Without “No dog is a cat”, the solver accepts one thing that is both.
- **No defaults and no exceptions.** “Birds fly, except penguins” would let a new fact undo an old conclusion. Bare plurals were rejected for tolerating exceptions too.
- **Every sort must be able to have members.** Declaring “No dog is a worker” beside the service dog leaves service dogs impossible, and every claim about them passes for nothing. That should be an error.

**Declaration or claim?** The wording can’t tell them apart: “Every dog is an animal” could be either. The place has to decide. In the world file it’s assumed and read before anything else, and in a document it’s a claim to check. A claim that repeats a declaration always passes, so it should be reported as assumed, not verified. A wrong declaration can hide a real problem, so logs should be checked against the declarations as well.

**What this means for “it”.** The rule counts earlier things, not sorts, and each one falls into one of three groups:

| The earlier thing | When | Example, if the verb takes a cat |
| --- | --- | --- |
| Fits | Its sort is the verb’s sort or below it | a cat |
| Can’t fit | The two sorts are declared separate | a dog, after “No dog is a cat” |
| Might fit | Neither is known | an animal, or a dog with nothing declared |

I suggest counting “might fit” as a candidate, so the sentence is refused until someone declares more or names the thing. Separation only helps to rule things out. If the verb takes any animal, an earlier dog and an earlier cat both fit, and “it” is refused even though no dog is a cat.

**Still open:**

- Can “the animal” refer back to “a dog”? Today “the N” needs the same noun.
- Should sorts with no declared link count as separate? In the prototype all sorts are separate, because it has no subsorts.
- Only story files check what a verb applies to, by exact kind. Elsewhere the parser accepts “The server must answer every deploy”, so that check has to come first. It does check that a time phrase goes with something that has a time, that only a state such as maintenance can have things happen during it, and that “the request of the answer” names what an answer is about.

## Grammar and meaning

This is the core of the fragment, simplified from the prototype’s 104 rules. Labeled forms and the forms for stories are left out:

```
Claim  → Main . | When a N Vi , Main . | There is a N X such that Main .
       | During every N , Main . | There is a N during which Main .
Main   → (every N' | Def) must VP          positive claims
       | (exactly|at most|at least) n N' must VP-without-every
       | Def must not VP-any               negative claims
       | no N may VP-any
VP     → V Obj Adv*  |  be V-ed by Obj Adv*
Obj    → every N' | a N' | no N | (exactly|at most|at least) n N' | Def
N'     → N | N that has (a N | Def) | N that arrives Time
Def    → the N | the Function of the N | X
Point  → Def | the start of Def | the end of Def
Time   → within D after Point | during a N | outside every N
Adv    → within D after Point | during a N | (exactly|at most|at least) n times
       | , (exactly|at most|at least) n times in that period
       | (exactly|at most|at least) n times in total , Time
       | , each N Time | , each N arriving Time
```

The semantics follows [Champollion (2015)](https://archive.nyu.edu/bitstream/2451/34277/2/Champollion%202015i.pdf): a verb denotes a set of event sets and carries its own ∃e. The event quantifier then always takes lowest scope, and every NP, negation and adverb composes by plain function application.

Types are e and t, with events as a sort of e. A derivation, as the prototype prints it:

```
answer                 ⟨⟨e,t⟩,t⟩   λf. ∃a:answer. f(a)
every request          ⟨⟨e,t⟩,t⟩   λP. ∀r:request. P(r)
OF (object role)                   λQ. λV. λf. Q(λx. V(λe. of(e) = x ∧ f(e)))
within 200 ms after the request    λV. λf. V(λe. 0 ≤ τ(e) − τ(the.request) ≤ 200 ∧ f(e))

answer every request within 200 ms after the request
                       ⟨⟨e,t⟩,t⟩   λf. ∀r:request. ∃a:answer.
                                     0 ≤ τ(a) − τ(the.request) ≤ 200 ∧ of(a) = r ∧ f(a)
+ the server, + closure λe.⊤       t
  ∀r:request. ∃a:answer. 0 ≤ τ(a) − τ(r) ≤ 200 ∧ of(a) = r ∧ by(a) = server
```

**The weak spot:** “the request” is resolved after β-reduction, by looking up the one enclosing binder of that sort. That matches DRT accessibility, but it isn’t strictly compositional. Compositional DRT would fix this at the cost of heavier types.

## Word forms

Number and person endings never add meaning in Meaninglore. Agreement only turns a wrong form into an error, and time always comes from an explicit phrase.

### What the prototype does

| Form | Where it’s accepted | Refused |
| --- | --- | --- |
| Bare verb | After “must”, “must not” or “may”: “must answer” | “must answers” |
| Verb with -s | “When a request **fails**”, and the relations “has” and “covers” | “The server answers every request” |
| Participle | After “be”: “must be answered by” | “must answered” |
| Past and perfect | Nowhere | “answered”, “has answered”, “failed” |
| Plural noun | After a number other than 1: “at least 2 requests” | “every requests”, “No servers may …” |
| Singular noun | After “every”, “a”, “any”, “no”, “the” or the number 1 | “at least 2 request”, “at most 1 requests” |

**Little agreement is needed.** Main claims use “must”, so the verb stays bare whatever the subject: “every server must answer”, “at least 2 servers must answer”.

**All forms are listed by hand.** Each verb has its -s form, its participle and its event noun, and plurals have a table of their own.

**One form can be two words.** “Answers” is a verb or a plural noun, and “log” is a verb or a noun. The prototype decides by the word before it, so a determiner or a number means noun. The grammar could do this without that rule: none of the parser’s 501 states accepts both a noun and a verb next.

### Proposed: one entry per word

**Status:** not adopted or built. I tried the spelling rules in a small script.

- **List each word once,** as its base form, and make the regular forms by rule: “retry” gives “retries” and “retried”. The rules matched all 20 regular forms in the prototype’s lists.
- **List irregular forms by hand,** such as “send, sent”. Some regular verbs need it too. The rules turn “commit” into “commited”, because doubling the consonant depends on stress, which spelling doesn’t show.
- **Show the author every generated form** when a word is added, so a wrong one is caught there.
- **List event nouns by hand.** “Fail” gives “failure”, “approve” gives “approval” and “retry” gives “retry”, so no rule covers them.
- **Report shared forms.** When a new word shares a form with an old one, check that the grammar still never accepts both in the same place, and refuse the word if it does.
- **Allow entries of several words.** “Service dog” and “health check” in the sort hierarchy need this. The prototype only takes single words.
- **Stay timeless.** No past, perfect or progressive forms. “After the failure” and “during a maintenance” carry the time instead.

**Still open:** whether to accept a plain present such as “The server answers every request within 200 ms after the request”. It reads naturally, but it could be a description or a requirement, and “must” settles that.

## What a syntactic theory would add

Structure matters here, but parsing doesn’t. The grammar is LR(1), so a standard parser finds the one tree in linear time. A theory can still give fewer rules, better coverage and a way to detect the readings Meaninglore refuses.

**Recommendation:** take finite features from the HPSG family, keep the categorial habit of letting types drive meaning, and leave Minimalism and X-bar out of the engine.

| Framework | What it would add | What it would cost | Verdict |
| --- | --- | --- | --- |
| X-bar theory | Separates complements from adjuncts: an object is selected, a time phrase is adjoined | Constrains tree shape only, with nothing on scope or meaning | Use the distinction, not the schema |
| Minimalist Program | One account of movement, scope and agreement across languages | Covert movement supplies the extra scope readings Meaninglore bans. Formal versions are [as powerful as multiple context-free grammars](https://linguistics.ucla.edu/people/stabler/Stabler10-Recurs.pdf), with parsing at [O(n^(2k+5)) in the worst case](https://www.pure.ed.ac.uk/ws/portalfiles/portal/97159477/On_the_Computational_Complexity_STANOJEVIC_DoA060519_AFV.pdf), where k counts the kinds of movement | Skip |
| HPSG, and GPSG before it | States each restriction once, as a feature | Full feature structures are unbounded, so the LR(1) check would no longer apply | Take a small, finite feature set |
| Categorial grammar (CCG, type-logical) | A word’s category mirrors its semantic type, so new vocabulary needs no new rules | CCG derives one meaning several ways, though [Eisner’s normal form](https://aclanthology.org/P96-1011.pdf) keeps one parse per reading | Closest to the semantics; the best frame for a paper |
| Grammatical Framework | Splits meaning trees from wording, which gives readback and other languages | A GF grammar [can still be ambiguous](https://aclanthology.org/www.mt-archive.info/CNL-2010-Ranta.pdf), and it has [no particular support for anaphora](https://ar5iv.arxiv.org/html/1211.3643) | Take the split |

**Why movement buys nothing yet.** Meaninglore bans inverse scope, and its passives and subject relatives are plain rules. Minimalist grammars without remnant movement [define only context-free languages](https://linguistics.ucla.edu/people/stabler/Stabler10-Recurs.pdf), which is what Meaninglore already is.

**What features bought in a test.** I restated the grammar with one feature that says which determiners a position allows: any, all but “every”, or only those under negation.

- This was the first grammar, before labels and the four adopted rules. It needs 37 rule schemas instead of 48 rules. They expand to 54 plain rules with no LR(1) conflict, and generate the same 12,001 strings of up to 20 tokens.
- It exposed a hole. The hand-written grammar rejects “No request may be answered by the server”, because I never wrote the negative passive.
- Closing holes like that added 579 strings and no ambiguity. Their meaning rules aren’t written yet.

**Where structure does bite.** “Every request that the client retries” needs one gap, and the grammar stays unambiguous. Allow a time phrase inside the relative clause and this sentence has two trees:

```
The server must answer every request that the client retries within 200 ms after the request.
  [answer [every request that the client retries] within 200 ms …]
  [answer every request that the client [retries within 200 ms …]]
```

Every framework above would describe both trees. None would choose between them, so the ban on time phrases in relative clauses has to stay.

**The best use of a broad grammar is as a checker.** The [English Resource Grammar](https://delph-in.github.io/docs/erg/ErgTop/) is an MIT-licensed HPSG grammar of English. Its output, [Minimal Recursion Semantics](https://www.cl.cam.ac.uk/~aac10/papers/mrs.pdf), leaves scope open and lets a separate step list the readings. Run on a sentence Meaninglore refuses, it could supply the readings for the rewrites. It can’t be the core: in one test it averaged [64 analyses per sentence](https://faculty.washington.edu/ebender/papers/lrec04.pdf) of 10 to 20 words. I haven’t run it.

**For a paper,** Shan’s [type-logical account of polarity](https://ar5iv.labs.arxiv.org/html/cs/0404007) is worth reading first. It ties scope to linear order and explains why “any” usually has to follow its licensor. Meaninglore’s left-to-right scope and its “any” rule do the same by stipulation.

A richer theory starts to pay once Meaninglore needs coordination with ellipsis, longer dependencies or a second language.

## Which logic

First-order logic over timed events is the best fit, because system claims need identity (*whose* answer), counting and time together.

| Target | Fits | Trouble | Use |
| --- | --- | --- | --- |
| First-order logic with events and timestamps | Identity, counting, deadlines; runs directly on a log | Undecidable in general, so checks are bounded | Recommended core |
| Temporal logic (LTL, MTL) | Ordering and deadlines; mature model checkers | Propositional versions can’t say which request an answer belongs to | Export target for claims that fit |
| Deontic logic | “must”, “may”, exceptions | Standard deontic logic makes [a duty and its fallback inconsistent](https://webspace.science.uu.nl/~prakk101/pubs/DyadicCTD.pdf) | Avoid as an operator |

So “must” is a label on the claim, not an operator inside it. Each history is judged against each claim separately. If the server misses a deadline and then sends the required alert, the report says the first claim failed and the second held.

**What a story changes.** The logic can stay first-order. A lasting fact becomes a relation with a time in it, and “know” is one of those facts, not a modal operator. The new part is the assumption that nothing changes without an event. That is a default, and a new event can undo a conclusion. The prototype keeps it out of the sentences and applies it only to a finished list of scenes, where “no event did this” can be looked up. A log could work the same way.

**Decidability, plainly:**

- First-order logic is undecidable in general, and a first-order deontic logic built for business rules [inherits undecidability](https://www.inf.unibz.it/~franconi/papers/cilc_fullpaper.pdf), with decidable fragments.
- [EPR](https://arxiv.org/pdf/1710.07191) is decidable, and stays so when the quantifier alternations between sorts form no cycle. It has no arithmetic, so claims with deadlines fall outside it.
- MTL over finite timed words is [decidable but non-primitive recursive](https://arxiv.org/abs/cs/0702120).

Meaninglore should therefore report the bound it checked, never a bare “verified”.

## How checking works

Each claim should carry the strongest check it has actually passed. A pass means something different in each row.

| Check | Question it answers | What a pass doesn’t show | Tried here |
| --- | --- | --- | --- |
| Consistency | Can all the claims hold at once? | That they still can when something happens | Yes, with Z3 |
| Trap search | Can outside events force a violation? | That a real server could comply: the search lets it know the future, up to a small number of events | Yes, with Z3 |
| Log check | Did this run break a claim? | Anything about other runs; without a deadline, a finite log can’t refute “eventually” | Yes, on toy logs |
| Generated tests | Does the code break it on random inputs? | Absence of bugs | No |
| Model checking | Does a design model satisfy it? | That the code matches the model | No |
| Proof about code | Does it hold for every input? | That the world file is right | No |
| Story check | Is everything true that each event and rule needs, at the moment it happens? | That the world file lists every need and effect | Yes, on made-up scenes |

A claim also needs a **vacuous** status. With an empty log the 200 ms claim passes, because there was no request to answer.

**What grounds a word.** The world file ties each noun to something observable and says who controls it. Trap search depends on that last part. A sketch, not yet implemented as a file format:

```
event request      from log "http.request"   time ts   sender: client   by the environment
event answer       from log "http.response"  time ts   of: request      by the server
state maintenance  from log "maint.start" to "maint.end"                by the environment
```

This mapping is trusted input. If it’s wrong, every verdict is about the wrong thing. TLA+ users hit the same gap: checking real traces against specs turned up [steps that were atomic in the spec but split in the code](https://arxiv.org/html/2404.16075v2).

## Four more claims, end to end

### Retries against backoff

“Clients should retry failed requests up to three times within 10 seconds” leaves open:

- whether three is a limit or a duty
- whether it counts retries or total attempts
- whether it is per request or per client
- whether all the retries must fit in the 10 seconds

One controlled version, beside a backoff rule from another page:

```
When a request fails, the sender of the request must retry the request
within 10 s after the failure, exactly 3 times in that period.
  ∀r:request. ∀f:failure. of(f) = r →
    #{r2:retry | 0 ≤ τ(r2) − τ(f) ≤ 10000 ∧ of(r2) = r ∧ by(r2) = sender(r)} = 3

Every 2 retries of the same request must be at least 6 s apart.
  ∀r:retry. ∀r2:retry. r ≠ r2 ∧ of(r) = of(r2) → |τ(r) − τ(r2)| ≥ 6000
```

**Result:** one failure is a trap, since three retries 6 s apart need 12 s. At 5 s apart it passes, and so does “at most 3 times in that period”. “In that period” matters: a fourth retry after 10 s is allowed. To forbid it, the claim would say “exactly 3 times in total, within 10 s after the failure”.

### Who approves a deploy

“An admin must approve every deploy” can mean any admin each time, or one admin for all of them. The prototype rejects it. The two rewrites differ:

```
Every deploy must be approved by an admin.
  ∀d:deploy. ∃a:admin. ∃a2:approval. by(a2) = a ∧ of(a2) = d

There is an admin X such that X must approve every deploy.
  ∃X:admin. ∀d:deploy. ∃a:approval. of(a) = d ∧ by(a) = X
```

**Result:** on a log where Ana approves one deploy and Bo the other, the first holds and the second fails.

### Token alignment in a text normalizer

```
Every token must be covered by exactly 1 span.
  ∀t:token. #{s:span | covers(s, t)} = 1
```

**Result:** on a made-up alignment of “Dr. Li owes $5” where two spans cover “$5”, the check returns the token “$5”. Claims like this have no time in them, so they suit unit tests and generated inputs.

### A latency claim against a log

The 200 ms claim ran on three requests answered after 120, 240 and 200 ms. It returned the second request. The third passes because the window includes its end.

## Checking a story

Meaninglore can check what happens and when, and what is true at a given moment, such as who knows what. The second part, facts that last, was added to the prototype on Dec 24, 2026.

### Rules about events

These needed no new grammar, only a word list for the story and “day” as a unit of time.

- **What may happen:** “No character may visit any town during any siege.”
- **Counts and spacing:** “Every 2 visits of the same town must be at least 2 days apart.”

### What a story needs, and what is built

| Need | Now |
| --- | --- |
| Facts that last | Built |
| Who knows what | Built: “know” is a lasting fact about a person and a thing |
| Order without a clock | Built: “must come after a …” |
| Causes | Built: a line that states a change with no event behind it is reported |
| A view of one moment | Built: ask what is true at the end of any scene |
| False beliefs | Not built |
| Optional scenes | Not built |
| Names for people and places | Only “the” and one word |

Most of this isn’t special to stories. Software documentation also has facts that last, and things that must come first.

### Facts that last

**The rule:** a fact starts when an event starts it, and it holds until an event ends it. Nothing changes otherwise. This is the core of the [event calculus](https://www.doc.ic.ac.uk/%7Empsha/ECExplained.pdf), which was made for this problem.

A story file has the words, the starting facts, the rules and the scenes. This is a whole one, with made-up scenes:

```
THINGS
character / characters: the apprentice, the baker
clue / clues: the riddle

FACTS
know / knows: character knows clue

EVENTS
explain / explains / explained / explanation: character explains clue
tell / tells / told / telling: teller (character) tells clue to listener (character)
    needs   the teller knows the clue
    starts  the listener knows the clue
forget / forgets / forgotten / forgetting: character forgets clue
    ends    the character knows the clue

START
At the start, the baker knows the riddle.

RULES
When the apprentice explains a clue, the apprentice must already know the clue.

SCENES
4  the apprentice explains the riddle
6  the baker tells the riddle to the apprentice
7  the apprentice forgets the riddle
8  the apprentice explains the riddle
```

The checker reports:

```
GAP            scene 4, the apprentice explains the riddle: rule 1 needs
               “the apprentice knows the riddle”, which is first true from scene 6
CONTRADICTION  scene 8, the apprentice explains the riddle: rule 1 needs
               “the apprentice knows the riddle”, which ended in scene 7
```

Without the starting fact there is a third report: in scene 6 the baker tells a riddle that nothing says they know.

**A need can go in two places.** If it’s part of what the word means, put it in the word list: “needs the character knows the clue” under “explain” covers every character. If it’s true only of this story, write it as a rule. The example gives the same two reports either way.

**How the checker reads a story:**

- A need is judged just before its event. An event whose need fails still takes effect, so one hole isn’t reported again in every later scene.
- Events in one scene happen in the order listed.
- If one event ends and starts the same fact, the ending comes first.
- A scene line can also state a fact, such as “the harbor does not have the bridge”. It changes nothing. The checker compares it with what the events so far make true.
- Each word takes one kind of thing. “The apprentice forgets the baker” is refused, because “forget” takes a clue.

### Rules about facts

```
When the apprentice explains a clue, the apprentice must already know the clue.
  ∀c:clue. ∀e:explanation. by(e) = apprentice ∧ of(e) = c → knows(apprentice, c) at τ(e)

Every explanation must come after a finding of the same clue.
  ∀e:explanation. ∃f:finding. τ(f) < τ(e) ∧ of(e) = of(f)

When a user opens an account, the account must not already be locked.
At every moment, every character must be in at most 1 room.
```

- **“Already” needs a moment.** “The apprentice must already know the clue” is refused alone, because nothing says when.
- **No “before a”.** Read left to right, “No explanation may come before a finding” gets it wrong twice. It passes a story where the clue is explained and never found, and it fails one where the clue is found twice and explained in between. “Must come after a” has neither problem.
- **Order alone isn’t enough once facts can end.** If someone finds a clue, forgets it and then explains it, “must come after a finding” passes and “must already know” fails.

### Three kinds of report

- **Gap:** something is needed and has never been true so far. The story is missing a scene, or has one too late.
- **Contradiction:** something is needed, but an earlier event made it otherwise. The report names that scene.
- **Broken rule:** any other rule fails, such as one person in two rooms, or an event that came too early.

### The same thing for software

“The account is locked” is a lasting fact too. With an event that locks, one that unlocks and the rule above, five steps are enough to show it: opening the account passes before the lock, fails as a contradiction while it’s locked, and passes again after the unlock. A second unlock is also reported, because unlocking needs the account to be locked.

### How it was tested

- **Separate answer key:** another Claude agent wrote the expected reports from a page of rules, without seeing the checker. On 60,000 random stories, every report agreed, and so did every list of what was true at the end of a scene.
- **Planted errors:** all 15 were caught. Two of them needed stories worked out by hand, because the random ones never reach that case.
- **One parse:** the grammar now has 104 rules and still no LR(1) conflict. The five adopted rules still refuse the same sentences.

### Still open

- **False beliefs.** “Know” covers true facts only. “Believe” has to be kept apart from what’s true.
- **Optional scenes.** Each one doubles the paths, so 20 of them give about a million. Checking every path one by one won’t scale.
- **Deliberate mysteries.** The writer needs a way to mark a gap as intended, and to say which scene must close it.
- **The solver.** Trap search doesn’t know lasting facts yet, so it can’t ask whether a player’s choices could force a hole.
- **Effects are trusted.** If the word list forgets that burning ends a record, the check stays quiet.

## Testing the meaning rules on random histories

The meaning rules matched a separate answer key on every history tried. The test still found two bugs in the checkers and sentence patterns that kept two readings, one of them in this draft’s first example at the time. Those patterns are now refused.

This borrows FRET’s method. I wrote 33 sentences that between them used all 48 rules of the first grammar. Random small histories then placed events right at the edges of each deadline. The expected answers came from a separate Claude agent that was given only the sentences and the reading rules, and told not to open the prototype.

| What was compared | Size | Result |
| --- | --- | --- |
| Log checker against the answer key | 660,000 verdicts | All agree, after one fix: it crashed on “at least 20 ms after” |
| Solver against the answer key | 66,000 verdicts | All agree, after one fix: it couldn’t read “has” or “covered by” |
| Planted wrong rules, such as reversed scope or a missing end point | 19 | All 19 caught |

Neither bug touched the results above, because each of those claims had run in the checker that worked.

**Rerun on the adopted grammar (Dec 24, 2026).** The test now has 54 sentences that use all 75 rules. Eight of the first 33 were reworded, each to the reading the answer key had given it, and 21 are new. All 1,134,000 log-checker verdicts and 40,500 solver verdicts agree, and all 19 planted errors are still caught. The 21 new sentences were compared with checks I wrote by hand, which is weaker than the separate agent’s key.

**Rerun after facts that last were added (Dec 24, 2026).** With five more sentences, for “must come after”, all 1,062,000 log-checker verdicts and 35,400 solver verdicts agree. The planted errors are all still caught.

**Where the English had two readings.** The agent listed every sentence the reading rules left open. The figures show how often the other reading changes the verdict on random histories, which says how different the readings are and not how often real systems would hit it.

- **“Must not answer any request during any maintenance” (11%):** it’s open whether the answer or the request falls in the maintenance. The first grammar always took the answer. A reader may not.
- **“Log every request within 200 ms after the request exactly 1 time” (10%):** one log on time, or one log in all, and on time.
- **“Answer at least 2 requests during a maintenance” (under 0.1%):** both in one maintenance, or in any. These histories rarely had two answers during maintenance, so the low figure says little.

**The fix:** treat these like the risky scope orders and refuse them. The first two steps below were adopted on Dec 24, 2026, and the next section gives the full rules. The third is still to do.

- Refuse “during” straight after a noun that has a time of its own, and put it first: “During every maintenance, the server must not answer any request.”
- Make the count say what it covers: “exactly 1 time in total” or “exactly 1 time in that period”.
- Write down the reading rules for “a”, “any” and “no” as an object. The agent had to guess all three.

**What this doesn’t show:** the key and the prototype follow the same reading rules, so a rule that misdescribes English would pass. Only readers can test that.

## Adopted: saying which reading you mean

**Status:** adopted on Dec 24, 2026. The labels, the shorthand and the five rules below are in the prototype’s main grammar. Pins, at the end of this section, are still a proposal.

In “must not answer any request during any maintenance”, the time phrase can attach to the request or to the answer. The fix is to make the binding site visible. A label does that: it’s an index written into the sentence.

### Labels, and shorthand for them

A thing gets a label after its noun: “any request X such that X …”. An action has no noun to label, so it can get one: “with an answer X such that X happens …”. A phrase at the front of the sentence always belongs to the action. The shorthand says the same with fewer symbols.

| Reading | Shorthand | Labeled form |
| --- | --- | --- |
| No answers while maintenance is on | During every maintenance, the server must not answer any request. | For every maintenance X, during X, the server must not answer any request. |
| Requests that arrive in maintenance are never answered | The server must not answer any request that arrives during any maintenance. | The server must not answer any request X such that X arrives during any maintenance. |
| Two answers in one maintenance | There is a maintenance during which the server must answer at least 2 requests. | There is a maintenance X such that during X, the server must answer at least 2 requests. |
| Two answers, each in some maintenance | The server must answer at least 2 requests, each answer during a maintenance. | None |
| Two answered requests that arrived in one maintenance | None | There is a maintenance X such that the server must answer at least 2 requests that arrive during X. |
| Two answered requests, each arriving in some maintenance | The server must answer at least 2 requests, each request arriving during a maintenance. | None |
| One log on time, later logs allowed | The server must log every request within 200 ms after the request, exactly 1 time in that period. | None |
| One log ever, and on time | The server must log every request exactly 1 time in total, within 200 ms after the request. | None |

### What labels can’t do

- **A label says which thing, not what the phrase attaches to.** “There is a maintenance X such that the server must answer at least 2 requests during X” fixes the maintenance, but “during X” can still describe the requests or the answers. Position has to settle that.
- **They don’t settle counts.** That takes fixed words: “in total”, “in that period” and “each” followed by the noun.
- **They read like code.** A blind reader rated all five sentences with an X “like code”, and none of the others. I suggest shorthand for writing, and labels for error messages and the one reading above that has no shorthand.

### The five rules: what is refused

- **A time phrase straight after a noun that has a time of its own**, unless it’s measured from that same noun. “Every request within 200 ms after the request” stays, because a request can’t usefully be timed from itself. So does a phrase after “the request”, which already picks out one request.
- **A count beside a time limit**, in either order, without “in total” or “in that period”. “At least” before the limit is fine.
- **A count with “during a maintenance”**, which can mean one maintenance or several.
- **“Within 10 s after …” in front of “must not”**, which can sound like a deadline for stopping. The replacement is “during the 10 s after …”.
- **“After” something that lasts**, such as “within 10 s after the maintenance” or “must come after a maintenance”, which can count from the end or from the start. The refusal offers “after the end of the maintenance” first, then “after the start of the maintenance”. An event such as a failure has one time, so “after the failure” stays.

Labels don’t get around these rules: “within 10 s after X” is treated like “within 10 s after the request”. When a sentence leaves two choices open, the refusal offers a rewrite for each combination.

One more check isn’t about two readings. A “When” sentence that asks for something to be done has to say when to do it. “When a request fails, the server must log every request that arrives during a maintenance” is refused, because its only time phrase describes the requests. Prohibitions and upper limits don’t need a deadline.

The first rule also removes an inconsistency. In the same position, the first grammar gave “outside every maintenance” to the request and “during any maintenance” to the answer. The rule also catches a case the earlier test missed: “When a deploy fails, the server must not answer any request within 10 s after the failure.”

Each refusal names every reading and offers a rewrite for it, and every rewrite is itself accepted. If nothing accepted says a reading, the refusal gives the reason:

```
“during any maintenance” can describe the request or the answer.
  during → answer:   During every maintenance, the server must not answer any request.
  during → request:  The server must not answer any request that arrives during any maintenance.
```

### Results

- **One parse:** with these forms added, the grammar had 75 rules and no LR(1) conflict.
- **Right reading:** 19 new sentences matched a separate hand-written check of their reading on all 40,000 random histories.
- **Same formula:** wherever the table has both a shorthand and a labeled form, the two compile to the same formula.
- **Cost:** 8 of the 33 earlier test sentences are refused, and the other 25 keep their formulas. This draft’s first example and its retry rule were among the 8, and are now reworded. Both give the same results as before.
- **Blind reading:** two separate Claude agents listed every reading they could find in 32 different sentences, without seeing the grammar. That ruled out four wordings:
  - “during the same maintenance” can point back to one mentioned earlier
  - “2 requests, each during a maintenance” can mean the requests or the answers
  - “2 requests that arrive during a maintenance” can mean one maintenance or several
  - “exactly 1 time within 200 ms”, my earlier fix, can still mean one log ever
- **What’s left:** “each answer during a maintenance” has a weaker second reading, that no answer may fall outside maintenance. A reader may also assume that “must not answer any request that arrives during any maintenance” stops applying when the maintenance ends. Only people can settle how much that matters.

### Proposed: pins for text you can’t reword

**Status:** a proposal, not adopted. I only tried it on the patterns above.

Labels change the sentence. For existing documentation that has to stay as it is, a pin beside the sentence can settle the choice instead:

```
The server must not answer any request during any maintenance.
  pin: during → answer

The server must answer at least 2 requests during a maintenance.
  pin: during → request
  pin: maintenance: one
```

- **Pin each choice, not the whole reading.** This keeps a sentence with many branching points from blowing up. Four two-way choices make 16 readings but need only four pins. Four quantifiers can be ordered 24 ways, but one pin can list the order.
- **Pin by content, not by number.** “Reading 7 of 16” means nothing to a reader and can shift when the grammar changes. A pin that no longer fits its sentence should fail.
- **Set a limit.** I suggest two pins per sentence. A sentence that needs more should become two sentences.

**The risk:** someone who reads only the sentence never sees the pin. Reports should show the reworded sentence beside the original, and new text should use the wordings above instead.

**What it would take:** the checker has to know every choice in a sentence, and today’s parser finds one tree or refuses.

- **For the refused patterns, that’s nearly free.** The error already lists the choices, so a pin picks one. In a small trial, a pin gave the same formula as the matching rewrite, a missing pin was reported as still open, and a pin that didn’t fit failed.
- **For ordinary English, it needs a broad grammar** such as the English Resource Grammar, plus a step that turns its many analyses into a few choices. I haven’t tried that. If the grammar misses a reading, nobody is asked about it.

## What exists already

Most of the parts exist. In the systems below, I didn’t find one that refuses risky English, gives a compositional semantics and checks the same sentence against a solver and a log. This was a targeted read, not a full survey.

| System | What it does | How Meaninglore differs |
| --- | --- | --- |
| [Attempto Controlled English](https://attempto.ifi.uzh.ch/site/docs/ace_interpretationrules.html) | Broad English to logic; settles ambiguity by fixed rules, such as scope by textual position | Refuses where the rule and the usual reading part ways |
| [PENG ASP](https://ijcai.org/proceedings/2020/773.md) | English to answer set programs and back without loss | Would borrow the round trip (not built yet); adds time and logs |
| [Logical English](https://www.doc.ic.ac.uk/~rak/papers/LPOP.pdf) | Sugar for logic programs, with no pronouns or plurals | Same restraint, different target |
| [FRET](https://ntrs.nasa.gov/api/citations/20200001989/downloads/20200001989.pdf) (NASA) | Six-field requirements to metric temporal logic; semantics [proved equivalent in PVS](https://arxiv.org/abs/2201.03641v1) | Quantifies over individual requests; makes a missing deadline an error where FRET defaults to “eventually” |
| [EARS](https://en.wikipedia.org/wiki/Easy_Approach_to_Requirements_Syntax) | Templates with While, When, If and shall | Adds a formal meaning |
| [Pattern catalog](https://ar5iv.arxiv.org/html/2211.03817) | Fixed English templates mapped to timed logics | Composes sentences instead of filling templates |
| [Gordon and Matskevich](https://arxiv.org/pdf/2310.03885) | Categorial grammar inside Lean; sentences become propositions | Closest on semantics; Meaninglore aims at running systems |
| [Real-time consistency](https://arxiv.org/pdf/2007.01014) | Finds requirement sets that doom a run before it fails | The established idea behind trap search |
| [Kiro requirements analysis](https://kiro.dev/blog/deep-spec-analysis/) | A model formalizes EARS several times, measures disagreement, then an SMT solver looks for conflicts | The parser decides, so the same sentence always gets the same formula |
| [Bedrock Automated Reasoning](https://docs.aws.amazon.com/bedrock/latest/userguide/automated-reasoning-checks-concepts.html) | Models translate text to rules; a solver checks claims | Handles quantifiers and time, not only flat variables |
| [StoCk](https://tdl-ir.tdl.org/handle/2152/41455), for game storylines | Checks branching plots with the SPIN model checker, from a storyline language of its own | States the rules as English sentences, but can’t follow branches yet |
| [Story Validator](https://zenodo.org/record/5472960) | Walks every path of a Twine story and reports dead ends, unreachable passages and how variables change | Checks what each scene needs to be true, such as who knows what, but can’t follow paths yet |

**The real competitor is Kiro’s approach.** It gets much of the benefit without asking anyone to learn a language. Meaninglore has to win on two things: the documentation itself is the spec, and its meaning never depends on a model.

Kuhn’s [survey of controlled languages](https://arxiv.org/pdf/1507.01701) also carries a warning. Across the languages it scored, expressiveness and simplicity were strongly negatively correlated (ρ = −0.82).

### What to borrow and what to leave

The three worth taking first are FRET’s way of testing its semantics, PENG’s predictive editor and Kiro’s two-option questions. Together they cover the draft’s weakest points: whether the meaning rules are right, whether people can write it, and how ordinary English gets in.

| System | Take | Leave |
| --- | --- | --- |
| FRET | Testing the semantics: generate histories, get expected answers from a separate oracle and compare | Fixed fields, and the silent default to “eventually” |
| PENG ASP | One grammar that reads and writes, for exact readback, and an [editor that offers only valid next words](https://arxiv.org/pdf/1408.0016) | Answer set programs as the target; deadlines and counts need a solver with arithmetic |
| Kiro requirements analysis | Asking the author to pick between two readings, and showing surprising scenarios | The model’s formula as the final word |
| Attempto Controlled English | Its published rules for which antecedents are reachable, and “each of” for distributive plurals | Pronouns that pick the most recent match, and the collective default for plurals |
| Real-time consistency | Its definition over unfinished runs, which would stop trap search from knowing the future, and growing the rule set step by step | Timed automata as the core, because they don’t track which request is which |
| Bedrock Automated Reasoning | Distinct verdicts such as valid, impossible and satisfiable, and a warning for text it couldn’t translate | Confidence thresholds, and flat variables without quantifiers |
| Gordon and Matskevich | Keeping each derivation as an object a proof assistant can check, and vocabulary defined next to the code | Lean’s instance search as the parser, since it can time out |
| EARS | While, When and If, which many engineers already know | Free text after “shall” |
| Pattern catalog | Its 58 patterns as a coverage checklist: can Meaninglore say each one? | The templates themselves |
| Logical English | “a” for the first mention and “the” afterwards, already in Meaninglore | Singular-only nouns, since claims need counts |

The FRET idea was the cheapest, so it came first. Its results are under “Testing the meaning rules on random histories”.

## Choices that are yours

The first two shape everything else.

1. **What happens to a risky sentence?** Refuse it and offer rewrites, accept it and show the reading, or apply a fixed rule silently. Decided so far: the five adopted rules refuse and offer rewrites. I recommend the same for the short list of flipped orders, and showing the reading for the rest, such as “every … exactly 1”. Refusing everything with a second reading would ban “every client has a token”.
2. **Which claims come first?** Timing and ordering rules checked for traps and against logs, or input and output claims about functions. I recommend timing rules, because that is where separate pages contradict each other unnoticed.
3. **Who writes the sentences?** I recommend that a model drafts from ordinary English, the parser accepts or refuses, and a person approves the result. People then need to read Meaninglore, not write it.
4. **Is “must” a label or an operator?** I recommend a label, for the reasons under “Which logic”. The cost is that no claim can nest one obligation inside another.
5. **How far to go with anaphora?** Meaninglore has “the N” and labels today. The open choice is whether to adopt the proposed rule for “it”, and how strict to make it. Compositional DRT is the more principled route if you want the semantics to stand up as a paper.
6. **What comes first for stories?** Facts that last are built. The next step is false beliefs or optional scenes. I recommend false beliefs.
7. **Adopt pins?** The clearer wordings are decided: adopted on Dec 24, 2026. Pins are still open. I recommend waiting until you have real documentation you can’t reword.

## A small first prototype

Build the parser, the trap search and a log checker, and try them on real documentation. Proposed scope:

- [ ] Pick one service or library and collect 30 sentences that make checkable claims.
- [ ] Rewrite them in Meaninglore and record which fail and why.
- [ ] Write its world file: at most 10 nouns and 10 verbs.
- [ ] Port the parser and typed semantics to Rust, with Z3 behind it and JSON logs as input.
- [ ] Make each rejection name the two readings and offer both rewrites.

**When to stop:** if fewer than half the sentences can be rewritten naturally, or no conflict or log failure turns up, the language isn’t earning its cost.

## What was tested

**Ran, in a small Python prototype with Z3:**

- The 104-rule grammar has an LR(1) table with no conflicts. A separate search over all 4,823 derivations of up to 14 tokens found no string derived twice. The first grammar, with 48 rules, passed the same search up to 20 tokens.
- The feature version was checked the same way: no LR(1) conflicts and no duplicate strings, with syntax only.
- The meaning rules matched the expected answers on random made-up histories, for 59 sentences. A separate agent wrote the answers for 33 of them, and I wrote the other 26. Together with the story tests they use all 104 rules.
- Every formula above was printed by the prototype, and each sentence’s meaning passed a type check. The derivation was relaid by hand to fit the page.
- The trap results are bounded: usually one request, one failure and one maintenance window. The maintenance example was also run with two of each.
- All logs were made up.
- The story check matched a separately written answer key on 60,000 random stories.
- The riddle example ran four ways, and the locked account once, all on scenes I made up.
- The labels, shorthand and five adopted rules run in the main grammar, on made-up histories. The five rules cover the patterns listed, not every sentence with two readings.

**Not tested:**

- Real documentation, real logs or real code.
- Labels, shorthand and pins with human readers or real documentation.
- A real story.
- The proposed rule for “it” and the proposed sort hierarchy, beyond a few small cases.
- Any row marked “No” or “Partly” above.
- Helpful rejections beyond the five adopted rules. Those name the readings, but others still say things like “unexpected ‘an’”.
- Whether people find the sentences natural, which is the largest open risk.
