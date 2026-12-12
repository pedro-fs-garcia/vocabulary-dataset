# Vocabulary data treatment

Treats the vocabulary datasets into files.

## Steps to run

### 1. Setup

```sh
uv sync
```

`uv sync` installs the dependencies, including the three spaCy models. The
project needs Python 3.15 or newer. The treatment downloads the datasets from
kaikki.org, GitHub (Open Multilingual Wordnet), OPUS and tatoeba.org, so it
needs network access and about 20 GB of free disk space, 16 GB for `dump/` and
4 GB for `treated_data/`. On the machine it was developed on, it used up to
about 11 GB of memory.

### 2. Treat the datasets

```sh
uv run vocabulary-data-treatment
```

The command downloads every dataset, checks the downloads against the pins in
`pinned-dump.toml`, and writes the files to `treated_data/`, with a copy of
`ATTRIBUTION.md`. Without the downloads it takes about 50 minutes on the
development machine, in three parts.

1. **Dictionary.** For each language it downloads the Kaikki dump and the OMW
   wordnets, and writes `lexical-entries.json`, `sense-synonyms.json` and the
   translations between Senses, as `sense-translations.json`.
2. **Frequency.** It downloads the OpenSubtitles corpus of each language, tags a
   sample of its sentences with spaCy, and writes `frequencies.json`. The
   tagged counts are cached in `dump/opensubtitles/`, so a rerun does not tag
   again.
3. **Sentences.** It downloads the Tatoeba export and writes
   `sentences.json` for the languages that have sentences, with the author of
   each sentence and translation.

Each language has its own directory, `treated_data/<tag>/`. A translation is
written in the directory of the language that sorts first of its two, so
`treated_data/en/` holds the English translations to Spanish and Portuguese, and
there is no `sense-translations.json` for Portuguese.

Downloads that are already in `dump/` are not downloaded again. The Tatoeba
export is pinned by its date, not by a checksum, so a download made on another
date can differ.

### 3. Review the files

The files in `treated_data/` are plain JSON and can be inspected. The
`.gitignore` leaves them and `dump/` out of git.

## Adding a language

1. Add a `[<tag>]` table with `url` and `sha256` to `pinned-dump.toml`.
2. Write a `LanguageProfile` for it, like `spanish.py`, and add it to
   `profiles.py`.

The treatment then writes `treated_data/<tag>/lexical-entries.json`, the
synonyms of the language and its translations to the other treated languages.

## Tests

```sh
uv run pytest
```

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
