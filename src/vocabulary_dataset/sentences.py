import bz2
import tarfile
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from vocabulary_dataset.frequency import (
    EntryIndex,
    counted_part_of_speech,
    multiword_entries,
    multiword_limits,
    multiword_matches,
    tag_documents,
)

TATOEBA_NULL = "\\N"


@dataclass(frozen=True)
class TatoebaSentence:
    id: int
    text: str
    author: str | None


def read_tatoeba_sentences(path: Path) -> Iterator[TatoebaSentence]:
    with bz2.open(path, "rt", encoding="utf-8") as file:
        for line in file:
            sentence_id, _, text, author, _, _ = line.rstrip("\n").split("\t")
            yield TatoebaSentence(
                id=int(sentence_id),
                text=text,
                author=None if author == TATOEBA_NULL else author,
            )


def read_tatoeba_translations(
    links_path: Path, sentence_ids: set[int], translation_ids: set[int]
) -> dict[int, list[int]]:
    translations: dict[int, list[int]] = {}
    with tarfile.open(links_path, "r:bz2") as archive:
        member = archive.extractfile("links.csv")
        if member is None:
            raise FileNotFoundError("links.csv is not in the Tatoeba links archive")
        for line in member:
            first, _, second = line.decode("utf-8").rstrip("\n").partition("\t")
            if int(first) in sentence_ids and int(second) in translation_ids:
                translations.setdefault(int(first), []).append(int(second))
    return translations


def treat_sentences(
    language_tag: str,
    model_name: str,
    sentences_path: Path,
    translations: dict[int, list[tuple[str, TatoebaSentence]]],
    load_lexical_entries: Callable[[], Iterable[dict[str, Any]]],
    processes: int,
) -> list[dict[str, Any]]:
    sentences = list(read_tatoeba_sentences(sentences_path))
    tagged = tag_documents(
        model_name, [sentence.text for sentence in sentences], processes
    )
    multiwords = multiword_entries(load_lexical_entries())
    limits = multiword_limits(multiwords)
    index = EntryIndex(load_lexical_entries())

    records: list[dict[str, Any]] = []
    for sentence, tokens in zip(sentences, tagged, strict=True):
        text = sentence.text
        lexical_entries: list[dict[str, Any]] = []
        for position, length, matched in multiword_matches(
            [token.text.lower() for token in tokens],
            [token.head for token in tokens],
            multiwords,
            limits,
        ):
            start = tokens[position].start
            end = tokens[position + length - 1].start + len(
                tokens[position + length - 1].text
            )
            if matched is not None:
                keys = matched
            else:
                part_of_speech = counted_part_of_speech(tokens[position].spacy_tag)
                key = (
                    index.resolve(
                        tokens[position].text.lower(),
                        part_of_speech,
                        tokens[position].lemma,
                    )
                    if part_of_speech is not None
                    else None
                )
                keys = [key] if key is not None else []
            lexical_entries.extend(
                {
                    "lemma": lemma,
                    "part_of_speech": part_of_speech_of_entry,
                    "form": text[start:end],
                    "start": start,
                    "end": end,
                }
                for lemma, part_of_speech_of_entry in keys
            )
        if not lexical_entries:
            continue
        records.append(
            {
                "sentence": {
                    "language_tag": language_tag,
                    "origin": {"dataset": "tatoeba", "id": sentence.id},
                    "text": text,
                    "author": sentence.author,
                    "translations": [
                        {
                            "language_tag": tag,
                            "text": translation.text,
                            "author": translation.author,
                        }
                        for tag, translation in translations.get(sentence.id, [])
                    ],
                    "lexical_entries": lexical_entries,
                }
            }
        )
    return records
