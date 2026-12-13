from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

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


@pytest.mark.parametrize("tag", ["es", "pt"])
def test_examples_after_the_first_quotation_of_a_sense_are_left_out(
    tmp_path: Path, tag: str
) -> None:
    entry = treat(
        tmp_path,
        tag,
        [
            {
                "word": "casa",
                "pos": "noun",
                "lang_code": tag,
                "senses": [
                    {
                        "glosses": ["Vivienda."],
                        "examples": [
                            {"text": "Mi casa es grande."},
                            {
                                "text": "Novela",
                                "ref": ", Autora, , Editorial, página: 7",
                            },
                            {"text": "La casa estaba vacía."},
                            {"text": "Una casa sin puertas."},
                        ],
                    },
                ],
            }
        ],
    )

    assert entry["senses"][0]["examples"] == ["Mi casa es grande."]


def test_portuguese_examples_that_start_with_a_year_are_quotations(
    tmp_path: Path,
) -> None:
    entry = treat(
        tmp_path,
        "pt",
        [
            {
                "word": "casa",
                "pos": "noun",
                "lang_code": "pt",
                "senses": [
                    {
                        "glosses": ["Moradia."],
                        "examples": [
                            {"text": "A casa é grande."},
                            {"text": "1999, Autor, Ensaio, página: 3"},
                            {"text": "O lar da família."},
                        ],
                    }
                ],
            }
        ],
    )

    assert entry["senses"][0]["examples"] == ["A casa é grande."]


def test_spanish_examples_that_start_with_a_year_are_kept(tmp_path: Path) -> None:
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
                        "examples": [
                            {"text": "1999 fue el año de la casa nueva."},
                        ],
                    }
                ],
            }
        ],
    )

    assert entry["senses"][0]["examples"] == ["1999 fue el año de la casa nueva."]


def test_english_examples_without_the_type_example_are_left_out(
    tmp_path: Path,
) -> None:
    entry = treat(
        tmp_path,
        "en",
        [
            {
                "word": "house",
                "pos": "noun",
                "lang_code": "en",
                "senses": [
                    {
                        "glosses": ["A building to live in."],
                        "examples": [
                            {"text": "Author, Newspaper,\nThe house."},
                            {"text": "Our house is small.", "type": "example"},
                            {"text": "A house.", "ref": "2002, Author, Novel"},
                            {"text": "Holonym: home"},
                            {
                                "text": "1999 was the year of the house.",
                                "type": "example",
                            },
                        ],
                    }
                ],
            }
        ],
    )

    assert entry["senses"][0]["examples"] == [
        "Our house is small.",
        "1999 was the year of the house.",
    ]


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


def test_a_pronunciation_holds_its_ipa_and_its_x_sampa_of_one_variety(
    tmp_path: Path,
) -> None:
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
                    {"ipa": "/esˈɛr.tu/", "tags": ["Brazil", "IPA"]},
                    {"ipa": '/e."sEx.tu/', "tags": ["Brazil"], "raw_tags": ["SAMPA"]},
                    {"ipa": "/ejʃˈseɾtu/", "tags": ["Portugal", "IPA"]},
                    {"audio": "x.ogg"},
                    {"ipa": "/esˈɛr.tu/", "tags": ["Brazil", "IPA"]},
                ],
            }
        ],
    )

    assert entry["pronunciations"] == [
        {
            "ipa": "/esˈɛr.tu/",
            "x_sampa": '/e."sEx.tu/',
            "variety_tags": ["pt-BR"],
            "regions": [],
        },
        {
            "ipa": "/ejʃˈseɾtu/",
            "x_sampa": None,
            "variety_tags": ["pt-PT"],
            "regions": [],
        },
    ]


def test_portuguese_pronunciations_keep_their_regions(tmp_path: Path) -> None:
    entry = treat(
        tmp_path,
        "pt",
        [
            {
                "word": "teste",
                "pos": "noun",
                "lang_code": "pt",
                "senses": [{"glosses": ["Prova."]}],
                "sounds": [
                    {"ipa": "/ˈtɛs.te/", "tags": ["IPA"], "raw_tags": ["Carioca"]},
                    {"ipa": '/"tEs.te/', "tags": ["X-SAMPA"], "raw_tags": ["Carioca"]},
                    {"ipa": "/ˈtɛs.ti/", "raw_tags": ["Caipira, carioca e paulistana"]},
                    {"ipa": "/ˈtɛʃ.tʃi/", "tags": ["Brazil", "Rio de Janeiro"]},
                    {
                        "ipa": "/ˈtɛʃ.tɨ/",
                        "tags": ["Portugal"],
                        "raw_tags": ["Norte e Insular"],
                    },
                    {"ipa": "/ˈtɛs.tɨ/", "raw_tags": ["Centro e Sul"]},
                    {"ipa": "/ˈteʃ.tɨ/", "raw_tags": ["Lisboa"]},
                    {"ipa": "/ˈteʃ.tə/", "raw_tags": ["Sul"]},
                    {"ipa": "/ˈtes.te/", "raw_tags": ["Outros lugares"]},
                ],
            }
        ],
    )

    assert entry["pronunciations"] == [
        {
            "ipa": "/ˈtɛs.te/",
            "x_sampa": '/"tEs.te/',
            "variety_tags": ["pt-BR"],
            "regions": ["Carioca"],
        },
        {
            "ipa": "/ˈtɛs.ti/",
            "x_sampa": None,
            "variety_tags": ["pt-BR"],
            "regions": ["Caipira", "Carioca", "Paulistana"],
        },
        {
            "ipa": "/ˈtɛʃ.tʃi/",
            "x_sampa": None,
            "variety_tags": ["pt-BR"],
            "regions": ["Rio de Janeiro"],
        },
        {
            "ipa": "/ˈtɛʃ.tɨ/",
            "x_sampa": None,
            "variety_tags": ["pt-PT"],
            "regions": ["Insular", "Norte"],
        },
        {
            "ipa": "/ˈtɛs.tɨ/",
            "x_sampa": None,
            "variety_tags": ["pt-PT"],
            "regions": ["Centro", "Sul"],
        },
        {
            "ipa": "/ˈteʃ.tɨ/",
            "x_sampa": None,
            "variety_tags": ["pt-PT"],
            "regions": ["Lisboa"],
        },
        {
            "ipa": "/ˈteʃ.tə/",
            "x_sampa": None,
            "variety_tags": ["pt-PT"],
            "regions": ["Sul"],
        },
        {"ipa": "/ˈtes.te/", "x_sampa": None, "variety_tags": [], "regions": []},
    ]


def test_each_x_sampa_pairs_with_the_ipa_right_before_it(tmp_path: Path) -> None:
    entry = treat(
        tmp_path,
        "pt",
        [
            {
                "word": "teste",
                "pos": "noun",
                "lang_code": "pt",
                "senses": [{"glosses": ["Prova."]}],
                "sounds": [
                    {"ipa": "/ˈtɔ.te/", "tags": ["Brazil", "IPA"]},
                    {"ipa": '/"tO.te/', "tags": ["Brazil", "X-SAMPA"]},
                    {"ipa": "/ˈto.te/", "tags": ["Brazil", "IPA"]},
                    {"ipa": '/"to.te/', "tags": ["Brazil", "X-SAMPA"]},
                ],
            }
        ],
    )

    assert entry["pronunciations"] == [
        {
            "ipa": "/ˈtɔ.te/",
            "x_sampa": '/"tO.te/',
            "variety_tags": ["pt-BR"],
            "regions": [],
        },
        {
            "ipa": "/ˈto.te/",
            "x_sampa": '/"to.te/',
            "variety_tags": ["pt-BR"],
            "regions": [],
        },
    ]


def test_an_x_sampa_with_no_ipa_right_before_it_is_its_own_pronunciation(
    tmp_path: Path,
) -> None:
    entry = treat(
        tmp_path,
        "pt",
        [
            {
                "word": "teste",
                "pos": "noun",
                "lang_code": "pt",
                "senses": [{"glosses": ["Prova."]}],
                "sounds": [
                    {"ipa": '/"tes.tSi/', "raw_tags": ["Paulistana", "SAMPA"]},
                    {"ipa": "/ˈtɛs.tʃi/", "tags": ["Brazil", "IPA"]},
                    {"ipa": '/"tEs.tSi/', "tags": ["Brazil", "X-SAMPA"]},
                    {"ipa": '/"tEs.ti/', "tags": ["Brazil", "X-SAMPA"]},
                ],
            }
        ],
    )

    assert entry["pronunciations"] == [
        {
            "ipa": None,
            "x_sampa": '/"tes.tSi/',
            "variety_tags": ["pt-BR"],
            "regions": ["Paulistana"],
        },
        {
            "ipa": "/ˈtɛs.tʃi/",
            "x_sampa": '/"tEs.tSi/',
            "variety_tags": ["pt-BR"],
            "regions": [],
        },
        {"ipa": None, "x_sampa": '/"tEs.ti/', "variety_tags": ["pt-BR"], "regions": []},
    ]


def test_spanish_pronunciations_have_no_regions(tmp_path: Path) -> None:
    entry = treat(
        tmp_path,
        "es",
        [
            {
                "word": "casa",
                "pos": "noun",
                "lang_code": "es",
                "senses": [{"glosses": ["Vivienda."]}],
                "sounds": [
                    {"ipa": "[ˈka.sa]", "tags": ["Colombia"], "raw_tags": ["seseante"]}
                ],
            }
        ],
    )

    assert entry["pronunciations"] == [
        {"ipa": "[ˈka.sa]", "x_sampa": None, "variety_tags": ["es-CO"], "regions": []}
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
