# Attribution of the treated data

The treated data is the vocabulary dataset, a lexical resource for Spanish,
Portuguese and English. It contains lexical entries with their Forms, Senses,
pronunciations and syllables. It also contains pairs of synonym Senses, pairs
of translated Senses, the frequency of each lexical entry in subtitles, and
example sentences.

This file applies to the treated data, the JSON files that the treatment writes
into `treated_data/`. The code that does the treatment has its own license, the
MIT License.

## License

The treated data is licensed under the
[Creative Commons Attribution-ShareAlike 4.0 International License (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/).
It contains material from the sources below, which keep their licenses and
their authors.

## Changes to the source data

The treated data is not a copy of the sources. The treatment selects, changes
and links their data. [docs/dataset.md](docs/dataset.md) gives the sources of
each file and describes every change. The treated data and the repository of
the code both contain it.

## Wiktionary

The lexical entries come from the Spanish
([es.wiktionary.org](https://es.wiktionary.org)), Portuguese
([pt.wiktionary.org](https://pt.wiktionary.org)) and English
([en.wiktionary.org](https://en.wiktionary.org)) Wiktionary, by the Wiktionary
contributors. The authors of a lexical entry are in the history of the
Wiktionary page whose title is its lemma, such as
<https://es.wiktionary.org/wiki/billete>.

Wiktionary text is licensed under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/) and the GNU
Free Documentation License. The treated data uses CC BY-SA 4.0.

The treatment reads Wiktionary through the Wiktextract extractions that
[kaikki.org](https://kaikki.org) publishes.

> Tatu Ylonen. 2022. Wiktextract: Wiktionary as Machine-Readable Structured
> Data. In *Proceedings of the 13th Conference on Language Resources and
> Evaluation (LREC 2022)*, pages 1317–1325, Marseille.

## Open Multilingual Wordnet

The treatment uses the synsets of the Spanish, Portuguese and English wordnets
of [Open Multilingual Wordnet 2.0](https://github.com/omwn/omw-data/releases/tag/v2.0)
to pair synonym Senses and translated Senses.

> Francis Bond and Ryan Foster. 2013. Linking and extending an open
> multilingual wordnet. In *Proceedings of the 51st Annual Meeting of the
> Association for Computational Linguistics (ACL 2013)*, pages 1352–1362,
> Sofia.

| Wordnet | License | Citation |
| --- | --- | --- |
| Spanish, Multilingual Central Repository 3.0 | [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) | Aitor Gonzalez-Agirre, Egoitz Laparra and German Rigau. 2012. Multilingual Central Repository version 3.0: upgrading a very large lexical knowledge base. In *Proceedings of the 6th Global WordNet Conference (GWC 2012)*, Matsue. |
| Portuguese, OpenWN-PT | [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/) | Valeria de Paiva and Alexandre Rademaker. 2012. Revisiting a Brazilian WordNet. In *Proceedings of the 6th Global WordNet Conference (GWC 2012)*, Matsue. |
| English, Princeton WordNet 3.0 | The WordNet 3.0 license, in [WordNet 3.0 license](#wordnet-30-license) | Christiane Fellbaum, editor. 1998. *WordNet: An Electronic Lexical Database*. MIT Press, Cambridge, MA. |

To pair translated Senses, the treatment matches the synsets of two wordnets
through the [Collaborative Interlingual Index](https://github.com/globalwordnet/cili)
(CILI), by Francis Bond. CILI is licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

> Francis Bond, Piek Vossen, John McCrae and Christiane Fellbaum. 2016. CILI:
> the Collaborative Interlingual Index. In *Proceedings of the 8th Global
> WordNet Conference (GWC 2016)*, pages 50–57, Bucharest.

## OpenSubtitles

The frequencies are counted in a sample of the OpenSubtitles v2018 corpus of
[OPUS](https://opus.nlpl.eu), which comes from
[opensubtitles.org](http://www.opensubtitles.org/). OPUS states no license
for this corpus. It asks its users for a link to opensubtitles.org and for this
citation.

> Pierre Lison and Jörg Tiedemann. 2016. OpenSubtitles2016: Extracting Large
> Parallel Corpora from Movie and TV Subtitles. In *Proceedings of the 10th
> International Conference on Language Resources and Evaluation (LREC 2016)*.

## Tatoeba

The sentences and their translations come from [Tatoeba](https://tatoeba.org),
by the Tatoeba contributors. Tatoeba sentences are licensed under
[CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/). The `author`
of a sentence or of a translation is the Tatoeba username of its author. The
`origin.id` of a sentence is its Tatoeba ID, and its page is
`https://tatoeba.org/sentences/show/<ID>`.

## WordNet 3.0 license

```text
WordNet Release 3.0

This software and database is being provided to you, the LICENSEE, by
Princeton University under the following license.  By obtaining, using
and/or copying this software and database, you agree that you have
read, understood, and will comply with these terms and conditions.:

Permission to use, copy, modify and distribute this software and
database and its documentation for any purpose and without fee or
royalty is hereby granted, provided that you agree to comply with
the following copyright notice and statements, including the disclaimer,
and that the same appear on ALL copies of the software, database and
documentation, including modifications that you make for internal
use or for distribution.

WordNet 3.0 Copyright 2006 by Princeton University.  All rights reserved.

THIS SOFTWARE AND DATABASE IS PROVIDED "AS IS" AND PRINCETON
UNIVERSITY MAKES NO REPRESENTATIONS OR WARRANTIES, EXPRESS OR
IMPLIED.  BY WAY OF EXAMPLE, BUT NOT LIMITATION, PRINCETON
UNIVERSITY MAKES NO REPRESENTATIONS OR WARRANTIES OF MERCHANT-
ABILITY OR FITNESS FOR ANY PARTICULAR PURPOSE OR THAT THE USE
OF THE LICENSED SOFTWARE, DATABASE OR DOCUMENTATION WILL NOT
INFRINGE ANY THIRD PARTY PATENTS, COPYRIGHTS, TRADEMARKS OR
OTHER RIGHTS.

The name of Princeton University or Princeton may not be used in
advertising or publicity pertaining to distribution of the software
and/or database.  Title to copyright in this software, database and
any associated documentation shall at all times remain with
Princeton University and LICENSEE agrees to preserve same.
```
