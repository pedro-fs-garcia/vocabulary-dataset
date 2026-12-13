from __future__ import annotations

import json
import tracemalloc
from pathlib import Path
from typing import Any

import pytest

from vocabulary_dataset import treated_files, treatment
from vocabulary_dataset.profiles import get_profile
from vocabulary_dataset.treatment import treat_dump


def treat(tmp_path: Path, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    dump_path = tmp_path / "pt.jsonl"
    dump_path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )
    output_path = tmp_path / "pt.json"
    treat_dump(get_profile("pt"), dump_path, output_path)
    return [r["lexical_entry"] for r in json.loads(output_path.read_text())]


def row(word: str, pos: str, glosses: list[str], **extra: Any) -> dict[str, Any]:
    return {
        "word": word,
        "pos": pos,
        "lang_code": "pt",
        "senses": [{"glosses": [gloss]} for gloss in glosses],
        **extra,
    }


def form_of_row(word: str, pos: str, gloss: str, lemma: str) -> dict[str, Any]:
    return {
        "word": word,
        "pos": pos,
        "lang_code": "pt",
        "tags": ["form-of"],
        "senses": [
            {"glosses": [gloss], "tags": ["form-of"], "form_of": [{"word": lemma}]}
        ],
    }


def forms_of(entry: dict[str, Any]) -> dict[str, dict[str, str]]:
    return {form["text"]: form["features"] for form in entry["forms"]}


def test_verb_forms_follow_the_portuguese_tags(tmp_path: Path) -> None:
    person = ["singular", "first-person"]
    entries = treat(
        tmp_path,
        [
            row(
                "chegar",
                "verb",
                ["vir"],
                forms=[
                    {"form": "chegando", "tags": ["gerund"]},
                    {"form": "chegado", "tags": ["participle"]},
                    {"form": "chego", "tags": [*person, "indicative", "present"]},
                    {"form": "cheguei", "tags": [*person, "indicative", "past"]},
                    {
                        "form": "chegava",
                        "tags": [*person, "indicative", "past", "continuative"],
                    },
                    {
                        "form": "chegarei",
                        "tags": [*person, "indicative", "future", "present"],
                    },
                    {
                        "form": "chegaria",
                        "tags": [*person, "indicative", "future", "past"],
                    },
                    {
                        "form": "chegue",
                        "tags": [*person, "subjunctive", "conjunctive", "present"],
                    },
                    {"form": "chegara", "tags": [*person, "indicative", "pluperfect"]},
                    {
                        "form": "chega",
                        "tags": [
                            "singular",
                            "second-person",
                            "imperative",
                            "affirmative",
                        ],
                    },
                    {
                        "form": "não chegues",
                        "tags": ["singular", "second-person", "imperative", "negative"],
                    },
                ],
            )
        ],
    )

    finite = {"VerbForm": "Fin", "Person": "1", "Number": "Sing"}
    assert forms_of(entries[0]) == {
        "chegar": {"VerbForm": "Inf"},
        "chegando": {"VerbForm": "Ger"},
        "chegado": {"VerbForm": "Part"},
        "chego": {**finite, "Mood": "Ind", "Tense": "Pres"},
        "cheguei": {**finite, "Mood": "Ind", "Tense": "Past"},
        "chegava": {**finite, "Mood": "Ind", "Tense": "Imp"},
        "chegarei": {**finite, "Mood": "Ind", "Tense": "Fut"},
        "chegaria": {**finite, "Mood": "Cnd"},
        "chegue": {**finite, "Mood": "Sub", "Tense": "Pres"},
        "chega": {"VerbForm": "Fin", "Mood": "Imp", "Person": "2", "Number": "Sing"},
    }


def test_noun_forms_come_from_the_rows_that_inflect_it(tmp_path: Path) -> None:
    entries = treat(
        tmp_path,
        [
            row("menino", "noun", ["criança do gênero masculino"], tags=["masculine"]),
            form_of_row("meninos", "noun", "plural de menino", "menino"),
            form_of_row("menina", "noun", "feminino de menino", "menino"),
            form_of_row("meninas", "noun", "feminino plural de menino", "menino"),
            row("bilhete", "noun", ["papel"], tags=["masculine"]),
            form_of_row("bilhetes", "noun", "plural de bilhete", "bilhete"),
        ],
    )

    by_lemma = {entry["lemma"]: entry for entry in entries}
    assert sorted(by_lemma) == ["bilhete", "menino"]
    assert forms_of(by_lemma["menino"]) == {
        "menino": {"Gender": "Masc", "Number": "Sing"},
        "meninos": {"Gender": "Masc", "Number": "Plur"},
        "menina": {"Gender": "Fem", "Number": "Sing"},
        "meninas": {"Gender": "Fem", "Number": "Plur"},
    }
    assert forms_of(by_lemma["bilhete"]) == {
        "bilhete": {"Number": "Sing"},
        "bilhetes": {"Number": "Plur"},
    }


def test_rows_marked_as_forms_that_inflect_no_noun_make_no_lexical_entry(
    tmp_path: Path,
) -> None:
    entries = treat(
        tmp_path,
        [
            row("chegar", "verb", ["vir"]),
            form_of_row(
                "chegou",
                "verb",
                "terceira pessoa do pretérito perfeito do indicativo de chegar.",
                "chegar",
            ),
            row("chicote", "noun", ["tira de couro"], tags=["masculine"]),
            form_of_row("chicotinho", "noun", "diminutivo de chicote", "chicote"),
            {
                "word": "dois",
                "pos": "noun",
                "lang_code": "pt",
                "tags": ["form-of"],
                "senses": [{"glosses": ["plural de dois"]}],
            },
        ],
    )

    assert sorted(entry["lemma"] for entry in entries) == ["chegar", "chicote"]


def test_a_noun_with_the_raw_tag_proprio_is_a_proper_noun(tmp_path: Path) -> None:
    entries = treat(
        tmp_path,
        [
            row("Lagoa Azul", "noun", ["cidade imaginária"], raw_tags=["próprio"]),
            row("lagoa", "noun", ["pequeno lago"]),
        ],
    )

    assert {entry["lemma"]: entry["part_of_speech"] for entry in entries} == {
        "Lagoa Azul": "PROPN",
        "lagoa": "NOUN",
    }


def test_presentation_text_has_the_portuguese_article_and_varieties(
    tmp_path: Path,
) -> None:
    entries = treat(
        tmp_path,
        [
            row("bilhete", "noun", ["papel"], tags=["masculine"]),
            row("água", "noun", ["líquido"], tags=["feminine"]),
            {
                **row("trem", "noun", ["comboio"], tags=["masculine"]),
                "senses": [{"glosses": ["comboio"], "tags": ["Brazilian", "Portugal"]}],
            },
        ],
    )

    by_lemma = {entry["lemma"]: entry["senses"][0] for entry in entries}
    assert by_lemma["bilhete"]["presentation_text"] == "o bilhete"
    assert by_lemma["água"]["presentation_text"] == "a água"
    assert by_lemma["trem"]["variety_tags"] == ["pt-BR", "pt-PT"]


def test_senses_that_only_spell_another_word_differently_are_skipped(
    tmp_path: Path,
) -> None:
    entries = treat(
        tmp_path,
        [
            row("'cê", "pron", ["grafia alternativa de cê"]),
            row("cê", "pron", ["Forma alternativa de você", "tu ou você"]),
            row("tá", "intj", ["Ortografia antiga de está"]),
            row(
                "bilhete",
                "noun",
                ["variante ortográfica de bilhete"],
                tags=["masculine"],
            ),
        ],
    )

    assert {e["lemma"]: [s["source_gloss"] for s in e["senses"]] for e in entries} == {
        "cê": ["tu ou você"],
        "bilhete": ["variante ortográfica de bilhete"],
    }


def test_an_entry_whose_rows_fall_in_different_chunks_is_treated_whole(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(treatment, "CHUNK_CHARACTER_CAP", 1)
    monkeypatch.setattr(treated_files, "CHUNK_CHARACTER_CAP", 1)

    entries = treat(
        tmp_path,
        [
            row("menino", "noun", ["criança do gênero masculino"], tags=["masculine"]),
            row("bilhete", "noun", ["papel"], tags=["masculine"]),
            form_of_row("meninos", "noun", "plural de menino", "menino"),
            row("menino", "noun", ["filho pequeno"], tags=["masculine"]),
        ],
    )

    by_lemma = {entry["lemma"]: entry for entry in entries}
    assert [entry["lemma"] for entry in entries] == ["bilhete", "menino"]
    assert [sense["source_gloss"] for sense in by_lemma["menino"]["senses"]] == [
        "criança do gênero masculino",
        "filho pequeno",
    ]
    assert "meninos" in forms_of(by_lemma["menino"])


def test_memory_stays_within_a_few_chunks_however_large_the_dump(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cap = 1_000_000
    monkeypatch.setattr(treatment, "CHUNK_CHARACTER_CAP", cap)
    monkeypatch.setattr(treated_files, "CHUNK_CHARACTER_CAP", cap)
    dump_path = tmp_path / "pt.jsonl"
    with dump_path.open("w", encoding="utf-8") as dump:
        for number in range(6_000):
            gloss = f"{number} " + "papel dobrado " * 140
            dump.write(
                json.dumps(
                    row(f"palavra{number:05}", "noun", [gloss]), ensure_ascii=False
                )
                + "\n"
            )

    tracemalloc.start()
    try:
        treat_dump(get_profile("pt"), dump_path, tmp_path / "pt.json")
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()

    assert dump_path.stat().st_size > 10 * cap
    assert peak < 6 * cap
