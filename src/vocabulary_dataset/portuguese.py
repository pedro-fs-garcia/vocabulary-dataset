import re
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

KAIKKI_VARIETY_TAG_BY_TAG: dict[str, str] = {
    "Brazil": "pt-BR",
    "Brazilian": "pt-BR",
    "Portugal": "pt-PT",
    "Lusitanian": "pt-PT",
    "Angola": "pt-AO",
    "Mozambique": "pt-MZ",
}

INFLECTION_TAGS_BY_GLOSS_PREFIX: dict[str, set[str]] = {
    "plural": {"plural"},
    "forma plural": {"plural"},
    "feminino": {"feminine"},
    "forma feminina": {"feminine"},
    "feminino singular": {"feminine"},
    "feminino plural": {"feminine", "plural"},
    "masculino plural": {"plural"},
}


COORDINATING_CONJUNCTION_PHRASES = ("coordenativ", "coordenad")
SUBORDINATING_CONJUNCTION_PHRASES = ("subordinativ", "subordinad")


def part_of_speech_of_row(row: dict[str, Any]) -> PartOfSpeech | None:
    pos = row.get("pos")
    if pos == "conj":
        return conjunction_part_of_speech(
            row, COORDINATING_CONJUNCTION_PHRASES, SUBORDINATING_CONJUNCTION_PHRASES
        )
    return KAIKKI_PART_OF_SPEECH_TO_UD.get(pos) if isinstance(pos, str) else None


def verb_form_features(tags: set[str]) -> dict[str, str] | None:
    if "gerund" in tags:
        return {"VerbForm": "Ger"}
    if "participle" in tags:
        return {"VerbForm": "Part"}
    if "negative" in tags or "pluperfect" in tags or "archaic" in tags:
        return None
    persons = [tag for tag in KAIKKI_PERSON_TAGS if tag in tags]
    numbers = [tag for tag in KAIKKI_NUMBER_TAGS if tag in tags]
    if len(persons) != 1 or len(numbers) != 1:
        return None
    person = KAIKKI_PERSON_TAGS[persons[0]]
    number = KAIKKI_NUMBER_TAGS[numbers[0]]
    if "infinitive" in tags and "personal" in tags:
        return {"VerbForm": "Inf", "Person": person, "Number": number}
    moods = [tag for tag in ("indicative", "subjunctive", "imperative") if tag in tags]
    if len(moods) != 1:
        return None
    mood = moods[0]
    finite = {"VerbForm": "Fin", "Person": person, "Number": number}
    if mood == "imperative":
        return {"VerbForm": "Fin", "Mood": "Imp", "Person": person, "Number": number}
    past = "past" in tags
    future = "future" in tags
    present = "present" in tags
    continuative = "continuative" in tags
    tense: str | None
    if mood == "indicative" and future and past:
        return {"VerbForm": "Fin", "Mood": "Cnd", "Person": person, "Number": number}
    if future:
        tense = "Fut"
    elif past and continuative:
        tense = "Imp"
    elif past:
        tense = "Past" if mood == "indicative" else None
    elif present:
        tense = "Pres"
    else:
        tense = None
    if tense is None:
        return None
    return {
        "VerbForm": "Fin",
        "Mood": KAIKKI_MOOD_TAGS[mood],
        "Tense": tense,
        "Person": finite["Person"],
        "Number": finite["Number"],
    }


def presentation_text(
    row: dict[str, Any], lemma: str, part_of_speech: str, gender: str | None
) -> str:
    if part_of_speech != "NOUN" or gender is None:
        return lemma
    return f"o {lemma}" if gender == "Masc" else f"a {lemma}"


def inflection_tags_of_row(row: dict[str, Any]) -> tuple[str, set[str]] | None:
    if row.get("pos") not in ("noun", "adj"):
        return None
    for sense in row.get("senses") or []:
        form_of = sense.get("form_of") or []
        glosses = sense.get("glosses") or []
        if not form_of or not glosses:
            continue
        match = re.match(r"^(.*?) d[eao]s? ", glosses[0].strip().lower())
        tags = INFLECTION_TAGS_BY_GLOSS_PREFIX.get(match.group(1)) if match else None
        if tags is not None:
            return form_of[0]["word"], set(tags)
    return None


VARIETY_TAG_BY_REGION: dict[str, str] = {
    "Amapá": "pt-BR",
    "Belém": "pt-BR",
    "Caipira": "pt-BR",
    "Carioca": "pt-BR",
    "Curitibana": "pt-BR",
    "Fluminense": "pt-BR",
    "Gaúcha": "pt-BR",
    "Northeast-Brazil": "pt-BR",
    "Paranaense": "pt-BR",
    "Paraná": "pt-BR",
    "Paulista": "pt-BR",
    "Paulistana": "pt-BR",
    "Paulistano": "pt-BR",
    "Pernambuco": "pt-BR",
    "Região Sul": "pt-BR",
    "Rio Grande do Sul": "pt-BR",
    "Rio de Janeiro": "pt-BR",
    "Southern-Brazil": "pt-BR",
    "Sulista": "pt-BR",
    "São Paulo": "pt-BR",
    "Centro": "pt-PT",
    "Insular": "pt-PT",
    "Madeira": "pt-PT",
    "Norte": "pt-PT",
    "Trás-os-Montes": "pt-PT",
}

REGIONS_BY_PRONUNCIATION_TAG: dict[str, tuple[str, ...]] = {
    **{region.lower(): (region,) for region in VARIETY_TAG_BY_REGION},
    "brasileira: paulistana e caipira": ("Caipira", "Paulistana"),
    "caipira e paulistana": ("Caipira", "Paulistana"),
    "caipira, carioca e paulistana": ("Caipira", "Carioca", "Paulistana"),
    "centro e sul": ("Centro",),
    "curitibana e gaúcha": ("Curitibana", "Gaúcha"),
    "norte e insular": ("Insular", "Norte"),
    "paranaense e gaúcha": ("Gaúcha", "Paranaense"),
    "paulista e caipira": ("Caipira", "Paulista"),
    "paulistana e caipira": ("Caipira", "Paulistana"),
    "paulistana, caipira e carioca": ("Caipira", "Carioca", "Paulistana"),
    "paulistano e sulista": ("Paulistano", "Sulista"),
}

SKIPPED_GLOSS_PREFIXES = (
    "forma alternativa",
    "grafia alternativa",
    "ortografia antiga",
)

PORTUGUESE = LanguageProfile(
    tag="pt",
    part_of_speech_of_row=part_of_speech_of_row,
    variety_tag_by_country_tag=KAIKKI_VARIETY_TAG_BY_TAG,
    verb_form_features=verb_form_features,
    presentation_text=presentation_text,
    inflection_tags_of_row=inflection_tags_of_row,
    skipped_gloss_prefixes=SKIPPED_GLOSS_PREFIXES,
    examples_after_quotation_are_quotations=True,
    regions_by_pronunciation_tag=REGIONS_BY_PRONUNCIATION_TAG,
    variety_tag_by_region=VARIETY_TAG_BY_REGION,
)
