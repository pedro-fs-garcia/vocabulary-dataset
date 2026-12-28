# The vocabulary dataset

The vocabulary dataset is a lexical resource for Spanish (`es`), Portuguese
(`pt`) and English (`en`). Its center is a set of lexical entries from
Wiktionary. All other data in the dataset refer to these lexical entries and to
their Senses. The treatment leaves out data that matches no lexical entry or
Sense. [sources.md](sources.md) describes the sources of the data.

This document holds every rule about the data. Other files refer to it and do
not repeat its rules.

## Files

The treatment writes the dataset into `treated_data/`, with one directory for
each language.

```text
treated_data/
├── ATTRIBUTION.md
├── docs/
│   ├── dataset.md
│   └── sources.md
├── en/
│   ├── lexical-entries.json
│   ├── sense-synonyms.json
│   ├── sense-translations.json    English with Spanish and Portuguese
│   └── frequencies.json
├── es/
│   ├── lexical-entries.json
│   ├── sense-synonyms.json
│   ├── sense-translations.json    Spanish with Portuguese
│   ├── frequencies.json
│   └── sentences.json
├── pt/
│   ├── lexical-entries.json
│   ├── sense-synonyms.json
│   ├── frequencies.json
│   └── sentences.json
└── treatment-report.json
```

| File | Contents | Sources |
| --- | --- | --- |
| `lexical-entries.json` | The lexical entries, with their Forms, Senses, pronunciations and syllables | Wiktionary |
| `sense-synonyms.json` | The pairs of synonymous Senses in one language | Wiktionary and Open Multilingual Wordnet |
| `sense-translations.json` | The pairs of Senses that translate each other in two languages | Wiktionary, Open Multilingual Wordnet and the Collaborative Interlingual Index |
| `frequencies.json` | The count, rank and share of each lexical entry in a sample of film and TV subtitles | OpenSubtitles |
| `sentences.json` | Example sentences, with their authors, their translations and the lexical entries that they contain | Tatoeba |

A translation pair is in the directory of the language whose tag sorts first.
Thus Portuguese has no `sense-translations.json`. Only Spanish and Portuguese
have a `sentences.json`. English sentences occur only as translations.

`ATTRIBUTION.md` gives the license of the data, which is CC BY-SA 4.0, and the
license, the authors and the citation of each source. `docs/` holds a copy of
this document and of `sources.md`.

`treatment-report.json` is a JSON object with the counts of each language under
its language tag. The counts are the number of records in each file of the
language and the number of Forms and Senses in its lexical entries. They also
include the number of synonym and translation pairs from Wiktionary and the
number of words counted in the subtitle sample.

## Records

Each file in a language directory is a JSON array of records. Each record is
an object with one key, which names the kind of record, such as
`lexical_entry`. The types in
[`src/vocabulary_dataset/schemas.py`](https://github.com/pedro-fs-garcia/vocabulary-dataset/blob/main/src/vocabulary_dataset/schemas.py)
of the code repository define each record.

Every field is always present. A field with no value has an empty list, an
empty object or `null`.

## Identifiers

A lexical entry has no numeric ID. Its `language_tag`, `lemma` and
`part_of_speech` identify it, and no two lexical entries have the same three
values. A Sense is identified by its lexical entry and its `source_gloss`. No
two Senses of one lexical entry have the same `source_gloss`.

The other files refer to lexical entries and Senses by these values.

| File | Refers to | Through |
| --- | --- | --- |
| `sense-synonyms.json` | Two Senses | The `language_tag` of the record, and the `lemma`, `part_of_speech` and `source_gloss` of each Sense |
| `sense-translations.json` | Two Senses | The `language_tag`, `lemma`, `part_of_speech` and `source_gloss` of each Sense |
| `frequencies.json` | One lexical entry | The `language_tag`, `lemma` and `part_of_speech` |
| `sentences.json` | The lexical entries in the sentence | The `language_tag` of the sentence, the `lemma` and `part_of_speech` of each lexical entry, and the `source_gloss` of its Sense when it has only one |

## Lexical entries

`lexical-entries.json` has one `lexical_entry` record for each lexical entry.

| Field | Contents |
| --- | --- |
| `language_tag` | The tag of the language, such as `es` |
| `lemma` | The lemma |
| `part_of_speech` | The part of speech, as a Universal Dependencies tag, such as `NOUN` |
| `forms` | The Forms. Each Form has its `text`, its Universal Dependencies `features` and its `variety_tags`. |
| `senses` | The Senses, with the fields in the next table |
| `pronunciations` | The pronunciations. Each pronunciation has its `ipa` transcription, its `x_sampa` transcription, its `variety_tags` and its `regions`. |
| `syllables` | The syllable divisions of the lemma. Each division is a list of syllables. |
| `relations` | The words that Wiktionary relates to the lexical entry as a whole |

Each Sense has these fields.

| Field | Contents |
| --- | --- |
| `source_gloss` | The Wiktionary gloss of the Sense, in the language of the lexical entry |
| `presentation_text` | The lemma with its definite article for a noun, such as `el billete`, or with `to` for an English verb, such as `to arrive`. A Spanish or Portuguese noun with no gender has no article. |
| `features` | The `Gender` of a noun, as a Universal Dependencies feature. The object is empty when the Sense has no gender. |
| `variety_tags` | The language varieties of the Sense, such as `es-419` or `pt-BR`. The list is empty when Wiktionary names no variety. |
| `examples` | The Wiktionary usage examples |
| `topics` | The Wiktionary topics of the Sense |
| `categories` | The Wiktionary categories of the Sense |
| `relations` | The words that Wiktionary relates to the Sense |

The `relations` of a lexical entry and of a Sense have one list of words for
each relation. The relations are `synonyms`, `antonyms`, `hypernyms`,
`hyponyms`, `meronyms`, `derived`, `compounds`, `related`, `idioms` and
`proverbs`. The words are text, not references to lexical entries.

### How the treatment makes them

The treatment reads these fields of a Kaikki row. It leaves out all other
fields, such as the etymology and the audio files.

| Field | Use |
| --- | --- |
| `word` | The lemma |
| `pos`, `pos_title` | The part of speech |
| `tags` | The gender of a noun, and the rows that are only an inflected form |
| `forms` | The inflected Forms |
| `senses` | The Senses, with their `glosses`, `tags`, `form_of`, `sense_index`, `examples`, `topics`, `categories` and relations |
| `sounds` | The IPA and X-SAMPA transcriptions, with their varieties and regions |
| `hyphenations` | The syllables |
| `synonyms`, `antonyms`, `hypernyms`, `hyponyms`, `meronyms`, `derived`, `compounds`, `related`, `idioms`, `proverbs` | The relations of the lexical entry and of its Senses, and the Sense synonyms |
| `translations` | The Sense translations |

1. It reads the rows of the Kaikki dump whose `lang_code` is the language.
2. It keeps a row only when its Wiktionary part of speech has a Universal
   Dependencies tag in the next table. It leaves out all other rows, such as
   phrases, affixes and abbreviations.
3. It makes one lexical entry from all the rows with the same lemma and part
   of speech. For example, the rows of two etymologies of one word make one
   lexical entry.
4. It takes the last gloss of each Wiktionary sense as the `source_gloss`. It
   leaves out a sense that the Kaikki dump tags as `form-of` or `alt-of`, or
   that has a `form_of` field. It also leaves out a sense with no gloss, and a
   sense whose gloss is already in the lexical entry. In Portuguese, it leaves
   out a sense whose gloss starts with "forma alternativa", "grafia
   alternativa" or "ortografia antiga".
5. It leaves out a lexical entry with no Sense.

| Wiktionary part of speech | Universal Dependencies tag |
| --- | --- |
| `noun` | `NOUN` |
| `name` | `PROPN` |
| `verb` | `VERB` |
| `adj` | `ADJ` |
| `adv` | `ADV` |
| `num` | `NUM` |
| `intj` | `INTJ` |
| `article`, and `det` in English | `DET` |
| `pron` | `PRON` |
| `prep` | `ADP` |
| `conj` | `CCONJ` or `SCONJ` |

The Portuguese dump gives the part of speech `noun` to most proper names, and
marks them with the raw tag `próprio`. So in Portuguese, a `noun` with the raw
tag `próprio` is `PROPN`.

In Spanish, the title of the part of speech decides between `CCONJ` and
`SCONJ` when it names the kind of conjunction, such as "Conjunción
adversativa". Otherwise the spaCy model of the language decides. This is the
model that also counts the frequencies. The conjunction gets the tag, `CCONJ`
or `SCONJ`, that the model gives most often to the lemma in the usage examples
of the Kaikki row. When the examples give no tag, or give both tags equally
often, the model tags the lemma alone. In a lemma of several words, the first
word with one of the two tags gives the tag. The treatment leaves out a
conjunction when it cannot decide.

The lemma is always the first Form. A noun, an adjective or a verb also has the
inflected Forms of Wiktionary, with these features.

- A noun or an adjective has `Number`. It also has `Gender` when Wiktionary
  gives a feminine Form of it.
- A verb has `VerbForm`, and a finite Form also has `Mood`, `Tense`, `Person`
  and `Number`, as Wiktionary gives them.

The treatment leaves out a Form of more than one word, a Form with the
Wiktionary tag `vos-form`, `archaic` or `compound`, and a Form whose tags have
no Universal Dependencies features. All other parts of speech have only the
lemma as their Form.

The pronunciations are the IPA and X-SAMPA transcriptions of Wiktionary. The
treatment leaves out audio files. A transcription is X-SAMPA when its `tags`
contain `X-SAMPA` or its `raw_tags` contain `SAMPA`. All other transcriptions
are IPA.

In Portuguese, the `regions` of a pronunciation are the regions that its
`tags` and `raw_tags` name, from the next table. A tag that names several
regions, such as "Caipira, Carioca e Paulistana", gives each of them, and a
tag in a different case gives the same regions. The tags "Outros lugares" and
"Outros", and the tags of no region in the table, give no region.
Each region also gives its variety tag to the pronunciation. In Spanish and
English, `regions` is always empty.

| Variety tag | Regions |
| --- | --- |
| `pt-BR` | Amapá, Belém, Caipira, Carioca, Curitibana, Fluminense, Gaúcha, Northeast-Brazil, Paranaense, Paraná, Paulista, Paulistana, Paulistano, Pernambuco, Região Sul, Rio Grande do Sul, Rio de Janeiro, Southern-Brazil, Sulista, São Paulo |
| `pt-PT` | Centro, Insular, Lisboa, Madeira, Norte, Sul, Trás-os-Montes |

Wiktionary writes each X-SAMPA transcription right after its IPA
transcription. So an X-SAMPA transcription goes into the `x_sampa` of the
transcription right before it, when that transcription is IPA, has the same
variety tags and regions and has no X-SAMPA transcription yet. Otherwise the
X-SAMPA transcription is a pronunciation of its own, with `ipa` as `null`.
A pronunciation with no X-SAMPA transcription has `x_sampa` as `null`.

The syllables are the Wiktionary hyphenations.

A Wiktionary relation that names a sense number goes to that Sense. A relation
with no sense number goes to the lexical entry. The usage examples leave out
quotations of published works, because the license of Wiktionary does not
cover them. A usage example is a quotation when it has a `ref` or when its
`type` is `quotation`. The English Kaikki dump gives the `type` `example` to
each usage example. So in English, a usage example with another `type` or with
no `type` is also a quotation. The Portuguese Kaikki dump gives no mark to a
citation line, such as "1882. ASSIS, Machado de. O alienista". So in
Portuguese, a usage example whose text starts with a year from 1000 to 2099 is
also a quotation. In Spanish and Portuguese, every usage example after the
first quotation of a Wiktionary sense is also a quotation.

### Example

The Spanish lexical entry `billete`, a noun. It has no usage examples and no
relations in Wiktionary.

```json
{
  "lexical_entry": {
    "language_tag": "es",
    "lemma": "billete",
    "part_of_speech": "NOUN",
    "forms": [
      {"text": "billete", "features": {"Number": "Sing"}, "variety_tags": []},
      {"text": "billetes", "features": {"Number": "Plur"}, "variety_tags": []}
    ],
    "senses": [
      {
        "source_gloss": "Papel impreso que posee un valor nominal que permite usarlo como medio de pago.",
        "presentation_text": "el billete",
        "features": {"Gender": "Masc"},
        "variety_tags": [],
        "examples": [],
        "topics": [],
        "categories": [],
        "relations": {
          "synonyms": [],
          "antonyms": [],
          "hypernyms": [],
          "hyponyms": [],
          "meronyms": [],
          "derived": [],
          "compounds": [],
          "related": [],
          "idioms": [],
          "proverbs": []
        }
      },
      {
        "source_gloss": "Papel impreso que, comprado previamente, sirve para acceder a servicios como transportes, espectáculos, museos, etc. o participar en los sorteos de lotería.",
        "presentation_text": "el billete",
        "features": {"Gender": "Masc"},
        "variety_tags": [],
        "examples": [],
        "topics": [],
        "categories": [],
        "relations": {
          "synonyms": [],
          "antonyms": [],
          "hypernyms": [],
          "hyponyms": [],
          "meronyms": [],
          "derived": [],
          "compounds": [],
          "related": [],
          "idioms": [],
          "proverbs": []
        }
      },
      {
        "source_gloss": "Dinero.",
        "presentation_text": "el billete",
        "features": {"Gender": "Masc"},
        "variety_tags": ["es-419"],
        "examples": [],
        "topics": [],
        "categories": ["ES:América", "ES:Términos coloquiales", "ES:Ámbitos"],
        "relations": {
          "synonyms": [],
          "antonyms": [],
          "hypernyms": [],
          "hyponyms": [],
          "meronyms": [],
          "derived": [],
          "compounds": [],
          "related": [],
          "idioms": [],
          "proverbs": []
        }
      }
    ],
    "pronunciations": [
      {"ipa": "[biˈʝet̪e]", "x_sampa": null, "variety_tags": ["es-CO"], "regions": []},
      {"ipa": "[biˈʎet̪e]", "x_sampa": null, "variety_tags": [], "regions": []},
      {"ipa": "[biˈʃet̪e]", "x_sampa": null, "variety_tags": [], "regions": []},
      {"ipa": "[biˈʒet̪e]", "x_sampa": null, "variety_tags": [], "regions": []}
    ],
    "syllables": [["bi", "lle", "te"]],
    "relations": {
      "synonyms": [],
      "antonyms": [],
      "hypernyms": [],
      "hyponyms": [],
      "meronyms": [],
      "derived": [],
      "compounds": [],
      "related": [],
      "idioms": [],
      "proverbs": []
    }
  }
}
```

## Sense synonyms

`sense-synonyms.json` has one `sense_synonym` record for each pair of Senses
that are synonyms in the language.

| Field | Contents |
| --- | --- |
| `language_tag` | The tag of the language of the two Senses |
| `sense_a`, `sense_b` | The two Senses, each with its `lemma`, `part_of_speech` and `source_gloss`. `sense_a` sorts before `sense_b` by lemma, then by part of speech, then by gloss. |

### How the treatment makes them

The pairs come from two sources. The treatment keeps each pair one time.

1. **Wiktionary.** A Sense A of the lemma X lists the word Y as a synonym, and
   a Sense B of the lemma Y lists the word X. The treatment keeps the pair only
   when B is the only Sense of Y that lists X, and A is the only Sense of X
   that lists Y.
2. **Open Multilingual Wordnet.** Two words are in the same synset of the
   wordnet of the language. Each word must have a lexical entry with the same
   lemma and part of speech, and that lexical entry must have exactly one
   Sense.

From each wordnet, the treatment reads the lemma and the part of speech of each
word, and the members, the ILI and the definition of each synset. It maps the
wordnet parts of speech `n`, `v`, `a`, `s` and `r` to `NOUN`, `VERB`, `ADJ`,
`ADJ` and `ADV`. The dataset contains no synset, no ILI and no definition.

### Example

The Spanish Senses of `auto` and `coche` for a car. Both Senses list the other
word as a synonym in Wiktionary.

```json
{
  "sense_synonym": {
    "language_tag": "es",
    "sense_a": {
      "lemma": "auto",
      "part_of_speech": "NOUN",
      "source_gloss": "Vehículo de cuatro ruedas, cerrado, con asientos, propulsado por un motor de combustión o eléctrico, destinado al transporte de una a cinco personas."
    },
    "sense_b": {
      "lemma": "coche",
      "part_of_speech": "NOUN",
      "source_gloss": "Vehículo de cuatro ruedas, propulsado por un motor, destinado al transporte individual o familiar."
    }
  }
}
```

## Sense translations

`sense-translations.json` has one `sense_translation` record for each pair of
Senses that translate each other.

| Field | Contents |
| --- | --- |
| `sense_a` | A Sense of the language of the directory, with its `language_tag`, `lemma`, `part_of_speech` and `source_gloss` |
| `sense_b` | A Sense of a language whose tag sorts after it, with the same fields |

### How the treatment makes them

The pairs come from two sources. The treatment keeps each pair one time.

1. **Wiktionary.** A Sense A of the lemma X lists the word Y in its
   translations, in the Wiktionary edition of X. A Sense B of the lemma Y lists
   the word X in its translations, in the Wiktionary edition of Y. The
   treatment keeps the pair only when B is the only Sense of Y that lists X,
   and A is the only Sense of X that lists Y.
2. **Open Multilingual Wordnet.** Two synsets of the wordnets of two languages
   have the same ILI. The treatment reads the wordnets as the Sense synonyms
   section tells. The treatment finds the Sense of each word of a synset
   through the definition of the synset. It pairs every Sense that it finds in
   one synset with every Sense that it finds in the other synset.

To find the Sense of a word, the treatment compares the synset definition with
the gloss of each Sense of the lexical entry. The score is two times the number
of shared words, divided by the number of words in the definition and the
gloss together. It counts only words of three or more letters, with no
difference between upper case and lower case or between accented and plain
letters. The Sense with the highest score is the match when its score is 0.2
or more and no other Sense has the same score. When the synset has no
definition, the treatment finds a Sense only for a lexical entry with exactly
one Sense.

### Example

The English Sense of `banknote` and the Spanish Sense of `billete` for paper
money. English Wiktionary lists `billete` for this Sense of `banknote`, and
Spanish Wiktionary lists `banknote` for this Sense of `billete`.

```json
{
  "sense_translation": {
    "sense_a": {
      "language_tag": "en",
      "lemma": "banknote",
      "part_of_speech": "NOUN",
      "source_gloss": "A piece of currency made of paper or polymer."
    },
    "sense_b": {
      "language_tag": "es",
      "lemma": "billete",
      "part_of_speech": "NOUN",
      "source_gloss": "Papel impreso que posee un valor nominal que permite usarlo como medio de pago."
    }
  }
}
```

## Frequencies

`frequencies.json` has one `frequency` record for each lexical entry that
occurs in the sample of subtitles.

| Field | Contents |
| --- | --- |
| `language_tag` | The tag of the language |
| `lemma`, `part_of_speech` | The lexical entry |
| `count` | The number of times that the lexical entry occurs in the sample |
| `rank` | The position of the lexical entry in the order of counts, from 1 for the highest count. Equal counts follow the order of the lemma, then of the part of speech. |
| `share` | The count divided by the number of words counted in the sample |

### How the treatment makes them

1. It reads one sentence in every `sample_every` sentences of the
   OpenSubtitles corpus of the language. `sample_every` is 100 for Spanish, 60
   for Portuguese and 220 for English.
2. The spaCy model of the language tags each word with a part of speech and a
   lemma. The tag `AUX` counts as `VERB`. The treatment counts only the words
   with the tags `NOUN`, `PROPN`, `VERB`, `AUX`, `ADJ`, `ADV`, `NUM`, `INTJ`,
   `DET`, `PRON`, `ADP`, `CCONJ` and `SCONJ`. It does not count punctuation,
   particles, symbols or other tags.
3. It first finds the lexical entries whose lemma has more than one word. A
   run of words in the sentence that is equal to such a lemma, with no
   difference of case, is one occurrence when at most one of its words
   depends on a word outside the run. The dependency parser of the spaCy model
   gives the word that each word depends on. In "el deseo de una mujer", "de"
   and "una" both depend on "mujer", so they are not an occurrence of
   `de una`. In "Lo entendí de una", "de" depends on "una", so they are. The
   longest lemma wins. The occurrence counts for each lexical entry with that
   lemma.
4. It finds the lexical entry of each other word in these steps, and stops at
   the first step that gives lexical entries.
   1. The lexical entries with a Form equal to the word and with the same part
      of speech. When there are more than one, only those whose lemma is the
      lemma from spaCy.
   2. The lexical entry whose lemma is the lemma from spaCy, with the same part
      of speech.
   3. The lexical entries with a Form equal to the word, in any part of speech.
      When there are more than one, only those whose lemma is the lemma from
      spaCy, with no difference of case.

   The word counts for a lexical entry only when exactly one lexical entry is
   left. The Forms and the word are compared with no difference of case.
5. The total for `share` counts each counted word and each occurrence of a
   lemma of more than one word. It includes the words that match no lexical
   entry.

A lexical entry that occurs nowhere in the sample has no record. The dataset
contains the counts and no subtitle text.

### Example

The Spanish noun `billete` occurs 345 times in the sample and has the rank
1978.

```json
{
  "frequency": {
    "language_tag": "es",
    "lemma": "billete",
    "part_of_speech": "NOUN",
    "count": 345,
    "rank": 1978,
    "share": 3.0370057834273322e-05
  }
}
```

## Sentences

`sentences.json` has one `sentence` record for each Tatoeba sentence of the
language that contains at least one lexical entry.

| Field | Contents |
| --- | --- |
| `language_tag` | The tag of the language |
| `origin` | The source of the sentence, with `dataset`, which is always `tatoeba`, and `id`, the Tatoeba sentence ID |
| `text` | The text of the sentence |
| `author` | The Tatoeba username of the author, or `null` when Tatoeba gives none |
| `translations` | The translations into the other languages of the dataset, each with its `language_tag`, `text` and `author` |
| `lexical_entries` | The lexical entries in the sentence, each with its `lemma`, `part_of_speech`, `form`, `start`, `end` and `source_gloss` |

`form` is the text of the lexical entry in the sentence. `start` and `end` are
the character positions of `form` in `text`. `end` is the position after the
last character, so `text[start:end]` is `form`.

`source_gloss` names the Sense of the lexical entry when the lexical entry has
only one Sense. It is `null` when the lexical entry has two or more Senses.

### How the treatment makes them

1. It reads the Tatoeba sentences of each language whose `[tatoeba.<tag>]`
   table in
   [`pinned-dump.toml`](https://github.com/pedro-fs-garcia/vocabulary-dataset/blob/main/pinned-dump.toml)
   has `has_sentences = true`. These are Spanish and Portuguese. It reads the
   ID, the text and the username of the author of each sentence.
2. It tags each sentence with the spaCy model of the language. It finds the
   lexical entries in the sentence with steps 2 to 4 of the frequencies.
3. It leaves out a sentence that contains no lexical entry.
4. The translations are the sentences that the Tatoeba file `links.csv` links
   directly to the sentence. They are in the other languages that have a
   `[tatoeba.<tag>]` table in
   [`pinned-dump.toml`](https://github.com/pedro-fs-garcia/vocabulary-dataset/blob/main/pinned-dump.toml),
   which are Spanish, Portuguese and English. A language with no such table has
   no sentences and no translations.

### Sentences that are not in Tatoeba

A program can find the lexical entries of any sentence with the same rules as
`sentences.json`. For each sentence, the result has two lists.

1. The lexical entries in the sentence. These are the lexical entries that step
   2 above finds, each with its `lemma`, `part_of_speech`, `form`, `start`,
   `end` and `source_gloss`.
2. The words without a lexical entry. A word without a lexical entry is a
   counted word, as step 2 of the frequencies defines it, that matches no
   lexical entry, because step 4 of the frequencies leaves none or more than
   one. Each has its `form`, `start` and `end`, which mean what they mean for a
   lexical entry in a sentence. A word in an occurrence of a lemma of more than
   one word is in the first list and not in the second.

### Example

A Spanish sentence with its English and Portuguese translations.

```json
{
  "sentence": {
    "language_tag": "es",
    "origin": {"dataset": "tatoeba", "id": 462967},
    "text": "El billete cuesta cien euros.",
    "author": "lukaszpp",
    "translations": [
      {
        "language_tag": "en",
        "text": "The ticket costs 100 euros.",
        "author": "lukaszpp"
      },
      {
        "language_tag": "pt",
        "text": "O bilhete custa cem euros.",
        "author": "alexmarcelo"
      }
    ],
    "lexical_entries": [
      {
        "lemma": "el",
        "part_of_speech": "DET",
        "form": "El",
        "start": 0,
        "end": 2,
        "source_gloss": null
      },
      {
        "lemma": "billete",
        "part_of_speech": "NOUN",
        "form": "billete",
        "start": 3,
        "end": 10,
        "source_gloss": null
      },
      {
        "lemma": "costar",
        "part_of_speech": "VERB",
        "form": "cuesta",
        "start": 11,
        "end": 17,
        "source_gloss": null
      },
      {
        "lemma": "cien",
        "part_of_speech": "NUM",
        "form": "cien",
        "start": 18,
        "end": 22,
        "source_gloss": null
      },
      {
        "lemma": "euro",
        "part_of_speech": "NOUN",
        "form": "euros",
        "start": 23,
        "end": 28,
        "source_gloss": null
      }
    ]
  }
}
```

## License of the examples

The examples are real records. They contain text from Wiktionary, by the
Wiktionary contributors, which is licensed under
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The sentence
example contains Tatoeba sentences by lukaszpp and alexmarcelo, which are
licensed under [CC BY 2.0 FR](https://creativecommons.org/licenses/by/2.0/fr/).
