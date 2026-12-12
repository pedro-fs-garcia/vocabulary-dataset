from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from vocabulary_dataset.profiles import get_profile
from vocabulary_dataset.treatment import treat_dump

RELATIONS = (
    "synonyms",
    "antonyms",
    "hypernyms",
    "hyponyms",
    "meronyms",
    "derived",
    "compounds",
    "related",
    "idioms",
    "proverbs",
)


def treat(tmp_path: Path, tag: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    dump_path = tmp_path / f"{tag}.jsonl"
    dump_path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )
    output_path = tmp_path / f"{tag}.json"
    treat_dump(get_profile(tag), dump_path, output_path)
    return json.loads(output_path.read_text())[0]["lexical_entry"]


def test_sense_carries_examples_topics_and_categories(tmp_path: Path) -> None:
    entry = treat(
        tmp_path,
        "es",
        [
            {
                "word": "casa",
                "pos": "noun",
                "lang_code": "es",
                "senses": [
                    {
                        "glosses": ["Vivienda."],
                        "sense_index": "1",
                        "examples": [
                            {"text": "Mi casa es grande."},
                            {"text": "Su casa."},
                        ],
                        "topics": ["buildings"],
                        "categories": ["ES:Edificios"],
                    }
                ],
            }
        ],
    )

    sense = entry["senses"][0]
    assert sense["examples"] == ["Mi casa es grande.", "Su casa."]
    assert sense["topics"] == ["buildings"]
    assert sense["categories"] == ["ES:Edificios"]


def test_sense_has_no_audio_and_no_meaning(tmp_path: Path) -> None:
    entry = treat(
        tmp_path,
        "es",
        [
            {
                "word": "casa",
                "pos": "noun",
                "lang_code": "es",
                "senses": [{"glosses": ["Vivienda."]}],
            }
        ],
    )

    sense = entry["senses"][0]
    assert "audio" not in sense
    assert "meaning" not in sense


def test_quotations_of_published_works_are_left_out_of_the_examples(
    tmp_path: Path,
) -> None:
    entry = treat(
        tmp_path,
        "es",
        [
            {
                "word": "casa",
                "pos": "noun",
                "lang_code": "es",
                "senses": [
                    {
                        "glosses": ["Vivienda."],
                        "sense_index": "1",
                        "examples": [
                            {"text": "Mi casa es grande."},
                            {
                                "text": "La casa del río.",
                                "ref": "Autora. Novela (1990).",
                            },
                            {
                                "text": "1990, Author, Novel\nA house.",
                                "type": "quotation",
                            },
                        ],
                    }
                ],
            }
        ],
    )

    assert entry["senses"][0]["examples"] == ["Mi casa es grande."]


def test_category_names_are_read_from_category_objects(tmp_path: Path) -> None:
    entry = treat(
        tmp_path,
        "en",
        [
            {
                "word": "dictionary",
                "pos": "noun",
                "lang_code": "en",
                "senses": [
                    {
                        "glosses": ["A book of words."],
                        "categories": [{"name": "en:Dictionaries", "kind": "topical"}],
                    }
                ],
            }
        ],
    )

    assert entry["senses"][0]["categories"] == ["en:Dictionaries"]


def test_relations_with_a_sense_number_belong_to_that_sense(tmp_path: Path) -> None:
    entry = treat(
        tmp_path,
        "es",
        [
            {
                "word": "casa",
                "pos": "noun",
                "lang_code": "es",
                "senses": [
                    {"glosses": ["Vivienda."], "sense_index": "1"},
                    {"glosses": ["Familia."], "sense_index": "2"},
                ],
                "hypernyms": [{"word": "edificio", "sense_index": "1–2"}],
                "antonyms": [{"word": "calle", "sense_index": "1"}],
            }
        ],
    )

    first, second = entry["senses"]
    assert first["relations"]["hypernyms"] == ["edificio"]
    assert first["relations"]["antonyms"] == ["calle"]
    assert second["relations"]["hypernyms"] == ["edificio"]
    assert second["relations"]["antonyms"] == []
    assert entry["relations"]["hypernyms"] == []


def test_relations_without_a_sense_number_belong_to_the_entry(tmp_path: Path) -> None:
    entry = treat(
        tmp_path,
        "es",
        [
            {
                "word": "casa",
                "pos": "noun",
                "lang_code": "es",
                "senses": [{"glosses": ["Vivienda."], "sense_index": "1"}],
                "idioms": [{"word": "casa de cartas"}, {"word": "casa de cartas"}],
                "proverbs": [{"word": "en casa del herrero, cuchillo de palo"}],
                "derived": [{"word": "casero"}],
            }
        ],
    )

    assert entry["relations"]["idioms"] == ["casa de cartas"]
    assert entry["relations"]["proverbs"] == ["en casa del herrero, cuchillo de palo"]
    assert entry["relations"]["derived"] == ["casero"]
    assert entry["senses"][0]["relations"]["derived"] == []


def test_relations_listed_on_a_sense_belong_to_that_sense(tmp_path: Path) -> None:
    entry = treat(
        tmp_path,
        "en",
        [
            {
                "word": "free",
                "pos": "adj",
                "lang_code": "en",
                "senses": [
                    {
                        "glosses": ["Unconstrained."],
                        "antonyms": [{"word": "constrained"}],
                    },
                    {"glosses": ["Costing nothing."]},
                ],
            }
        ],
    )

    assert entry["senses"][0]["relations"]["antonyms"] == ["constrained"]
    assert entry["senses"][1]["relations"]["antonyms"] == []


def test_every_relation_is_present(tmp_path: Path) -> None:
    entry = treat(
        tmp_path,
        "en",
        [
            {
                "word": "free",
                "pos": "adj",
                "lang_code": "en",
                "senses": [{"glosses": ["Unconstrained."]}],
            }
        ],
    )

    assert tuple(entry["relations"]) == RELATIONS
    assert tuple(entry["senses"][0]["relations"]) == RELATIONS


def test_pronunciations_keep_the_ipa_with_its_varieties(tmp_path: Path) -> None:
    entry = treat(
        tmp_path,
        "pt",
        [
            {
                "word": "experto",
                "pos": "noun",
                "lang_code": "pt",
                "senses": [{"glosses": ["Perito."]}],
                "sounds": [
                    {"ipa": '/e."sEx.tu/', "tags": ["Brazil"], "raw_tags": ["SAMPA"]},
                    {"ipa": "/esˈɛr.tu/", "tags": ["Brazil", "IPA"]},
                    {"ipa": "/ejʃˈseɾtu/", "tags": ["Portugal", "IPA"]},
                    {"audio": "x.ogg"},
                    {"ipa": "/esˈɛr.tu/", "tags": ["Brazil", "IPA"]},
                ],
            }
        ],
    )

    assert entry["pronunciations"] == [
        {"ipa": "/esˈɛr.tu/", "variety_tags": ["pt-BR"]},
        {"ipa": "/ejʃˈseɾtu/", "variety_tags": ["pt-PT"]},
    ]


def test_syllables_come_from_the_hyphenations(tmp_path: Path) -> None:
    entry = treat(
        tmp_path,
        "en",
        [
            {
                "word": "dictionary",
                "pos": "noun",
                "lang_code": "en",
                "senses": [{"glosses": ["A book of words."]}],
                "hyphenations": [
                    {"parts": ["dic", "tion", "a", "ry"]},
                    {"parts": ["dic", "tion", "ary"]},
                    {"parts": ["dic", "tion", "ary"]},
                ],
            }
        ],
    )

    assert entry["syllables"] == [["dic", "tion", "a", "ry"], ["dic", "tion", "ary"]]


def test_synonyms_listed_one_way_stay_on_their_sense(tmp_path: Path) -> None:
    entry = treat(
        tmp_path,
        "es",
        [
            {
                "word": "japonés",
                "pos": "adj",
                "lang_code": "es",
                "senses": [
                    {"glosses": ["De Japón."], "sense_index": "1"},
                    {"glosses": ["Idioma."], "sense_index": "2"},
                ],
                "synonyms": [
                    {"word": "nipón", "sense_index": "1"},
                    {"word": "japón"},
                ],
            }
        ],
    )

    assert entry["senses"][0]["relations"]["synonyms"] == ["nipón"]
    assert entry["senses"][1]["relations"]["synonyms"] == []
    assert entry["relations"]["synonyms"] == ["japón"]
