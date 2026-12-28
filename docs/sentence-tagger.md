# Sentence tagger

`SentenceTagger` finds the lexical entries of a sentence and the counted words
that have no lexical entry. It works on any sentence, not only on Tatoeba
sentences. The section "Sentences that are not in Tatoeba" of
[dataset.md](dataset.md) holds the rules. This document tells how a Python
program calls the tagger.

## Requirements

- Python 3.15 or newer.
- The `vocabulary-dataset` package. It installs spaCy and the three spaCy
  models `es_core_news_sm`, `pt_core_news_sm` and `en_core_web_sm`, for `es`,
  `pt` and `en`. The spaCy authors publish the models on GitHub, and the
  install downloads them from there.
- The `lexical-entries.json` file of the language.

## Install

```sh
uv add "vocabulary-dataset @ git+https://github.com/pedro-fs-garcia/vocabulary-dataset@<reference>"
```

`<reference>` is a tag, a branch or a commit of this repository that contains
`sentence_tagger.py`.

## Get lexical-entries.json

A treatment run writes the file to `treated_data/<tag>/lexical-entries.json`.
A program that has no treated data downloads the release archive of the
language from the releases of the GitHub repository and extracts it. The file
is `<tag>/lexical-entries.json` in the archive.

## Call the tagger

`SentenceTagger(model_name, load_lexical_entries)` has two parameters.

| Parameter | Contents |
| --- | --- |
| `model_name` | The name of the spaCy model of the language |
| `load_lexical_entries` | A function with no parameters that returns the records of the lexical entries |

The tagger calls `load_lexical_entries` three times. Each call must return a new
iterator. `read_lexical_entries(path)` in `vocabulary_dataset.frequency`
returns the records of a `lexical-entries.json` file. Each record must have the
`lemma`, the `part_of_speech`, the `text` of each Form and the `source_gloss` of
each Sense.

Creating the tagger loads the spaCy model and the lexical entries. Create one
tagger for each language and use it for many sentences.

`lexical_entries_of_sentences(texts)` takes a list of strings. It returns a
list of `LexicalEntriesOfSentence`, with one item for each string, in the same
order. A string that has no lexical entry and no counted word gives two empty
lists.

| Field of `LexicalEntriesOfSentence` | Contents |
| --- | --- |
| `lexical_entries` | The lexical entries in the sentence. Each one is a dictionary with `lemma`, `part_of_speech`, `form`, `start`, `end` and `source_gloss`, as in `sentences.json` |
| `words_without_lexical_entry` | The counted words that match no lexical entry. Each one is a `WordWithoutLexicalEntry` with `form`, `start` and `end` |

`LexicalEntriesOfSentence` and `WordWithoutLexicalEntry` are in
`vocabulary_dataset.sentence_tagger`.

## Example

```python
from pathlib import Path

from vocabulary_dataset.frequency import read_lexical_entries
from vocabulary_dataset.sentence_tagger import SentenceTagger

lexical_entries_path = Path("es/lexical-entries.json")
tagger = SentenceTagger(
    "es_core_news_sm", lambda: read_lexical_entries(lexical_entries_path)
)
sentences = ["Lo entendí de una.", "Mi hermano compró zxqwv ayer."]
for sentence, result in zip(sentences, tagger.lexical_entries_of_sentences(sentences)):
    print(sentence)
    for lexical_entry in result.lexical_entries:
        print(
            lexical_entry["lemma"],
            lexical_entry["part_of_speech"],
            lexical_entry["form"],
        )
    for word in result.words_without_lexical_entry:
        print(word.form, word.start, word.end)
```
