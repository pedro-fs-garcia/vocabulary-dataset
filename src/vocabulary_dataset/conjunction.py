from collections import Counter
from functools import cache
from typing import Any

import spacy
from spacy.language import Language
from spacy.tokens import Doc

from vocabulary_dataset.pinned_dump import load_pinned_corpus
from vocabulary_dataset.schemas import PartOfSpeech

CONJUNCTION_PART_OF_SPEECH_BY_SPACY_TAG: dict[str, PartOfSpeech] = {
    "CCONJ": "CCONJ",
    "SCONJ": "SCONJ",
}


@cache
def _spacy_model(language_tag: str) -> Language:
    return spacy.load(load_pinned_corpus(language_tag).model, disable=["parser", "ner"])


def _first_conjunction_part_of_speech(
    doc: Doc, start: int, end: int
) -> PartOfSpeech | None:
    return next(
        (
            CONJUNCTION_PART_OF_SPEECH_BY_SPACY_TAG[token.pos_]
            for token in doc[start:end]
            if token.pos_ in CONJUNCTION_PART_OF_SPEECH_BY_SPACY_TAG
        ),
        None,
    )


def conjunction_part_of_speech(row: dict[str, Any]) -> PartOfSpeech | None:
    """Returns the CCONJ or SCONJ tag that the spaCy model of the language gives to the lemma of a Kaikki conjunction row."""
    lemma = row.get("word")
    language_tag = row.get("lang_code")
    if (
        not isinstance(lemma, str)
        or not lemma.strip()
        or not isinstance(language_tag, str)
    ):
        return None
    nlp = _spacy_model(language_tag)
    lemma_words = [token.lower_ for token in nlp.make_doc(lemma.strip())]
    example_texts = [
        text
        for sense in row.get("senses") or []
        if isinstance(sense, dict)
        for example in sense.get("examples") or []
        if isinstance(
            text := example.get("text") if isinstance(example, dict) else example, str
        )
    ]
    part_of_speech_counts: Counter[PartOfSpeech] = Counter()
    for doc in nlp.pipe(example_texts):
        words = [token.lower_ for token in doc]
        for start in range(len(words) - len(lemma_words) + 1):
            end = start + len(lemma_words)
            if words[start:end] != lemma_words:
                continue
            part_of_speech = _first_conjunction_part_of_speech(doc, start, end)
            if part_of_speech is not None:
                part_of_speech_counts[part_of_speech] += 1
    most_common = part_of_speech_counts.most_common(2)
    if most_common and (len(most_common) == 1 or most_common[0][1] > most_common[1][1]):
        return most_common[0][0]
    lemma_doc = nlp(lemma.strip())
    return _first_conjunction_part_of_speech(lemma_doc, 0, len(lemma_doc))
