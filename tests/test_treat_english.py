from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from vocabulary_dataset.profiles import get_profile
from vocabulary_dataset.treatment import treat_dump


def treat(tmp_path: Path, rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    dump_path = tmp_path / "en.jsonl"
    dump_path.write_text(
        "\n".join(json.dumps(row, ensure_ascii=False) for row in rows) + "\n",
        encoding="utf-8",
    )
    output_path = tmp_path / "en.json"
    treat_dump(get_profile("en"), dump_path, output_path)
    return [r["lexical_entry"] for r in json.loads(output_path.read_text())]


def row(
    word: str, pos: str, senses: list[dict[str, Any]], **extra: Any
) -> dict[str, Any]:
    return {"word": word, "pos": pos, "lang_code": "en", "senses": senses, **extra}


def forms_of(entry: dict[str, Any]) -> dict[str, dict[str, str]]:
    return {form["text"]: form["features"] for form in entry["forms"]}


def test_verb_forms_follow_the_english_tags(tmp_path: Path) -> None:
    entries = treat(
        tmp_path,
        [
            row(
                "run",
                "verb",
                [{"glosses": ["To move quickly."]}],
                forms=[
                    {"form": "runs", "tags": ["present", "singular", "third-person"]},
                    {"form": "running", "tags": ["participle", "present"]},
                    {"form": "ran", "tags": ["past"]},
                    {"form": "run", "tags": ["participle", "past"]},
                    {"form": "rin", "tags": ["alternative", "obsolete"]},
                ],
            )
        ],
    )

    assert forms_of(entries[0]) == {
        "run": {"VerbForm": "Part", "Tense": "Past"},
        "runs": {
            "VerbForm": "Fin",
            "Mood": "Ind",
            "Tense": "Pres",
            "Person": "3",
            "Number": "Sing",
        },
        "running": {"VerbForm": "Part", "Tense": "Pres"},
        "ran": {"VerbForm": "Fin", "Mood": "Ind", "Tense": "Past"},
    }
    assert {"VerbForm": "Inf"} in [
        form["features"] for form in entries[0]["forms"] if form["text"] == "run"
    ]


def test_verb_presentation_text_has_the_infinitive_marker(tmp_path: Path) -> None:
    entries = treat(
        tmp_path, [row("pay", "verb", [{"glosses": ["To give money in exchange."]}])]
    )

    assert entries[0]["senses"][0]["presentation_text"] == "to pay"


def test_nouns_have_number_but_no_gender(tmp_path: Path) -> None:
    entries = treat(
        tmp_path,
        [
            row(
                "ticket",
                "noun",
                [{"glosses": ["A slip of paper."]}],
                forms=[{"form": "tickets", "tags": ["plural"]}],
            )
        ],
    )

    assert forms_of(entries[0]) == {
        "ticket": {"Number": "Sing"},
        "tickets": {"Number": "Plur"},
    }
    assert entries[0]["senses"][0]["features"] == {}
    assert entries[0]["senses"][0]["presentation_text"] == "the ticket"


def test_senses_use_the_most_specific_gloss_and_skip_alternative_forms(
    tmp_path: Path,
) -> None:
    entries = treat(
        tmp_path,
        [
            row(
                "colour",
                "noun",
                [
                    {
                        "glosses": ["Visual appearance.", "A hue."],
                        "tags": ["UK", "Canada"],
                    },
                    {"glosses": ["Alternative spelling of color."], "tags": ["alt-of"]},
                ],
            ),
            row(
                "tickets",
                "noun",
                [{"glosses": ["plural of ticket"], "tags": ["form-of"]}],
            ),
        ],
    )

    assert [entry["lemma"] for entry in entries] == ["colour"]
    assert [s["source_gloss"] for s in entries[0]["senses"]] == ["A hue."]
    assert entries[0]["senses"][0]["variety_tags"] == ["en-CA", "en-GB"]
