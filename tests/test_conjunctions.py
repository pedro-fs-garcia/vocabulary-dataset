from __future__ import annotations

from typing import Any

import pytest

from vocabulary_dataset.profiles import get_profile


def conjunction(
    tag: str, lemma: str, title: str | None = None, examples: tuple[str, ...] = ()
) -> dict[str, Any]:
    row: dict[str, Any] = {
        "word": lemma,
        "pos": "conj",
        "lang_code": tag,
        "senses": [
            {
                "glosses": ["Une palabras."],
                "examples": [{"text": text} for text in examples],
            }
        ],
    }
    if title is not None:
        row["pos_title"] = title
    return row


@pytest.mark.parametrize(
    ("title", "lemma", "part_of_speech"),
    [
        ("Conjunción adversativa", "que", "CCONJ"),
        ("Conjunción subordinante", "y", "SCONJ"),
    ],
)
def test_the_spanish_title_decides_the_conjunction_type(
    title: str, lemma: str, part_of_speech: str
) -> None:
    row = conjunction("es", lemma, title)

    assert get_profile("es").part_of_speech_of_row(row) == part_of_speech


def test_spacy_tags_the_conjunction_in_its_usage_examples() -> None:
    row = conjunction("en", "so", examples=("Speak slowly so that they understand.",))

    assert get_profile("en").part_of_speech_of_row(row) == "SCONJ"


@pytest.mark.parametrize(
    ("tag", "lemma", "title", "part_of_speech"),
    [
        ("en", "because", None, "SCONJ"),
        ("pt", "ou", "Conjunção", "CCONJ"),
        ("es", "y", "Conjunción", "CCONJ"),
    ],
)
def test_spacy_tags_the_lemma_alone_when_the_examples_give_no_tag(
    tag: str, lemma: str, title: str | None, part_of_speech: str
) -> None:
    row = conjunction(tag, lemma, title, examples=("No hay nada aquí.",))

    assert get_profile(tag).part_of_speech_of_row(row) == part_of_speech


def test_a_conjunction_that_spacy_does_not_tag_as_a_conjunction_is_left_out() -> None:
    row = conjunction("en", "before")

    assert get_profile("en").part_of_speech_of_row(row) is None
