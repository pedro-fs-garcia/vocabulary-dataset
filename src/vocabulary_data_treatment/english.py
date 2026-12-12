from typing import Any

from vocabulary_data_treatment.conjunction import conjunction_part_of_speech
from vocabulary_data_treatment.profile import LanguageProfile
from vocabulary_data_treatment.schemas import PartOfSpeech

KAIKKI_PART_OF_SPEECH_TO_UD: dict[str, PartOfSpeech] = {
    "noun": "NOUN",
    "verb": "VERB",
    "adj": "ADJ",
    "adv": "ADV",
    "num": "NUM",
    "intj": "INTJ",
    "det": "DET",
    "article": "DET",
    "pron": "PRON",
    "prep": "ADP",
    "name": "PROPN",
}

KAIKKI_VARIETY_TAG_BY_TAG: dict[str, str] = {
    "Australia": "en-AU",
    "Canada": "en-CA",
    "India": "en-IN",
    "Ireland": "en-IE",
    "New-Zealand": "en-NZ",
    "South-Africa": "en-ZA",
    "UK": "en-GB",
    "US": "en-US",
}


def part_of_speech_of_row(row: dict[str, Any]) -> PartOfSpeech | None:
    pos = row.get("pos")
    if pos == "conj":
        return conjunction_part_of_speech(
            row, ("coordinating conjunction",), ("subordinating conjunction",)
        )
    return KAIKKI_PART_OF_SPEECH_TO_UD.get(pos) if isinstance(pos, str) else None


def verb_form_features(tags: set[str]) -> dict[str, str] | None:
    if tags == {"present", "singular", "third-person"}:
        return {
            "VerbForm": "Fin",
            "Mood": "Ind",
            "Tense": "Pres",
            "Person": "3",
            "Number": "Sing",
        }
    if tags == {"participle", "present"}:
        return {"VerbForm": "Part", "Tense": "Pres"}
    if tags == {"participle", "past"}:
        return {"VerbForm": "Part", "Tense": "Past"}
    if tags == {"past"}:
        return {"VerbForm": "Fin", "Mood": "Ind", "Tense": "Past"}
    return None


def presentation_text(
    row: dict[str, Any], lemma: str, part_of_speech: str, gender: str | None
) -> str:
    if part_of_speech == "VERB":
        return f"to {lemma}"
    if part_of_speech == "NOUN":
        return f"the {lemma}"
    return lemma


ENGLISH = LanguageProfile(
    tag="en",
    part_of_speech_of_row=part_of_speech_of_row,
    variety_tag_by_country_tag=KAIKKI_VARIETY_TAG_BY_TAG,
    verb_form_features=verb_form_features,
    presentation_text=presentation_text,
)
