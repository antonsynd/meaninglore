# Meaninglore 101

`index.html` is a one-file introduction. Open it in a browser. It loads two fonts from Google Fonts. The story on it is made up.

The other files are the runs behind every sentence and verdict on the page. They use the prototype's grammar unchanged and swap only the word list. They need `z3-solver`, because they import `check.py`:

```
python3 story.py ../prototype    # results.txt
python3 extra.py ../prototype    # results-extra.txt
```

To recheck the page after a grammar change, run `node list_sentences.js` (needs `jsdom`), which writes `sents.json`, and then `python3 check_page.py ../prototype`.

The page and its recorded runs are from before facts that last were added to the grammar. No verdict that runs without the solver has changed since, only the wording of a few errors. The page still lists facts that last and who knows what as not built.

[`STORY_GAPS.md`](STORY_GAPS.md) lists what checking a story still needed at that point.
