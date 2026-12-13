# Sources

The treatment reads four sources. This document tells what each source is and
which files the treatment downloads. [dataset.md](dataset.md) holds every rule
about what the treatment reads from these files and what it makes from them.
[ATTRIBUTION.md](../ATTRIBUTION.md) gives the license, the authors and the
citation of each source.

| Source | Files |
| --- | --- |
| Wiktionary, through Kaikki | One dump for each language |
| Open Multilingual Wordnet 2.0 | `omw-2.0.tar.xz` |
| OpenSubtitles v2018 | One corpus for each language |
| Tatoeba | One sentence export for each language, and `links.tar.bz2` |

[`pinned-dump.toml`](https://github.com/pedro-fs-garcia/vocabulary-dataset/blob/main/pinned-dump.toml)
in the code repository gives the URL of each download. It also gives a SHA-256
checksum for each Kaikki dump, each OpenSubtitles corpus and the Open
Multilingual Wordnet release, and the export date of Tatoeba. The treatment
keeps the downloads in the `dump/` directory of the code repository.

## Wiktionary

Wiktionary is a dictionary that its contributors write. Each language has its
own edition of Wiktionary, which writes its glosses in that language. An
edition also describes words of other languages.
[kaikki.org](https://kaikki.org) publishes the Wiktextract extractions of
Wiktionary. A Kaikki dump has one JSON row for each word, part of speech and
etymology of a Wiktionary page.

| Language | Wiktionary edition | Kaikki dump | Language of the glosses |
| --- | --- | --- | --- |
| Spanish | es.wiktionary.org | `es-extract.jsonl.gz` | Spanish |
| Portuguese | pt.wiktionary.org | `pt-extract.jsonl.gz` | Portuguese |
| English | en.wiktionary.org | `kaikki.org-dictionary-English.jsonl.gz` | English |

## Open Multilingual Wordnet 2.0

A wordnet groups the words of a language into synsets. A synset is a set of
words that share one meaning, often with a definition of that meaning. Open
Multilingual Wordnet publishes many wordnets in one format. It gives each
synset an Interlingual Index (ILI) identifier, so that synsets of different
languages with the same meaning have the same ILI.

The treatment downloads release v2.0, `omw-2.0.tar.xz`, from
[GitHub](https://github.com/omwn/omw-data/releases/tag/v2.0). These are the
wordnets of the three languages in the release.

| Language | File | Wordnet |
| --- | --- | --- |
| Spanish | `omw-es/omw-es.xml` | Multilingual Central Repository 3.0 |
| Portuguese | `omw-pt/omw-pt.xml` | OpenWN-PT |
| English | `omw-en/omw-en.xml` | Princeton WordNet 3.0 |

The ILIs come from the
[Collaborative Interlingual Index](https://github.com/globalwordnet/cili)
(CILI). The wordnet files contain them, so the treatment does not download
CILI.

## OpenSubtitles v2018

OpenSubtitles v2018 is a corpus of film and TV subtitles from
[opensubtitles.org](http://www.opensubtitles.org/), which
[OPUS](https://opus.nlpl.eu) publishes. The treatment downloads the monolingual
corpus of each language, `es.txt.gz`, `pt.txt.gz` and `en.txt.gz`. Each corpus
is plain text, with one sentence on each line.

## Tatoeba

[Tatoeba](https://tatoeba.org) is a collection of sentences and their
translations, which its contributors write. The treatment downloads these files
of the Tatoeba export.

| File | Contents |
| --- | --- |
| `spa_sentences_detailed.tsv.bz2` | The Spanish sentences |
| `por_sentences_detailed.tsv.bz2` | The Portuguese sentences |
| `eng_sentences_detailed.tsv.bz2` | The English sentences |
| `links.tar.bz2` | The pairs of sentence IDs that translate each other, for all languages |

Each line of a sentence file has the sentence ID, the language, the text, the
username of the author, the date of creation and the date of change. A username
of `\N` means that Tatoeba gives no author.

Tatoeba publishes only its latest export.
[`pinned-dump.toml`](https://github.com/pedro-fs-garcia/vocabulary-dataset/blob/main/pinned-dump.toml)
gives the date of the export that the treatment used, but a download on another
date can give different sentences.

## Tagging tools

The treatment tags the OpenSubtitles and Tatoeba sentences with the spaCy models
`es_core_news_sm`, `pt_core_news_sm` and `en_core_web_sm`, version 3.8.0. Each
model gives the part of speech and the lemma of each word. These models are
tools and not sources.
