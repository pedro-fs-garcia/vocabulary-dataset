# Vocabulary dataset for Spanish, Portuguese and English

This repository makes the vocabulary dataset, a lexical resource for Spanish,
Portuguese and English in JSON, under CC BY-SA 4.0. It downloads Wiktionary,
Open Multilingual Wordnet, OpenSubtitles and Tatoeba. It links all their data
to one set of lexical entries and Senses, which come from Wiktionary.

Each lexical entry has its lemma and its part of speech, as a Universal
Dependencies tag. It also has its inflected Forms, its Senses with their
glosses, its IPA pronunciations and its syllables. The other data refer to
these lexical entries and Senses.

- **Sense synonyms and Sense translations** pair Senses in one language and
  between two languages. They come from Wiktionary and Open Multilingual
  Wordnet.
- **Frequencies** rank each lexical entry by its count in a sample of film and
  TV subtitles from OpenSubtitles.
- **Sentences** are Spanish and Portuguese example sentences from Tatoeba. Each
  sentence gives its author, its translations and the lexical entries that it
  contains.

## Documentation

- [docs/sources.md](docs/sources.md) describes each source and the files that
  the treatment downloads.
- [docs/dataset.md](docs/dataset.md) describes the files of the dataset, the
  fields of each record and how the treatment makes each kind of data, with a
  real example of each record. It holds every rule about the data.
- [docs/sentence-tagger.md](docs/sentence-tagger.md) tells how a Python program
  in another project calls `SentenceTagger`.

## Steps to run

### 1. Setup

```sh
uv sync
```

`uv sync` installs the dependencies, including the three spaCy models. The
project needs Python 3.15 or newer. The treatment downloads the sources from
kaikki.org, GitHub (Open Multilingual Wordnet), OPUS and tatoeba.org, so it
needs network access and about 20 GB of free disk space, 16 GB for `dump/` and
4 GB for `treated_data/`. On the machine it was developed on, it used up to
about 11 GB of memory.

### 2. Run the treatment

```sh
uv run vocabulary-dataset
```

The command downloads every source, checks the downloads against the pins in
`pinned-dump.toml`, and writes the dataset to `treated_data/`, as
[docs/dataset.md](docs/dataset.md) describes. Without the time of the
downloads, it takes about 50 minutes on the development machine, in three
parts.

1. **Dictionary.** It downloads the Open Multilingual Wordnet release one time.
   For each language it downloads the Kaikki dump, and writes
   `lexical-entries.json`, `sense-synonyms.json` and the translations between
   Senses, as `sense-translations.json`.
2. **Frequency.** It downloads the OpenSubtitles corpus of each language, tags a
   sample of its sentences with spaCy, and writes `frequencies.json`. The
   tagged counts are cached in `dump/opensubtitles/`, so a rerun does not tag
   again.
3. **Sentences.** It downloads the Tatoeba export and writes `sentences.json`.

Downloads that are already in `dump/` are not downloaded again.

### 3. Write the release archives

```sh
uv run vocabulary-dataset-release-archives
```

The command writes one release archive for each language to `release/`, such
as `release/vocabulary-dataset-0.1.0-en.zip`. The version in the name comes
from `pyproject.toml`. Each release archive is a zip file. It holds the folder
of its language from `treated_data/`, `ATTRIBUTION.md` and
`treatment-report.json`.

## Finding the lexical entries of a sentence in another project

`SentenceTagger` finds the lexical entries of sentences that are not in
Tatoeba, and the counted words that match no lexical entry.
[docs/dataset.md](docs/dataset.md) states the rules.
[docs/sentence-tagger.md](docs/sentence-tagger.md) describes the parameters and
the result. The package needs Python 3.15 or newer, and it installs the three
spaCy models. Install it from a tag, a branch or a commit of this repository
that contains `sentence_tagger.py`.

```sh
uv add "vocabulary-dataset @ git+https://github.com/pedro-fs-garcia/vocabulary-dataset@<reference>"
```

The tagger needs the `lexical-entries.json` file of the language, from
`treated_data/` or from a release archive. It loads the spaCy model and the
lexical entries one time, so use one tagger for many sentences.

```python
from pathlib import Path

from vocabulary_dataset.frequency import read_lexical_entries
from vocabulary_dataset.sentence_tagger import SentenceTagger

tagger = SentenceTagger(
    "es_core_news_sm",
    lambda: read_lexical_entries(Path("treated_data/es/lexical-entries.json")),
)
result = tagger.lexical_entries_of_sentences(["Lo entendí de una"])[0]
result.lexical_entries
result.words_without_lexical_entry
```

The spaCy models are `es_core_news_sm`, `pt_core_news_sm` and
`en_core_web_sm`, for `es`, `pt` and `en`.

## Adding a language

1. Add a `[<tag>]` table to `pinned-dump.toml`, with the `url` and `sha256` of
   the Kaikki dump of the language.
2. Add an `[opensubtitles.<tag>]` table, with the `url` and `sha256` of the
   OpenSubtitles corpus, `sample_every` and the name of the spaCy `model`.
3. Add the spaCy model to the dependencies in `pyproject.toml`, as a direct
   reference with its URL, and run `uv sync`.
4. Add a `[tatoeba.<tag>]` table, with the Tatoeba language `code`, the `url`
   of its detailed sentence export and `has_sentences`.
5. Write a `LanguageProfile` for the language, like `spanish.py`, and add it to
   `profiles.py`.
6. Add the sources of the language, with their licenses and authors, to
   `ATTRIBUTION.md`.
7. Add the language to the rules in `docs/dataset.md` that name the languages.

Open Multilingual Wordnet 2.0 must have a wordnet for the language, in
`omw-<tag>/omw-<tag>.xml`.

## Tests

```sh
uv run pytest
```

One test compares `SentenceTagger` with 500 sampled sentences of the
`sentences.json` of each language in `treated_data/`. It skips a language when
the treated data of that language is absent. It takes about one minute when the
data is present.

## License

The code is licensed under the MIT License, in [LICENSE](LICENSE). The treated
data is licensed under CC BY-SA 4.0. [ATTRIBUTION.md](ATTRIBUTION.md) names its
sources, their licenses and their authors.

Some glosses in the tests come from Wiktionary, by the Wiktionary contributors,
and are licensed under [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
They are in `tests/test_conjunctions.py`, `tests/test_dump_relations.py`,
`tests/test_source_details.py`, `tests/test_treat_english.py`,
`tests/test_treat_omw.py`, `tests/test_treat_portuguese.py` and
`tests/test_treat_spanish.py`.

The examples in `docs/dataset.md` contain glosses from Wiktionary, by the
Wiktionary contributors, which are licensed under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). They also
contain Tatoeba sentences by lukaszpp and alexmarcelo, which are licensed under
[CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/).
