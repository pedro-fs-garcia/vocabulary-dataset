from typing import Any

from vocabulary_dataset.conjunction import conjunction_part_of_speech
from vocabulary_dataset.profile import LanguageProfile
from vocabulary_dataset.schemas import (
    KAIKKI_MOOD_TAGS,
    KAIKKI_NUMBER_TAGS,
    KAIKKI_PERSON_TAGS,
    PartOfSpeech,
)

KAIKKI_PART_OF_SPEECH_TO_UD: dict[str, PartOfSpeech] = {
    "noun": "NOUN",
    "verb": "VERB",
    "adj": "ADJ",
    "adv": "ADV",
    "num": "NUM",
    "intj": "INTJ",
    "article": "DET",
    "pron": "PRON",
    "prep": "ADP",
    "name": "PROPN",
}

COORDINATING_CONJUNCTION_TITLES = (
    "copulativa",
    "adversativa",
    "disyuntiva",
    "distributiva",
    "coordinante",
)
SUBORDINATING_CONJUNCTION_TITLES = (
    "subordinante",
    "causal",
    "concesiva",
    "de tiempo",
    "ilativa",
    "condicional",
    "final",
)

COORDINATING_CONJUNCTION_PHRASES = tuple(
    f"conjunción {kind}"
    for kind in (
        "copulativa",
        "adversativa",
        "disyuntiva",
        "distributiva",
        "coordinante",
    )
)
SUBORDINATING_CONJUNCTION_PHRASES = (
    "conjunción subordinante",
    "oración subordinada",
    "oraciones subordinadas",
)

KAIKKI_COUNTRY_TAG_TO_VARIETY_TAG: dict[str, str] = {
    "America": "es-419",
    "Argentina": "es-AR",
    "Bolivia": "es-BO",
    "Chile": "es-CL",
    "Colombia": "es-CO",
    "Costa-Rica": "es-CR",
    "Cuba": "es-CU",
    "Dominican-Republic": "es-DO",
    "Ecuador": "es-EC",
    "El-Salvador": "es-SV",
    "Guatemala": "es-GT",
    "Honduras": "es-HN",
    "Mexico": "es-MX",
    "Nicaragua": "es-NI",
    "Panama": "es-PA",
    "Paraguay": "es-PY",
    "Peru": "es-PE",
    "Puerto-Rico": "es-PR",
    "Spain": "es-ES",
    "Uruguay": "es-UY",
    "Venezuela": "es-VE",
}


STRESS_OFFSET_FROM_LAST_SYLLABLE = {
    "ES:Palabras agudas": 0,
    "ES:Palabras llanas": 1,
    "ES:Palabras esdrújulas": 2,
    "ES:Palabras sobresdrújulas": 3,
}


def part_of_speech_of_row(row: dict[str, Any]) -> PartOfSpeech | None:
    pos = row.get("pos")
    if pos == "conj":
        title = str(row.get("pos_title", "")).lower()
        if any(word in title for word in COORDINATING_CONJUNCTION_TITLES):
            return "CCONJ"
        if any(word in title for word in SUBORDINATING_CONJUNCTION_TITLES):
            return "SCONJ"
        return conjunction_part_of_speech(
            row, COORDINATING_CONJUNCTION_PHRASES, SUBORDINATING_CONJUNCTION_PHRASES
        )
    return KAIKKI_PART_OF_SPEECH_TO_UD.get(pos) if isinstance(pos, str) else None


def _parse_verb_form_features(tags: set[str]) -> dict[str, str] | None:
    if "infinitive" in tags:
        return {"VerbForm": "Inf"}
    if "gerund" in tags:
        return {"VerbForm": "Ger"}
    if "participle" in tags:
        return {"VerbForm": "Part"}
    moods = [tag for tag in KAIKKI_MOOD_TAGS if tag in tags]
    persons = [tag for tag in KAIKKI_PERSON_TAGS if tag in tags]
    numbers = [tag for tag in KAIKKI_NUMBER_TAGS if tag in tags]
    if len(moods) != 1 or len(persons) != 1 or len(numbers) != 1:
        return None
    mood = moods[0]
    features: dict[str, str] = {
        "VerbForm": "Fin",
        "Mood": KAIKKI_MOOD_TAGS[mood],
        "Person": KAIKKI_PERSON_TAGS[persons[0]],
        "Number": KAIKKI_NUMBER_TAGS[numbers[0]],
    }
    if mood in ("indicative", "subjunctive"):
        if "imperfect" in tags:
            features["Tense"] = "Imp"
        elif "perfect" in tags and mood == "indicative":
            features["Tense"] = "Past"
        elif "future" in tags:
            features["Tense"] = "Fut"
        elif "present" in tags:
            features["Tense"] = "Pres"
        else:
            return None
    return {
        name: features[name]
        for name in ("VerbForm", "Mood", "Tense", "Person", "Number")
        if name in features
    }


def _starts_with_stressed_a(row: dict[str, Any], lemma: str) -> bool:
    if not lemma.lower().startswith(("a", "á", "ha", "há")):
        return False
    if lemma.lower().startswith(("á", "há")):
        return True
    hyphenations = row.get("hyphenations") or []
    parts = hyphenations[0].get("parts") if hyphenations else None
    offsets = [
        STRESS_OFFSET_FROM_LAST_SYLLABLE[category]
        for category in row.get("categories") or []
        if category in STRESS_OFFSET_FROM_LAST_SYLLABLE
    ]
    if not parts or len(offsets) != 1:
        return False
    return len(parts) - 1 - offsets[0] == 0


def _presentation_text(
    row: dict[str, Any], lemma: str, part_of_speech: str, gender: str | None
) -> str:
    if part_of_speech != "NOUN" or gender is None:
        return lemma
    if gender == "Masc":
        return f"el {lemma}"
    return f"el {lemma}" if _starts_with_stressed_a(row, lemma) else f"la {lemma}"


def presentation_text(
    row: dict[str, Any], lemma: str, part_of_speech: str, gender: str | None
) -> str:
    if part_of_speech != "NOUN" or gender is None:
        return lemma
    if gender == "Masc":
        return f"el {lemma}"
    return f"el {lemma}" if _starts_with_stressed_a(row, lemma) else f"la {lemma}"


SPANISH = LanguageProfile(
    tag="es",
    part_of_speech_of_row=part_of_speech_of_row,
    variety_tag_by_country_tag=KAIKKI_COUNTRY_TAG_TO_VARIETY_TAG,
    verb_form_features=_parse_verb_form_features,
    presentation_text=presentation_text,
    examples_after_quotation_are_quotations=True,
)
