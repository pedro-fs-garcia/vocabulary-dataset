# Test conventions

- Implement every feature with test-driven development. First write a test for the behavior, run it and see it fail. Then write the code that makes it pass.
- A change that implements a feature includes its tests.
- A function with non-trivial treatment logic gets unit tests.
- A test never downloads from a dataset host. A test of a download serves small files from a local HTTP server, as `tests/test_download.py` does.
- A test builds the small dataset rows it needs in the test itself, never from `dump/` or `treated_data/`.
- One test reads `treated_data/`. It is `test_the_lexical_entries_are_those_of_sentences_json` in `tests/test_sentence_tagger.py`. It checks that `SentenceTagger` returns the same lexical entries as `sentences.json` for 500 sampled sentences of each language, so a difference between the tagger and the treatment shows. It skips a language when its treated files are absent. No other test reads `treated_data/`.
- Never leave out, skip or weaken a test because it fails. For a known bug or gap, write the test that exposes it, run it and report that it fails and why.
- Tests adapt to the design, never the reverse. Never change a signature, parameter or data source of the treatment code to make a test easier to write.
