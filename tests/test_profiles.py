import json
from pathlib import Path

import pytest

from vocabulary_data_treatment.pinned_dump import load_pinned_dump
from vocabulary_data_treatment.profile import LanguageProfile
from vocabulary_data_treatment.profiles import PROFILES, get_profile
from vocabulary_data_treatment.treatment import treat_dump


def test_get_profile_rejects_a_language_without_a_profile() -> None:
    with pytest.raises(KeyError):
        get_profile("xx")


def test_every_profile_has_a_pinned_dump() -> None:
    for tag in PROFILES:
        assert load_pinned_dump(tag).url.startswith("https://kaikki.org/")


def test_treat_dump_uses_the_profile_of_its_language(tmp_path: Path) -> None:
    profile = LanguageProfile(
        tag="pt",
        part_of_speech_of_row=lambda row: "NOUN" if row["pos"] == "noun" else None,
        variety_tag_by_country_tag={"Brazil": "pt-BR"},
        verb_form_features=lambda tags: None,
        presentation_text=lambda row, lemma, part_of_speech, gender: f"o {lemma}",
    )
    rows = [
        {
            "word": "bilhete",
            "pos": "noun",
            "lang_code": "pt",
            "senses": [{"glosses": ["Papel."], "tags": ["Brazil"]}],
        },
        {
            "word": "billete",
            "pos": "noun",
            "lang_code": "es",
            "senses": [{"glosses": ["Papel."]}],
        },
    ]
    dump_path = tmp_path / "pt.jsonl"
    dump_path.write_text("\n".join(json.dumps(row) for row in rows) + "\n")
    output_path = tmp_path / "pt.json"

    treat_dump(profile, dump_path, output_path)

    entries = [r["lexical_entry"] for r in json.loads(output_path.read_text())]
    assert [entry["language_tag"] for entry in entries] == ["pt"]
    assert entries[0]["senses"][0]["presentation_text"] == "o bilhete"
    assert entries[0]["senses"][0]["variety_tags"] == ["pt-BR"]
