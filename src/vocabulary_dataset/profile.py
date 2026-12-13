from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from vocabulary_dataset.schemas import PartOfSpeech


def no_inflection(row: dict[str, Any]) -> tuple[str, set[str]] | None:
    return None


@dataclass(frozen=True)
class LanguageProfile:
    tag: str
    part_of_speech_of_row: Callable[[dict[str, Any]], PartOfSpeech | None]
    variety_tag_by_country_tag: dict[str, str]
    verb_form_features: Callable[[set[str]], dict[str, str] | None]
    presentation_text: Callable[[dict[str, Any], str, str, str | None], str]
    inflection_tags_of_row: Callable[[dict[str, Any]], tuple[str, set[str]] | None] = (
        field(default=no_inflection)
    )
    skipped_gloss_prefixes: tuple[str, ...] = ()
    examples_after_quotation_are_quotations: bool = False
    examples_without_example_type_are_quotations: bool = False
    examples_that_start_with_a_year_are_quotations: bool = False
    # The keys are the Kaikki tags of a pronunciation in lower case.
    regions_by_pronunciation_tag: dict[str, tuple[str, ...]] = field(
        default_factory=dict
    )
    variety_tag_by_region: dict[str, str] = field(default_factory=dict)
