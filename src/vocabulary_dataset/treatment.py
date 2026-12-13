from __future__ import annotations

import heapq
import itertools
import json
import re
import tempfile
import xml.etree.ElementTree as ET
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from vocabulary_dataset.dump_relations import parse_sense_numbers, sense_number
from vocabulary_dataset.profile import LanguageProfile
from vocabulary_dataset.schemas import (
    OMW_PART_OF_SPEECH_TO_UD,
    Form,
    LexicalEntry,
    LexicalEntryRecord,
    Pronunciation,
    Relations,
    Sense,
)
from vocabulary_dataset.similarity import gloss_similarity
from vocabulary_dataset.treated_files import (
    CHUNK_CHARACTER_CAP,
    read_records,
    write_records,
)

MIN_GLOSS_SIMILARITY = 0.2
RELATION_NAMES = tuple(Relations.model_fields)
# A year from 1000 to 2099 at the start of a usage example, which starts a citation.
YEAR_AT_START_OF_EXAMPLE = re.compile(r"\s*(1[0-9]|20)\d\d\b")


class TreatmentError(ValueError):
    pass


def parse_variety_tags(profile: LanguageProfile, tags: list[str]) -> list[str]:
    return sorted(
        {
            profile.variety_tag_by_country_tag[tag]
            for tag in tags
            if tag in profile.variety_tag_by_country_tag
        }
    )


def _row_genders(row: dict[str, Any]) -> set[str]:
    tags = row.get("tags") or []
    return {
        gender
        for tag, gender in (("masculine", "Masc"), ("feminine", "Fem"))
        if tag in tags
    }


def _parse_nominal_form_features(
    profile: LanguageProfile, tags: set[str], gender_inflects: bool
) -> dict[str, str] | None:
    if (
        tags
        - {"plural", "feminine", "masculine", "singular"}
        - set(profile.variety_tag_by_country_tag)
    ):
        return None
    features: dict[str, str] = {}
    if gender_inflects:
        features["Gender"] = "Fem" if "feminine" in tags else "Masc"
    features["Number"] = "Plur" if "plural" in tags else "Sing"
    return features


def parse_forms(
    profile: LanguageProfile,
    rows: list[dict[str, Any]],
    inflections: list[dict[str, Any]],
    lemma: str,
    part_of_speech: str,
) -> list[Form]:
    raw_forms = [
        form for row in rows for form in (row.get("forms") or [])
    ] + inflections
    gender_inflects = part_of_speech in ("NOUN", "ADJ") and any(
        "feminine" in form.get("tags", []) for form in raw_forms
    )
    lemma_features: dict[str, str]
    if part_of_speech == "VERB":
        lemma_features = {"VerbForm": "Inf"}
    elif part_of_speech in ("NOUN", "ADJ"):
        lemma_features = (
            _parse_nominal_form_features(profile, set(), gender_inflects) or {}
        )
    else:
        lemma_features = {}

    parsed: dict[tuple[str, tuple[tuple[str, str], ...]], Form] = {}

    def add(text: str, features: dict[str, str], variety_tags: list[str]) -> None:
        key = (text, tuple(sorted(features.items())))
        if key not in parsed:
            parsed[key] = Form(text=text, features=features, variety_tags=variety_tags)

    add(lemma, lemma_features, [])
    if part_of_speech not in ("VERB", "NOUN", "ADJ"):
        return list(parsed.values())

    for form in raw_forms:
        text = form.get("form")
        tags = set(form.get("tags") or [])
        if not isinstance(text, str) or not text.strip() or " " in text.strip():
            continue
        if tags & {"vos-form", "archaic", "compound"}:
            continue
        if part_of_speech == "VERB":
            features = profile.verb_form_features(tags)
        else:
            features = _parse_nominal_form_features(profile, tags, gender_inflects)
        if features is None:
            continue
        add(text.strip(), features, parse_variety_tags(profile, sorted(tags)))
    return list(parsed.values())


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


def _words(items: Any) -> list[str]:
    return _unique(
        [
            item["word"].strip()
            for item in items or []
            if isinstance(item, dict)
            and isinstance(item.get("word"), str)
            and item["word"].strip()
        ]
    )


def _names(items: Any, key: str) -> list[str]:
    return _unique(
        [
            text.strip()
            for item in items or []
            for text in [item.get(key) if isinstance(item, dict) else item]
            if isinstance(text, str) and text.strip()
        ]
    )


def _sense_relations(
    row: dict[str, Any], sense: dict[str, Any], number: int
) -> Relations:
    relations: dict[str, list[str]] = {}
    for name in RELATION_NAMES:
        items = [
            item
            for item in row.get(name) or []
            if isinstance(item, dict)
            and number in (parse_sense_numbers(str(item.get("sense_index", ""))) or ())
        ]
        relations[name] = _unique([*_words(sense.get(name)), *_words(items)])
    return Relations(**relations)


def _entry_relations(rows: list[dict[str, Any]]) -> Relations:
    return Relations(
        **{
            name: _unique(
                [
                    word
                    for row in rows
                    for word in _words(
                        [
                            item
                            for item in row.get(name) or []
                            if isinstance(item, dict)
                            and parse_sense_numbers(str(item.get("sense_index", "")))
                            is None
                        ]
                    )
                ]
            )
            for name in RELATION_NAMES
        }
    )


@dataclass(frozen=True)
class Transcription:
    text: str
    is_x_sampa: bool
    variety_tags: tuple[str, ...]
    regions: tuple[str, ...]


def _transcriptions(
    profile: LanguageProfile, rows: list[dict[str, Any]]
) -> list[Transcription]:
    transcriptions: dict[Transcription, None] = {}
    for row in rows:
        for sound in row.get("sounds") or []:
            text = sound.get("ipa") if isinstance(sound, dict) else None
            if not isinstance(text, str) or not text.strip():
                continue
            tags = sound.get("tags") or []
            raw_tags = sound.get("raw_tags") or []
            regions = sorted(
                {
                    region
                    for tag in [*tags, *raw_tags]
                    for region in profile.regions_by_pronunciation_tag.get(
                        tag.lower(), ()
                    )
                }
            )
            variety_tags = sorted(
                {
                    *parse_variety_tags(profile, tags),
                    *(profile.variety_tag_by_region[region] for region in regions),
                }
            )
            transcriptions.setdefault(
                Transcription(
                    text=text.strip(),
                    is_x_sampa="X-SAMPA" in tags or "SAMPA" in raw_tags,
                    variety_tags=tuple(variety_tags),
                    regions=tuple(regions),
                ),
                None,
            )
    return list(transcriptions)


def _pronunciations(
    profile: LanguageProfile, rows: list[dict[str, Any]]
) -> list[Pronunciation]:
    pronunciations: list[Pronunciation] = []
    unpaired_ipa_transcription: Transcription | None = None
    for transcription in _transcriptions(profile, rows):
        if not transcription.is_x_sampa:
            pronunciations.append(
                Pronunciation(
                    ipa=transcription.text,
                    x_sampa=None,
                    variety_tags=list(transcription.variety_tags),
                    regions=list(transcription.regions),
                )
            )
            unpaired_ipa_transcription = transcription
            continue
        if unpaired_ipa_transcription is not None and (
            unpaired_ipa_transcription.variety_tags,
            unpaired_ipa_transcription.regions,
        ) == (transcription.variety_tags, transcription.regions):
            pronunciations[-1] = pronunciations[-1].model_copy(
                update={"x_sampa": transcription.text}
            )
        else:
            pronunciations.append(
                Pronunciation(
                    ipa=None,
                    x_sampa=transcription.text,
                    variety_tags=list(transcription.variety_tags),
                    regions=list(transcription.regions),
                )
            )
        unpaired_ipa_transcription = None
    return pronunciations


def _syllables(rows: list[dict[str, Any]]) -> list[list[str]]:
    syllables: dict[tuple[str, ...], list[str]] = {}
    for row in rows:
        for hyphenation in row.get("hyphenations") or []:
            parts = hyphenation.get("parts") if isinstance(hyphenation, dict) else None
            if (
                isinstance(parts, list)
                and parts
                and all(isinstance(p, str) for p in parts)
            ):
                syllables.setdefault(tuple(parts), list(parts))
    return list(syllables.values())


def _is_form_of_sense(sense: dict[str, Any]) -> bool:
    tags = sense.get("tags") or []
    return "form-of" in tags or "alt-of" in tags or bool(sense.get("form_of"))


def parse_senses(
    profile: LanguageProfile, row: dict[str, Any], lemma: str, part_of_speech: str
) -> list[Sense]:
    genders = _row_genders(row)
    gender = next(iter(genders)) if len(genders) == 1 else None
    parsed: list[Sense] = []
    for position, sense in enumerate(row.get("senses") or [], start=1):
        if _is_form_of_sense(sense):
            continue
        glosses = sense.get("glosses")
        if not isinstance(glosses, list) or not glosses:
            continue
        gloss = glosses[-1]
        if not isinstance(gloss, str) or not gloss.strip():
            continue
        source_gloss = gloss.strip()
        if source_gloss.lower().startswith(profile.skipped_gloss_prefixes):
            continue
        features: dict[str, str] = {}
        if part_of_speech == "NOUN" and gender is not None:
            features["Gender"] = gender
        parsed.append(
            Sense(
                source_gloss=source_gloss,
                presentation_text=profile.presentation_text(
                    row, lemma, part_of_speech, gender
                ),
                features=features,
                variety_tags=parse_variety_tags(profile, sense.get("tags") or []),
                examples=_names(sense.get("examples"), "text"),
                topics=_names(sense.get("topics"), "name"),
                categories=_names(sense.get("categories"), "name"),
                relations=_sense_relations(row, sense, sense_number(sense, position)),
            )
        )
    return parsed


def _slim_relation_items(items: Any) -> list[dict[str, Any]]:
    return [
        {key: item[key] for key in ("word", "sense_index") if key in item}
        for item in items or []
        if isinstance(item, dict) and isinstance(item.get("word"), str)
    ]


def _slim_sounds(sounds: Any) -> list[dict[str, Any]]:
    return [
        {key: sound[key] for key in ("ipa", "tags", "raw_tags") if key in sound}
        for sound in sounds or []
        if isinstance(sound, dict) and isinstance(sound.get("ipa"), str)
    ]


def _is_quotation(profile: LanguageProfile, example: Any) -> bool:
    text = example.get("text") if isinstance(example, dict) else example
    example_type = example.get("type") if isinstance(example, dict) else None
    return (
        (isinstance(example, dict) and bool(example.get("ref")))
        or example_type == "quotation"
        or (
            profile.examples_without_example_type_are_quotations
            and example_type != "example"
        )
        or (
            profile.examples_that_start_with_a_year_are_quotations
            and isinstance(text, str)
            and YEAR_AT_START_OF_EXAMPLE.match(text) is not None
        )
    )


def _examples_without_quotations(profile: LanguageProfile, examples: Any) -> list[Any]:
    examples_without_quotations: list[Any] = []
    for example in examples or []:
        if _is_quotation(profile, example):
            if profile.examples_after_quotation_are_quotations:
                break
            continue
        examples_without_quotations.append(example)
    return examples_without_quotations


def _slim_row(profile: LanguageProfile, row: dict[str, Any]) -> dict[str, Any]:
    slim: dict[str, Any] = {
        key: row[key]
        for key in (
            "word",
            "pos",
            "pos_title",
            "lang_code",
            "tags",
            "forms",
            "hyphenations",
        )
        if key in row
    }
    slim["categories"] = _names(row.get("categories"), "name")
    slim["sounds"] = _slim_sounds(row.get("sounds"))
    for name in RELATION_NAMES:
        slim[name] = _slim_relation_items(row.get(name))
    slim["senses"] = [
        {
            **{
                key: sense[key]
                for key in ("glosses", "tags", "form_of", "sense_index")
                if key in sense
            },
            "examples": _names(
                _examples_without_quotations(profile, sense.get("examples")), "text"
            ),
            "topics": _names(sense.get("topics"), "name"),
            "categories": _names(sense.get("categories"), "name"),
            **{name: _slim_relation_items(sense.get(name)) for name in RELATION_NAMES},
        }
        for sense in row.get("senses") or []
        if isinstance(sense, dict)
    ]
    return slim


def _sorted_chunks(
    profile: LanguageProfile, dump_path: Path, chunk_directory: Path
) -> list[Path]:
    chunk_paths: list[Path] = []
    chunk: list[tuple[str, str, int, str]] = []
    chunk_characters = 0

    def write_chunk() -> None:
        chunk.sort()
        chunk_path = chunk_directory / f"{len(chunk_paths)}.jsonl"
        chunk_path.write_text("".join(text for *_, text in chunk), encoding="utf-8")
        chunk_paths.append(chunk_path)
        chunk.clear()

    with dump_path.open("r", encoding="utf-8") as file:
        for number, line in enumerate(file):
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise TreatmentError("dump row must be a JSON object")
            if row.get("lang_code") != profile.tag:
                continue
            lemma = row.get("word")
            part_of_speech = profile.part_of_speech_of_row(row)
            if (
                not isinstance(lemma, str)
                or not lemma.strip()
                or part_of_speech is None
            ):
                continue
            if "form-of" in (row.get("tags") or []):
                inflection = profile.inflection_tags_of_row(row)
                if inflection is None:
                    continue
                lemma_of_form, tags = inflection
                key = (lemma_of_form, part_of_speech)
                kind, payload = (
                    "inflection",
                    {"form": lemma.strip(), "tags": sorted(tags)},
                )
            else:
                key = (lemma.strip(), part_of_speech)
                kind, payload = "row", _slim_row(profile, row)
            text = json.dumps([*key, number, kind, payload], ensure_ascii=False) + "\n"
            chunk.append((*key, number, text))
            chunk_characters += len(text)
            if chunk_characters >= CHUNK_CHARACTER_CAP:
                write_chunk()
                chunk_characters = 0
    if chunk:
        write_chunk()
    return chunk_paths


def _chunk_items(chunk_path: Path) -> Iterator[list[Any]]:
    with chunk_path.open("r", encoding="utf-8") as file:
        for line in file:
            yield json.loads(line)


def _lexical_entry_records(
    profile: LanguageProfile, chunk_paths: list[Path]
) -> Iterator[LexicalEntryRecord]:
    items = heapq.merge(
        *(_chunk_items(path) for path in chunk_paths), key=lambda item: item[:3]
    )
    for (lemma, part_of_speech), group in itertools.groupby(
        items, key=lambda item: (item[0], item[1])
    ):
        rows: list[dict[str, Any]] = []
        inflections: list[dict[str, Any]] = []
        for *_, kind, payload in group:
            (rows if kind == "row" else inflections).append(payload)
        if not rows:
            continue
        senses: list[Sense] = []
        seen_glosses: set[str] = set()
        for row in rows:
            for sense in parse_senses(profile, row, lemma, part_of_speech):
                if sense.source_gloss in seen_glosses:
                    continue
                seen_glosses.add(sense.source_gloss)
                senses.append(sense)
        if not senses:
            continue
        yield LexicalEntryRecord(
            lexical_entry=LexicalEntry(
                language_tag=profile.tag,
                lemma=lemma,
                part_of_speech=part_of_speech,
                forms=parse_forms(profile, rows, inflections, lemma, part_of_speech),
                senses=senses,
                pronunciations=_pronunciations(profile, rows),
                syllables=_syllables(rows),
                relations=_entry_relations(rows),
            )
        )


def treat_dump(
    profile: LanguageProfile, dump_path: Path, output_path: Path
) -> dict[str, int]:
    counts = {"lexical_entries": 0, "forms": 0, "senses": 0}

    def counted(records: Iterator[LexicalEntryRecord]) -> Iterator[dict[str, Any]]:
        for record in records:
            counts["lexical_entries"] += 1
            counts["forms"] += len(record.lexical_entry.forms)
            counts["senses"] += len(record.lexical_entry.senses)
            yield record.model_dump()

    output_path.parent.mkdir(parents=True, exist_ok=True)
    # The chunks go next to the output because /tmp can be held in memory.
    with tempfile.TemporaryDirectory(dir=output_path.parent) as chunk_directory:
        chunk_paths = _sorted_chunks(profile, dump_path, Path(chunk_directory))
        write_records(
            output_path, counted(_lexical_entry_records(profile, chunk_paths))
        )
    return counts


def _load_omw_lexicon(
    path: Path,
) -> tuple[str, dict[str, tuple[str, str]], dict[str, dict[str, Any]]]:
    root = ET.parse(path).getroot()
    lexicon = root.find("Lexicon")
    if lexicon is None:
        raise TreatmentError(f"OMW file has no Lexicon: {path}")
    language_tag = lexicon.attrib["language"]
    sense_to_lemma: dict[str, tuple[str, str]] = {}
    synsets: dict[str, dict[str, Any]] = {}

    for entry in lexicon.findall("LexicalEntry"):
        lemma_element = entry.find("Lemma")
        if lemma_element is None:
            continue
        lemma = lemma_element.attrib.get("writtenForm", "")
        part_of_speech = OMW_PART_OF_SPEECH_TO_UD.get(
            lemma_element.attrib.get("partOfSpeech", "")
        )
        if not lemma or part_of_speech is None:
            continue
        for sense in entry.findall("Sense"):
            sense_id = sense.attrib.get("id")
            if sense_id:
                sense_to_lemma[sense_id] = (lemma, part_of_speech)

    for synset in lexicon.findall("Synset"):
        synset_id = synset.attrib.get("id")
        if not synset_id:
            continue
        members = [
            member for member in synset.attrib.get("members", "").split() if member
        ]
        definition = synset.find("Definition")
        synsets[synset_id] = {
            "ili": synset.attrib.get("ili", ""),
            "members": members,
            "definition": definition.text.strip()
            if definition is not None and definition.text
            else None,
        }
    return language_tag, sense_to_lemma, synsets


def read_lexical_entry_glosses(path: Path) -> Iterator[dict[str, Any]]:
    """Reads the lexical entries in path with only their language, lemma, part of speech and Senses' source glosses."""
    for record in read_records(path):
        entry = record["lexical_entry"]
        yield {
            "lexical_entry": {
                "language_tag": entry["language_tag"],
                "lemma": entry["lemma"],
                "part_of_speech": entry["part_of_speech"],
                "senses": [
                    {"source_gloss": sense["source_gloss"]} for sense in entry["senses"]
                ],
            }
        }


def _sense_refs_by_lemma(
    lexical_entry_records: list[dict[str, Any]],
) -> dict[tuple[str, str, str], list[dict[str, str]]]:
    refs: dict[tuple[str, str, str], list[dict[str, str]]] = {}
    for record in lexical_entry_records:
        entry = record["lexical_entry"]
        key = (entry["language_tag"], entry["lemma"], entry["part_of_speech"])
        refs[key] = [
            {
                "lemma": entry["lemma"],
                "part_of_speech": entry["part_of_speech"],
                "source_gloss": sense["source_gloss"],
            }
            for sense in entry["senses"]
        ]
    return refs


def _sense_matching_definition(
    refs: list[dict[str, str]], definition: str | None
) -> dict[str, str] | None:
    if definition is None:
        return refs[0] if len(refs) == 1 else None
    scored = sorted(
        ((gloss_similarity(definition, ref["source_gloss"]), ref) for ref in refs),
        key=lambda item: item[0],
        reverse=True,
    )
    if not scored or scored[0][0] < MIN_GLOSS_SIMILARITY:
        return None
    if len(scored) > 1 and scored[1][0] == scored[0][0]:
        return None
    return scored[0][1]


def _resolved_refs(
    language_tag: str,
    member_ids: list[str],
    sense_to_lemma: dict[str, tuple[str, str]],
    refs_by_lemma: dict[tuple[str, str, str], list[dict[str, str]]],
    definition: str | None = None,
) -> list[dict[str, str]]:
    resolved: list[dict[str, str]] = []
    seen: set[tuple[str, str, str]] = set()
    for member_id in member_ids:
        lemma_pos = sense_to_lemma.get(member_id)
        if lemma_pos is None:
            continue
        lemma, part_of_speech = lemma_pos
        refs = refs_by_lemma.get((language_tag, lemma, part_of_speech), [])
        ref = _sense_matching_definition(refs, definition)
        if ref is None:
            continue
        key = (ref["lemma"], ref["part_of_speech"], ref["source_gloss"])
        if key in seen:
            continue
        seen.add(key)
        resolved.append(ref)
    return resolved


def treat_omw_synonyms(
    omw_path: Path, lexical_entry_records: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    language_tag, sense_to_lemma, synsets = _load_omw_lexicon(omw_path)
    refs_by_lemma = _sense_refs_by_lemma(lexical_entry_records)
    records: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, str, str, str, str, str]] = set()

    for synset in synsets.values():
        refs = _resolved_refs(
            language_tag, synset["members"], sense_to_lemma, refs_by_lemma
        )
        for index, sense_a in enumerate(refs):
            for sense_b in refs[index + 1 :]:
                pair = (
                    sense_a["lemma"],
                    sense_a["part_of_speech"],
                    sense_a["source_gloss"],
                    sense_b["lemma"],
                    sense_b["part_of_speech"],
                    sense_b["source_gloss"],
                )
                if pair[3:6] < pair[0:3]:
                    pair = pair[3:6] + pair[0:3]
                    sense_a, sense_b = sense_b, sense_a
                if pair in seen_pairs:
                    continue
                seen_pairs.add(pair)
                records.append(
                    {
                        "sense_synonym": {
                            "language_tag": language_tag,
                            "sense_a": sense_a,
                            "sense_b": sense_b,
                        }
                    }
                )
    return records


def treat_omw_translations(
    source_omw_path: Path,
    target_omw_paths: list[Path],
    lexical_entries_by_language: dict[str, list[dict[str, Any]]],
) -> list[dict[str, Any]]:
    source_language, source_sense_to_lemma, source_synsets = _load_omw_lexicon(
        source_omw_path
    )
    source_refs_by_lemma = _sense_refs_by_lemma(
        lexical_entries_by_language.get(source_language, [])
    )
    records: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, str, str, str, str, str, str, str]] = set()

    for target_path in target_omw_paths:
        target_language, target_sense_to_lemma, target_synsets = _load_omw_lexicon(
            target_path
        )
        target_refs_by_lemma = _sense_refs_by_lemma(
            lexical_entries_by_language.get(target_language, [])
        )
        target_by_ili: dict[str, list[dict[str, Any]]] = {}
        for synset in target_synsets.values():
            ili = synset["ili"]
            if ili:
                target_by_ili.setdefault(ili, []).append(synset)

        for synset in source_synsets.values():
            ili = synset["ili"]
            target_synsets_of_ili = target_by_ili.get(ili)
            if not ili or not target_synsets_of_ili:
                continue
            source_refs = _resolved_refs(
                source_language,
                synset["members"],
                source_sense_to_lemma,
                source_refs_by_lemma,
                synset["definition"],
            )
            for target_synset in target_synsets_of_ili:
                target_refs = _resolved_refs(
                    target_language,
                    target_synset["members"],
                    target_sense_to_lemma,
                    target_refs_by_lemma,
                    target_synset["definition"],
                )
                for source_ref in source_refs:
                    for target_ref in target_refs:
                        sense_a = {"language_tag": source_language, **source_ref}
                        sense_b = {"language_tag": target_language, **target_ref}
                        pair = (
                            sense_a["language_tag"],
                            sense_a["lemma"],
                            sense_a["part_of_speech"],
                            sense_a["source_gloss"],
                            sense_b["language_tag"],
                            sense_b["lemma"],
                            sense_b["part_of_speech"],
                            sense_b["source_gloss"],
                        )
                        if pair[4:8] + pair[0:4] < pair:
                            pair = pair[4:8] + pair[0:4]
                            sense_a, sense_b = sense_b, sense_a
                        if pair in seen_pairs:
                            continue
                        seen_pairs.add(pair)
                        records.append(
                            {
                                "sense_translation": {
                                    "sense_a": sense_a,
                                    "sense_b": sense_b,
                                }
                            }
                        )
    return records
