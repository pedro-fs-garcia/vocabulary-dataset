from typing import Any

from vocabulary_data_treatment.schemas import PartOfSpeech


def conjunction_part_of_speech(
    row: dict[str, Any],
    coordinating_phrases: tuple[str, ...],
    subordinating_phrases: tuple[str, ...],
) -> PartOfSpeech | None:
    glosses = " ".join(
        gloss.lower()
        for sense in row.get("senses") or []
        for gloss in sense.get("glosses") or []
        if isinstance(gloss, str)
    )
    coordinating = any(phrase in glosses for phrase in coordinating_phrases)
    subordinating = any(phrase in glosses for phrase in subordinating_phrases)
    if coordinating == subordinating:
        return None
    return "CCONJ" if coordinating else "SCONJ"
