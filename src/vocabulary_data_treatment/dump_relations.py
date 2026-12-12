import json
import re
from pathlib import Path
from typing import Any

from vocabulary_data_treatment.profile import LanguageProfile

SENSE_NUMBERS = re.compile(r"^\d+(?:[-–—]\d+)?(?:\s*,\s*\d+(?:[-–—]\d+)?)*$")

SenseKey = tuple[str, str, str, str]


def parse_sense_numbers(text: str) -> set[int] | None:
    if not SENSE_NUMBERS.match(text.strip()):
        return None
    numbers: set[int] = set()
    for part in text.split(","):
        bounds = [int(bound) for bound in re.split(r"[-–—]", part.strip())]
        numbers.update(range(bounds[0], bounds[-1] + 1))
    return numbers


def _gloss_of(sense: dict[str, Any]) -> str | None:
    glosses = sense.get("glosses")
    if not isinstance(glosses, list) or not glosses:
        return None
    gloss = glosses[-1]
    if not isinstance(gloss, str) or not gloss.strip():
        return None
    return gloss.strip()


def sense_number(sense: dict[str, Any], position: int) -> int:
    declared = str(sense.get("sense_index", "")).strip()
    return int(declared) if declared.isdigit() else position


def read_dump_claims(
    profile: LanguageProfile, dump_path: Path, relation: str, target_tags: set[str]
) -> list[dict[str, str]]:
    claims: list[dict[str, str]] = []

    def add(
        lemma: str, part_of_speech: str, gloss: str, translation: dict[str, Any]
    ) -> None:
        target_tag = translation.get("lang_code", profile.tag)
        target_lemma = translation.get("word")
        if (
            target_tag not in target_tags
            or not isinstance(target_lemma, str)
            or not target_lemma.strip()
        ):
            return
        claims.append(
            {
                "language_tag": profile.tag,
                "lemma": lemma,
                "part_of_speech": part_of_speech,
                "source_gloss": gloss,
                "target_language_tag": target_tag,
                "target_lemma": target_lemma.strip(),
            }
        )

    with dump_path.open("r", encoding="utf-8") as file:
        for line in file:
            if f'"{relation}"' not in line:
                continue
            row = json.loads(line)
            if row.get("lang_code") != profile.tag or "form-of" in (
                row.get("tags") or []
            ):
                continue
            lemma = row.get("word")
            part_of_speech = profile.part_of_speech_of_row(row)
            if not isinstance(lemma, str) or part_of_speech is None:
                continue
            lemma = lemma.strip()
            senses = [s for s in row.get("senses") or [] if isinstance(s, dict)]
            gloss_by_number = {
                sense_number(sense, position): gloss
                for position, sense in enumerate(senses, start=1)
                if (gloss := _gloss_of(sense)) is not None
            }
            for sense in senses:
                gloss = _gloss_of(sense)
                if gloss is None:
                    continue
                for translation in sense.get(relation) or []:
                    add(lemma, part_of_speech, gloss, translation)
            for translation in row.get(relation) or []:
                numbers = parse_sense_numbers(str(translation.get("sense_index", "")))
                for number in sorted(numbers or ()):
                    gloss = gloss_by_number.get(number)
                    if gloss is not None:
                        add(lemma, part_of_speech, gloss, translation)
    return claims


def _confirmed_pairs(
    claims: list[dict[str, str]],
    lexical_entries_by_language: dict[str, list[dict[str, Any]]],
) -> list[tuple[SenseKey, SenseKey]]:
    glosses_by_entry: dict[tuple[str, str, str], list[str]] = {}
    entries_by_lemma: dict[tuple[str, str], list[tuple[str, str, str]]] = {}
    for tag, records in lexical_entries_by_language.items():
        for record in records:
            entry = record["lexical_entry"]
            key = (tag, entry["lemma"], entry["part_of_speech"])
            glosses_by_entry[key] = [s["source_gloss"] for s in entry["senses"]]
            entries_by_lemma.setdefault((tag, entry["lemma"]), []).append(key)

    named_lemmas: dict[SenseKey, set[tuple[str, str]]] = {}
    for item in claims:
        sense = (
            item["language_tag"],
            item["lemma"],
            item["part_of_speech"],
            item["source_gloss"],
        )
        named_lemmas.setdefault(sense, set()).add(
            (item["target_language_tag"], item["target_lemma"])
        )

    def confirming_senses(sense: SenseKey, target: tuple[str, str]) -> list[SenseKey]:
        tag, lemma = sense[0], sense[1]
        return [
            (target[0], target[1], part_of_speech, gloss)
            for _, _, part_of_speech in entries_by_lemma.get(target, [])
            for gloss in glosses_by_entry[(target[0], target[1], part_of_speech)]
            if (tag, lemma)
            in named_lemmas.get((target[0], target[1], part_of_speech, gloss), set())
        ]

    pairs: list[tuple[SenseKey, SenseKey]] = []
    seen: set[tuple[SenseKey, SenseKey]] = set()
    for sense, targets in sorted(named_lemmas.items()):
        tag, lemma, part_of_speech, gloss = sense
        if gloss not in glosses_by_entry.get((tag, lemma, part_of_speech), []):
            continue
        for target in sorted(targets):
            confirming = confirming_senses(sense, target)
            if len(confirming) != 1 or confirming[0] == sense:
                continue
            if confirming_senses(confirming[0], (tag, lemma)) != [sense]:
                continue
            pair = tuple(sorted((sense, confirming[0])))
            if pair in seen:
                continue
            seen.add(pair)
            pairs.append(pair)
    return pairs


def _reference(sense: SenseKey) -> dict[str, str]:
    return {
        "lemma": sense[1],
        "part_of_speech": sense[2],
        "source_gloss": sense[3],
    }


def treat_dump_translations(
    claims: list[dict[str, str]],
    lexical_entries_by_language: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    return [
        {
            "sense_translation": {
                "sense_a": {"language_tag": sense_a[0], **_reference(sense_a)},
                "sense_b": {"language_tag": sense_b[0], **_reference(sense_b)},
            }
        }
        for sense_a, sense_b in _confirmed_pairs(claims, lexical_entries_by_language)
    ]


def treat_dump_synonyms(
    claims: list[dict[str, str]],
    lexical_entries_by_language: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    return [
        {
            "sense_synonym": {
                "language_tag": sense_a[0],
                "sense_a": _reference(sense_a),
                "sense_b": _reference(sense_b),
            }
        }
        for sense_a, sense_b in _confirmed_pairs(claims, lexical_entries_by_language)
    ]
