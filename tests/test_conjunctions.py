from __future__ import annotations

from typing import Any

import pytest

from vocabulary_dataset.profiles import get_profile


def conjunction(tag: str, title: str | None, *glosses: str) -> dict[str, Any]:
    row: dict[str, Any] = {
        "pos": "conj",
        "lang_code": tag,
        "senses": [{"glosses": [gloss]} for gloss in glosses],
    }
    if title is not None:
        row["pos_title"] = title
    return row


@pytest.mark.parametrize(
    ("tag", "title", "glosses", "part_of_speech"),
    [
        ("es", "Conjunción adversativa", ["Pero."], "CCONJ"),
        ("es", "Conjunción subordinante", ["Introduce una oración."], "SCONJ"),
        (
            "es",
            "Conjunción",
            ["Conjunción disyuntiva que denota diferencia o alternativa."],
            "CCONJ",
        ),
        (
            "es",
            "Conjunción",
            ["Introduce una oración subordinada sustantiva con función de sujeto."],
            "SCONJ",
        ),
        ("es", "Conjunción", ["Introduce una oración que explica la causa."], None),
        (
            "es",
            "Conjunción",
            ["Conjunción disyuntiva.", "Introduce una oración subordinada."],
            None,
        ),
        (
            "pt",
            "Conjunção",
            ["conjunção coordenativa adversativa, indicando contraste"],
            "CCONJ",
        ),
        ("pt", "Conjunção", ["conjunção subordinativa causal: porque, pois"], "SCONJ"),
        (
            "pt",
            "Conjunção",
            ["orações subordinadas integrantes", "coordenadas explicativas"],
            None,
        ),
        ("pt", "Conjunção", ["apesar de"], None),
        (
            "en",
            None,
            ["as a coordinating conjunction; expressing two elements taken together"],
            "CCONJ",
        ),
        ("en", None, ["as a subordinating conjunction; because"], "SCONJ"),
        ("en", None, ["however, although, nevertheless"], None),
    ],
)
def test_conjunction_type_comes_from_the_dump_text(
    tag: str, title: str | None, glosses: list[str], part_of_speech: str | None
) -> None:
    row = conjunction(tag, title, *glosses)

    assert get_profile(tag).part_of_speech_of_row(row) == part_of_speech
