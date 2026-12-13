from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from vocabulary_dataset.profiles import get_profile
from vocabulary_dataset.treatment import treat_dump


def treat(tmp_path: Path, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    dump_path = tmp_path / "es.jsonl"
    dump_path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )
    output_path = tmp_path / "lexical-entries.json"
    treat_dump(get_profile("es"), dump_path, output_path)
    records = json.loads(output_path.read_text(encoding="utf-8"))
    return [record["lexical_entry"] for record in records]


def row(word: str, pos: str, glosses: list[str], **extra: Any) -> dict[str, Any]:
    return {
        "word": word,
        "pos": pos,
        "lang_code": "es",
        "senses": [{"glosses": [gloss]} for gloss in glosses],
        **extra,
    }


def forms_of(entry: dict[str, Any]) -> dict[str, dict[str, str]]:
    return {form["text"]: form["features"] for form in entry["forms"]}


def test_verb_keeps_simple_forms_with_their_features(tmp_path: Path) -> None:
    entries = treat(
        tmp_path,
        [
            row(
                "llegar",
                "verb",
                ["Acción de terminar un viaje."],
                forms=[
                    {"form": "haber llegado", "tags": ["impersonal", "infinitive"]},
                    {"form": "llegando", "tags": ["impersonal", "gerund"]},
                    {"form": "llegado", "tags": ["impersonal", "participle"]},
                    {
                        "form": "llego",
                        "tags": ["first-person", "singular", "indicative", "present"],
                    },
                    {
                        "form": "llegás",
                        "tags": [
                            "second-person",
                            "singular",
                            "vos-form",
                            "indicative",
                            "present",
                        ],
                    },
                    {
                        "form": "llegué",
                        "tags": [
                            "first-person",
                            "singular",
                            "indicative",
                            "present",
                            "perfect",
                        ],
                    },
                    {
                        "form": "llegaba",
                        "tags": [
                            "first-person",
                            "singular",
                            "indicative",
                            "past",
                            "imperfect",
                        ],
                    },
                    {
                        "form": "llegara",
                        "tags": [
                            "first-person",
                            "singular",
                            "subjunctive",
                            "past",
                            "imperfect",
                        ],
                    },
                    {
                        "form": "llegaría",
                        "tags": ["first-person", "singular", "conditional"],
                    },
                    {
                        "form": "llegaré",
                        "tags": ["first-person", "singular", "indicative", "future"],
                    },
                    {
                        "form": "llega",
                        "tags": [
                            "second-person",
                            "singular",
                            "imperative",
                            "present",
                        ],
                    },
                ],
            )
        ],
    )

    assert len(entries) == 1
    assert entries[0]["part_of_speech"] == "VERB"
    finite = {"VerbForm": "Fin", "Person": "1", "Number": "Sing"}
    assert forms_of(entries[0]) == {
        "llegar": {"VerbForm": "Inf"},
        "llegando": {"VerbForm": "Ger"},
        "llegado": {"VerbForm": "Part"},
        "llego": {**finite, "Mood": "Ind", "Tense": "Pres"},
        "llegué": {**finite, "Mood": "Ind", "Tense": "Past"},
        "llegaba": {**finite, "Mood": "Ind", "Tense": "Imp"},
        "llegara": {**finite, "Mood": "Sub", "Tense": "Imp"},
        "llegaría": {**finite, "Mood": "Cnd"},
        "llegaré": {**finite, "Mood": "Ind", "Tense": "Fut"},
        "llega": {
            "VerbForm": "Fin",
            "Mood": "Imp",
            "Person": "2",
            "Number": "Sing",
        },
    }


def test_rows_of_one_lexical_entry_are_merged(tmp_path: Path) -> None:
    entries = treat(
        tmp_path,
        [
            row(
                "llegar",
                "verb",
                ["Acción de terminar un viaje."],
                tags=["intransitive"],
            ),
            row(
                "llegar",
                "verb",
                ["Allegar, juntar."],
                tags=["transitive"],
                forms=[{"form": "llegando", "tags": ["impersonal", "gerund"]}],
            ),
        ],
    )

    assert len(entries) == 1
    assert [sense["source_gloss"] for sense in entries[0]["senses"]] == [
        "Acción de terminar un viaje.",
        "Allegar, juntar.",
    ]
    assert "llegando" in forms_of(entries[0])


def test_entries_that_only_inflect_another_entry_are_skipped(tmp_path: Path) -> None:
    entries = treat(
        tmp_path,
        [
            {
                "word": "llegué",
                "pos": "verb",
                "lang_code": "es",
                "tags": ["form-of"],
                "senses": [
                    {
                        "glosses": ["Primera persona del singular de llegar."],
                        "tags": ["form-of"],
                        "form_of": [{"word": "llegar"}],
                    }
                ],
            },
            row("llegar", "verb", ["Acción de terminar un viaje."]),
        ],
    )

    assert [entry["lemma"] for entry in entries] == ["llegar"]


def test_rows_marked_as_forms_are_skipped_even_when_their_senses_are_not(
    tmp_path: Path,
) -> None:
    entries = treat(
        tmp_path,
        [
            row(
                "calzado",
                "verb",
                ["Participio de calzar."],
                pos_title="Forma verbal",
                tags=["form-of"],
            ),
            row("calzar", "verb", ["Cubrir el pie."]),
        ],
    )

    assert [entry["lemma"] for entry in entries] == ["calzar"]


def test_noun_with_one_gender_fixes_it_in_the_sense(tmp_path: Path) -> None:
    entries = treat(
        tmp_path,
        [
            row(
                "capital",
                "noun",
                ["Población donde está la sede del poder."],
                tags=["feminine"],
                forms=[{"form": "capitales", "tags": ["plural"]}],
            ),
            row(
                "capital",
                "noun",
                ["Conjunto de bienes en dinero."],
                tags=["masculine"],
                forms=[{"form": "capitales", "tags": ["plural"]}],
            ),
        ],
    )

    assert len(entries) == 1
    assert forms_of(entries[0]) == {
        "capital": {"Number": "Sing"},
        "capitales": {"Number": "Plur"},
    }
    senses = {
        sense["source_gloss"]: (sense["features"], sense["presentation_text"])
        for sense in entries[0]["senses"]
    }
    assert senses == {
        "Población donde está la sede del poder.": ({"Gender": "Fem"}, "la capital"),
        "Conjunto de bienes en dinero.": ({"Gender": "Masc"}, "el capital"),
    }


def test_noun_whose_gender_follows_the_referent_has_gender_in_its_forms(
    tmp_path: Path,
) -> None:
    entries = treat(
        tmp_path,
        [
            row(
                "niño",
                "noun",
                ["Persona de poca edad."],
                tags=["feminine", "masculine"],
                forms=[
                    {"form": "niños", "tags": ["plural"]},
                    {"form": "niña", "tags": ["feminine"]},
                    {"form": "niñas", "tags": ["feminine", "plural"]},
                ],
            )
        ],
    )

    assert forms_of(entries[0]) == {
        "niño": {"Gender": "Masc", "Number": "Sing"},
        "niños": {"Gender": "Masc", "Number": "Plur"},
        "niña": {"Gender": "Fem", "Number": "Sing"},
        "niñas": {"Gender": "Fem", "Number": "Plur"},
    }
    assert entries[0]["senses"][0]["features"] == {}
    assert entries[0]["senses"][0]["presentation_text"] == "niño"


def test_feminine_noun_starting_with_a_stressed_a_takes_el(tmp_path: Path) -> None:
    entries = treat(
        tmp_path,
        [
            row(
                "agua",
                "noun",
                ["Líquido transparente."],
                tags=["feminine"],
                hyphenations=[{"parts": ["a", "gua"]}],
                categories=["ES:Palabras llanas"],
            ),
            row(
                "amiga",
                "noun",
                ["Persona con amistad."],
                tags=["feminine"],
                hyphenations=[{"parts": ["a", "mi", "ga"]}],
                categories=["ES:Palabras llanas"],
            ),
            row("águila", "noun", ["Ave rapaz."], tags=["feminine"]),
            row("ardilla", "noun", ["Roedor pequeño."], tags=["feminine"]),
        ],
    )

    presentation = {e["lemma"]: e["senses"][0]["presentation_text"] for e in entries}
    assert presentation == {
        "agua": "el agua",
        "amiga": "la amiga",
        "águila": "el águila",
        "ardilla": "la ardilla",
    }


def test_adjective_forms_carry_gender_and_number(tmp_path: Path) -> None:
    entries = treat(
        tmp_path,
        [
            row(
                "largo",
                "adj",
                ["Que tiene longitud."],
                forms=[
                    {"form": "largos", "tags": ["plural"]},
                    {"form": "larga", "tags": ["feminine"]},
                    {"form": "largas", "tags": ["feminine", "plural"]},
                    {"form": "larguísimo", "tags": ["superlative"]},
                ],
            ),
            row(
                "grande",
                "adj",
                ["De tamaño mayor."],
                forms=[{"form": "grandes", "tags": ["plural"]}],
            ),
        ],
    )

    by_lemma = {entry["lemma"]: forms_of(entry) for entry in entries}
    assert by_lemma["largo"] == {
        "largo": {"Gender": "Masc", "Number": "Sing"},
        "largos": {"Gender": "Masc", "Number": "Plur"},
        "larga": {"Gender": "Fem", "Number": "Sing"},
        "largas": {"Gender": "Fem", "Number": "Plur"},
    }
    assert by_lemma["grande"] == {
        "grande": {"Number": "Sing"},
        "grandes": {"Number": "Plur"},
    }


def test_sense_varieties_come_from_country_tags(tmp_path: Path) -> None:
    entry_row = row(
        "billete", "noun", ["Papel impreso.", "Dinero."], tags=["masculine"]
    )
    entry_row["senses"][1]["tags"] = ["America", "Spain", "colloquial", "Andalusia"]

    entries = treat(tmp_path, [entry_row])

    assert [sense["variety_tags"] for sense in entries[0]["senses"]] == [
        [],
        ["es-419", "es-ES"],
    ]


def test_form_varieties_come_from_country_tags(tmp_path: Path) -> None:
    entries = treat(
        tmp_path,
        [
            row(
                "adscribir",
                "verb",
                ["Inscribir."],
                forms=[
                    {
                        "form": "adscripto",
                        "tags": ["impersonal", "participle", "Argentina", "Uruguay"],
                    }
                ],
            )
        ],
    )

    form = next(form for form in entries[0]["forms"] if form["text"] == "adscripto")
    assert form["variety_tags"] == ["es-AR", "es-UY"]


def test_parts_of_speech_are_universal_dependencies_tags(tmp_path: Path) -> None:
    entries = treat(
        tmp_path,
        [
            row("y", "conj", ["Une."], pos_title="Conjunción copulativa"),
            row("que", "conj", ["Introduce."], pos_title="Conjunción subordinante"),
            row("o", "conj", ["Alternativa."], pos_title="Conjunción"),
            row("sobre", "prep", ["Encima de."]),
            row("Madrid", "name", ["Capital de España."]),
            row("a tiempo", "phrase", ["Sin retraso."]),
        ],
    )

    assert {entry["lemma"]: entry["part_of_speech"] for entry in entries} == {
        "y": "CCONJ",
        "que": "SCONJ",
        "o": "CCONJ",
        "sobre": "ADP",
        "Madrid": "PROPN",
    }


def test_output_is_ordered_and_repeatable(tmp_path: Path) -> None:
    rows = [row("zapato", "noun", ["Calzado."]), row("abeja", "noun", ["Insecto."])]
    dump_path = tmp_path / "es.jsonl"
    dump_path.write_text(
        "\n".join(json.dumps(item) for item in rows) + "\n", encoding="utf-8"
    )
    first = tmp_path / "first.json"
    second = tmp_path / "second.json"

    treat_dump(get_profile("es"), dump_path, first)
    treat_dump(get_profile("es"), dump_path, second)

    assert first.read_bytes() == second.read_bytes()
    lemmas = [r["lexical_entry"]["lemma"] for r in json.loads(first.read_text())]
    assert lemmas == ["abeja", "zapato"]


def test_the_output_directory_is_created(tmp_path: Path) -> None:
    dump_path = tmp_path / "es.jsonl"
    dump_path.write_text(
        json.dumps(row("casa", "noun", ["Edificio."]), ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    output_path = tmp_path / "treated_data" / "es" / "lexical-entries.json"

    treat_dump(get_profile("es"), dump_path, output_path)

    assert output_path.exists()
