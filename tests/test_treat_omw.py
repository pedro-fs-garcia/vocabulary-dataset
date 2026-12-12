from __future__ import annotations

from pathlib import Path

from vocabulary_data_treatment.treated_files import write_records
from vocabulary_data_treatment.treatment import (
    read_lexical_entry_glosses,
    treat_omw_synonyms,
    treat_omw_translations,
)


def test_treat_omw_synonyms_writes_pairs(tmp_path: Path) -> None:
    es = tmp_path / "omw-es.xml"
    es.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<LexicalResource>
  <Lexicon id="omw-es" language="es">
    <LexicalEntry id="omw-es-billete-n">
      <Lemma writtenForm="billete" partOfSpeech="n" />
      <Sense id="omw-es-billete-06518719-n" synset="omw-es-06518719-n" />
    </LexicalEntry>
    <LexicalEntry id="omw-es-boleto-n">
      <Lemma writtenForm="boleto" partOfSpeech="n" />
      <Sense id="omw-es-boleto-06518719-n" synset="omw-es-06518719-n" />
    </LexicalEntry>
    <Synset id="omw-es-06518719-n" ili="i70722" partOfSpeech="n" members="omw-es-billete-06518719-n omw-es-boleto-06518719-n" />
  </Lexicon>
</LexicalResource>
""",
        encoding="utf-8",
    )
    lexical_entries = [
        {
            "lexical_entry": {
                "language_tag": "es",
                "lemma": "billete",
                "part_of_speech": "NOUN",
                "forms": [],
                "senses": [
                    {
                        "source_gloss": "ticket",
                        "presentation_text": "billete",
                        "features": {},
                        "variety_tags": [],
                    }
                ],
            }
        },
        {
            "lexical_entry": {
                "language_tag": "es",
                "lemma": "boleto",
                "part_of_speech": "NOUN",
                "forms": [],
                "senses": [
                    {
                        "source_gloss": "ticket",
                        "presentation_text": "boleto",
                        "features": {},
                        "variety_tags": [],
                    }
                ],
            }
        },
    ]

    records = treat_omw_synonyms(es, lexical_entries)

    assert records == [
        {
            "sense_synonym": {
                "language_tag": "es",
                "sense_a": {
                    "lemma": "billete",
                    "part_of_speech": "NOUN",
                    "source_gloss": "ticket",
                },
                "sense_b": {
                    "lemma": "boleto",
                    "part_of_speech": "NOUN",
                    "source_gloss": "ticket",
                },
            }
        }
    ]


def test_treat_omw_translations_writes_pairs(tmp_path: Path) -> None:
    es = tmp_path / "omw-es.xml"
    pt = tmp_path / "omw-pt.xml"
    es.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<LexicalResource>
  <Lexicon id="omw-es" language="es">
    <LexicalEntry id="omw-es-billete-n">
      <Lemma writtenForm="billete" partOfSpeech="n" />
      <Sense id="omw-es-billete-06518719-n" synset="omw-es-06518719-n" />
    </LexicalEntry>
    <Synset id="omw-es-06518719-n" ili="i70722" partOfSpeech="n" members="omw-es-billete-06518719-n" />
  </Lexicon>
</LexicalResource>
""",
        encoding="utf-8",
    )
    pt.write_text(
        """<?xml version="1.0" encoding="UTF-8"?>
<LexicalResource>
  <Lexicon id="omw-pt" language="pt">
    <LexicalEntry id="omw-pt-bilhete-n">
      <Lemma writtenForm="bilhete" partOfSpeech="n" />
      <Sense id="omw-pt-bilhete-06518719-n" synset="omw-pt-06518719-n" />
    </LexicalEntry>
    <Synset id="omw-pt-06518719-n" ili="i70722" partOfSpeech="n" members="omw-pt-bilhete-06518719-n" />
  </Lexicon>
</LexicalResource>
""",
        encoding="utf-8",
    )
    lexical_entries = {
        "es": [
            {
                "lexical_entry": {
                    "language_tag": "es",
                    "lemma": "billete",
                    "part_of_speech": "NOUN",
                    "forms": [],
                    "senses": [
                        {
                            "source_gloss": "ticket",
                                "presentation_text": "billete",
                            "features": {},
                                "variety_tags": [],
                        }
                    ],
                }
            }
        ],
        "pt": [
            {
                "lexical_entry": {
                    "language_tag": "pt",
                    "lemma": "bilhete",
                    "part_of_speech": "NOUN",
                    "forms": [],
                    "senses": [
                        {
                            "source_gloss": "ticket",
                                "presentation_text": "bilhete",
                            "features": {},
                                "variety_tags": [],
                        }
                    ],
                }
            }
        ],
    }

    records = treat_omw_translations(es, [pt], lexical_entries)

    assert records == [
        {
            "sense_translation": {
                "sense_a": {
                    "language_tag": "es",
                    "lemma": "billete",
                    "part_of_speech": "NOUN",
                    "source_gloss": "ticket",
                },
                "sense_b": {
                    "language_tag": "pt",
                    "lemma": "bilhete",
                    "part_of_speech": "NOUN",
                    "source_gloss": "ticket",
                },
            }
        }
    ]


def _lexicon(
    tmp_path: Path, tag: str, lemma: str, synset: str, definition: str | None
) -> Path:
    path = tmp_path / f"omw-{tag}.xml"
    definition_xml = f"<Definition>{definition}</Definition>" if definition else ""
    path.write_text(
        f"""<?xml version="1.0" encoding="UTF-8"?>
<LexicalResource>
  <Lexicon id="omw-{tag}" language="{tag}">
    <LexicalEntry id="omw-{tag}-{lemma}-n">
      <Lemma writtenForm="{lemma}" partOfSpeech="n" />
      <Sense id="omw-{tag}-{lemma}-1-n" synset="omw-{tag}-{synset}-n" />
    </LexicalEntry>
    <Synset id="omw-{tag}-{synset}-n" ili="i1" partOfSpeech="n" members="omw-{tag}-{lemma}-1-n">
      {definition_xml}
    </Synset>
  </Lexicon>
</LexicalResource>
""",
        encoding="utf-8",
    )
    return path


def _entry(tag: str, lemma: str, glosses: list[str]) -> dict:
    return {
        "lexical_entry": {
            "language_tag": tag,
            "lemma": lemma,
            "part_of_speech": "NOUN",
            "forms": [],
            "senses": [{"source_gloss": gloss} for gloss in glosses],
        }
    }


def _translations(
    tmp_path: Path,
    en_definition: str | None,
    es_definition: str | None,
    en_glosses: list[str],
    es_glosses: list[str],
) -> list:
    en = _lexicon(tmp_path, "en", "ticket", "1", en_definition)
    es = _lexicon(tmp_path, "es", "billete", "1", es_definition)
    return treat_omw_translations(
        en,
        [es],
        {
            "en": [_entry("en", "ticket", en_glosses)],
            "es": [_entry("es", "billete", es_glosses)],
        },
    )


def _glosses(records: list) -> list[tuple[str, str]]:
    return [
        (
            record["sense_translation"]["sense_a"]["source_gloss"],
            record["sense_translation"]["sense_b"]["source_gloss"],
        )
        for record in records
    ]


def test_definition_picks_the_sense_of_a_lemma_with_several_senses(
    tmp_path: Path,
) -> None:
    records = _translations(
        tmp_path,
        "a pass entitling the holder to admission",
        "papel que da derecho a la entrada",
        ["A pass entitling the holder to admission to a show.", "A fine for speeding."],
        ["Papel que da derecho a la entrada a un espectáculo.", "Dinero en papel."],
    )

    assert _glosses(records) == [
        (
            "A pass entitling the holder to admission to a show.",
            "Papel que da derecho a la entrada a un espectáculo.",
        )
    ]


def test_definition_that_matches_no_sense_gives_no_pair(tmp_path: Path) -> None:
    records = _translations(
        tmp_path,
        "a pass entitling the holder to admission",
        None,
        ["A fine for speeding."],
        ["Papel que da derecho a la entrada."],
    )

    assert records == []


def test_lemma_with_several_senses_and_no_definition_gives_no_pair(
    tmp_path: Path,
) -> None:
    records = _translations(
        tmp_path,
        None,
        None,
        ["A pass entitling the holder to admission."],
        ["Papel que da derecho a la entrada.", "Dinero en papel."],
    )

    assert records == []


def test_lexical_entry_glosses_keep_only_what_synonyms_and_translations_read(
    tmp_path: Path,
) -> None:
    path = tmp_path / "lexical-entries.json"
    write_records(
        path,
        [
            {
                "lexical_entry": {
                    "language_tag": "es",
                    "lemma": "billete",
                    "part_of_speech": "NOUN",
                    "forms": [{"text": "billetes", "features": {"Number": "Plur"}}],
                    "senses": [
                        {
                            "source_gloss": "Tarjeta que da derecho a entrar.",
                            "presentation_text": "el billete",
                            "examples": ["Saqué el billete."],
                        }
                    ],
                    "pronunciations": [{"ipa": "/biˈʝete/"}],
                    "syllables": ["bi", "lle", "te"],
                }
            }
        ],
    )

    assert list(read_lexical_entry_glosses(path)) == [
        {
            "lexical_entry": {
                "language_tag": "es",
                "lemma": "billete",
                "part_of_speech": "NOUN",
                "senses": [{"source_gloss": "Tarjeta que da derecho a entrar."}],
            }
        }
    ]
