from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from vocabulary_dataset.dump_relations import (
    parse_sense_numbers,
    read_dump_claims,
    treat_dump_synonyms,
    treat_dump_translations,
)
from vocabulary_dataset.profiles import get_profile


@pytest.mark.parametrize(
    ("text", "numbers"),
    [
        ("1", {1}),
        ("1-3", {1, 2, 3}),
        ("1–3", {1, 2, 3}),
        ("1, 3", {1, 3}),
        ("1,3-4", {1, 3, 4}),
        ("m", None),
        ("1 (cosa)", None),
        ("", None),
    ],
)
def test_parse_sense_numbers(text: str, numbers: set[int] | None) -> None:
    assert parse_sense_numbers(text) == numbers


def read(
    tmp_path: Path,
    tag: str,
    rows: list[dict[str, Any]],
    target_tags: set[str],
    relation: str = "translations",
) -> list[dict[str, str]]:
    path = tmp_path / f"{tag}.jsonl"
    path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )
    return read_dump_claims(get_profile(tag), path, relation, target_tags)


def claim(
    tag: str, lemma: str, gloss: str, target_tag: str, target_lemma: str
) -> dict[str, str]:
    return {
        "language_tag": tag,
        "lemma": lemma,
        "part_of_speech": "NOUN",
        "source_gloss": gloss,
        "target_language_tag": target_tag,
        "target_lemma": target_lemma,
    }


def test_row_translations_follow_the_sense_numbers(tmp_path: Path) -> None:
    claims = read(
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
                    {"glosses": ["Empresa."], "sense_index": "3"},
                ],
                "translations": [
                    {"word": "house", "lang_code": "en", "sense_index": "1–2"},
                    {"word": "casa", "lang_code": "pt", "sense_index": "3"},
                    {"word": "maison", "lang_code": "fr", "sense_index": "1"},
                    {"word": "home", "lang_code": "en"},
                ],
            }
        ],
        {"en", "es", "pt"},
    )

    assert sorted(claims, key=lambda c: tuple(c.values())) == sorted(
        [
            claim("es", "casa", "Vivienda.", "en", "house"),
            claim("es", "casa", "Familia.", "en", "house"),
            claim("es", "casa", "Empresa.", "pt", "casa"),
        ],
        key=lambda c: tuple(c.values()),
    )


def test_row_translations_use_the_position_when_senses_have_no_number(
    tmp_path: Path,
) -> None:
    claims = read(
        tmp_path,
        "pt",
        [
            {
                "word": "casa",
                "pos": "noun",
                "lang_code": "pt",
                "senses": [{"glosses": ["Moradia."]}, {"glosses": ["Lar."]}],
                "translations": [{"word": "casa", "lang_code": "es", "sense_index": 2}],
            }
        ],
        {"es", "pt"},
    )

    assert claims == [claim("pt", "casa", "Lar.", "es", "casa")]


def test_sense_translations_belong_to_their_sense(tmp_path: Path) -> None:
    claims = read(
        tmp_path,
        "en",
        [
            {
                "word": "free",
                "pos": "adj",
                "lang_code": "en",
                "senses": [
                    {
                        "glosses": ["Not imprisoned."],
                        "translations": [
                            {
                                "word": "libre",
                                "lang_code": "es",
                                "sense": "not imprisoned",
                            },
                            {
                                "word": "livre",
                                "lang_code": "pt",
                                "sense": "not imprisoned",
                            },
                        ],
                    },
                    {"glosses": ["Costing nothing."]},
                ],
                "translations": [
                    {"word": "gratis", "lang_code": "es", "sense": "no cost"}
                ],
            }
        ],
        {"en", "es", "pt"},
    )

    assert sorted(claim_["target_lemma"] for claim_ in claims) == ["libre", "livre"]
    assert {claim_["source_gloss"] for claim_ in claims} == {"Not imprisoned."}
    assert {claim_["part_of_speech"] for claim_ in claims} == {"ADJ"}


def test_form_of_rows_give_no_claims(tmp_path: Path) -> None:
    claims = read(
        tmp_path,
        "es",
        [
            {
                "word": "casas",
                "pos": "noun",
                "lang_code": "es",
                "tags": ["form-of"],
                "senses": [{"glosses": ["Plural de casa."], "sense_index": "1"}],
                "translations": [
                    {"word": "houses", "lang_code": "en", "sense_index": "1"}
                ],
            }
        ],
        {"en", "es"},
    )

    assert claims == []


def entries(*senses: tuple[str, str, str]) -> dict[str, list[dict[str, Any]]]:
    by_language: dict[str, list[dict[str, Any]]] = {}
    for tag, lemma, gloss in senses:
        language_entries = by_language.setdefault(tag, [])
        for record in language_entries:
            if record["lexical_entry"]["lemma"] == lemma:
                record["lexical_entry"]["senses"].append({"source_gloss": gloss})
                break
        else:
            language_entries.append(
                {
                    "lexical_entry": {
                        "language_tag": tag,
                        "lemma": lemma,
                        "part_of_speech": "NOUN",
                        "senses": [{"source_gloss": gloss}],
                    }
                }
            )
    return by_language


def pairs(records: list[dict[str, Any]]) -> list[tuple[str, str, str, str]]:
    return [
        (
            record["sense_translation"]["sense_a"]["lemma"],
            record["sense_translation"]["sense_a"]["source_gloss"],
            record["sense_translation"]["sense_b"]["lemma"],
            record["sense_translation"]["sense_b"]["source_gloss"],
        )
        for record in records
    ]


def test_a_pair_needs_both_senses_to_name_each_other() -> None:
    catalog = entries(
        ("es", "casa", "Vivienda."),
        ("es", "casa", "Empresa."),
        ("en", "house", "A building."),
        ("en", "company", "A business."),
    )
    claims = [
        claim("es", "casa", "Vivienda.", "en", "house"),
        claim("en", "house", "A building.", "es", "casa"),
        claim("es", "casa", "Empresa.", "en", "company"),
    ]

    records = treat_dump_translations(claims, catalog)

    assert pairs(records) == [("house", "A building.", "casa", "Vivienda.")]


def test_a_pair_the_other_side_does_not_confirm_is_left_out() -> None:
    catalog = entries(("es", "casa", "Vivienda."), ("en", "house", "A building."))
    claims = [claim("es", "casa", "Vivienda.", "en", "house")]

    assert treat_dump_translations(claims, catalog) == []


def test_several_senses_confirming_the_same_sense_give_no_pair() -> None:
    catalog = entries(
        ("es", "libre", "Sin prisión."),
        ("en", "free", "Not imprisoned."),
        ("en", "free", "Without obligations."),
    )
    claims = [
        claim("es", "libre", "Sin prisión.", "en", "free"),
        claim("en", "free", "Not imprisoned.", "es", "libre"),
        claim("en", "free", "Without obligations.", "es", "libre"),
    ]

    assert treat_dump_translations(claims, catalog) == []


def test_a_claim_for_a_sense_missing_from_the_catalog_gives_no_pair() -> None:
    catalog = entries(("es", "casa", "Vivienda."), ("en", "house", "A building."))
    claims = [
        claim("es", "casa", "Otra.", "en", "house"),
        claim("en", "house", "A building.", "es", "casa"),
    ]

    assert treat_dump_translations(claims, catalog) == []


def test_the_pair_starts_with_the_language_that_sorts_first() -> None:
    catalog = entries(("es", "casa", "Vivienda."), ("en", "house", "A building."))
    claims = [
        claim("es", "casa", "Vivienda.", "en", "house"),
        claim("en", "house", "A building.", "es", "casa"),
    ]

    record = treat_dump_translations(claims, catalog)[0]["sense_translation"]

    assert record["sense_a"]["language_tag"] == "en"
    assert record["sense_b"]["language_tag"] == "es"


def test_row_synonyms_follow_the_sense_numbers(tmp_path: Path) -> None:
    claims = read(
        tmp_path,
        "es",
        [
            {
                "word": "japonés",
                "pos": "adj",
                "lang_code": "es",
                "senses": [{"glosses": ["De Japón."], "sense_index": "1"}],
                "synonyms": [
                    {"word": "nipón", "sense_index": "1"},
                    {"word": "japón"},
                ],
            }
        ],
        {"es"},
        "synonyms",
    )

    assert claims == [
        {
            "language_tag": "es",
            "lemma": "japonés",
            "part_of_speech": "ADJ",
            "source_gloss": "De Japón.",
            "target_language_tag": "es",
            "target_lemma": "nipón",
        }
    ]


def test_sense_synonyms_belong_to_their_sense(tmp_path: Path) -> None:
    claims = read(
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
                        "synonyms": [{"word": "unfettered"}],
                    },
                    {"glosses": ["Costing nothing."]},
                ],
            }
        ],
        {"en"},
        "synonyms",
    )

    assert [(c["source_gloss"], c["target_lemma"]) for c in claims] == [
        ("Unconstrained.", "unfettered")
    ]


def test_synonyms_need_both_senses_to_name_each_other() -> None:
    catalog = entries(
        ("es", "nipón", "De Japón."),
        ("es", "japonés", "De Japón."),
        ("es", "japón", "Estado asiático."),
    )
    claims = [
        claim("es", "japonés", "De Japón.", "es", "nipón"),
        claim("es", "nipón", "De Japón.", "es", "japonés"),
        claim("es", "japonés", "De Japón.", "es", "japón"),
    ]

    records = treat_dump_synonyms(claims, catalog)

    assert records == [
        {
            "sense_synonym": {
                "language_tag": "es",
                "sense_a": {
                    "lemma": "japonés",
                    "part_of_speech": "NOUN",
                    "source_gloss": "De Japón.",
                },
                "sense_b": {
                    "lemma": "nipón",
                    "part_of_speech": "NOUN",
                    "source_gloss": "De Japón.",
                },
            }
        }
    ]
