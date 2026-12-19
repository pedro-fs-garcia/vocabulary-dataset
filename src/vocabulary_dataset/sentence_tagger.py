from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

import spacy

from vocabulary_dataset.frequency import (
    SPACY_DISABLED_PIPES,
    EntryIndex,
    Multiwords,
    TaggedWord,
    counted_part_of_speech,
    multiword_entries,
    multiword_limits,
    multiword_matches,
    tagged_words,
)

SPACY_BATCH_SIZE = 500


@dataclass(frozen=True)
class WordWithoutLexicalEntry:
    form: str
    start: int
    end: int


@dataclass(frozen=True)
class LexicalEntriesOfSentence:
    lexical_entries: list[dict[str, Any]]
    words_without_lexical_entry: list[WordWithoutLexicalEntry]


def lexical_entries_of_sentence(
    text: str,
    tokens: list[TaggedWord],
    multiwords: Multiwords,
    limits: tuple[int, set[str]],
    index: EntryIndex,
) -> LexicalEntriesOfSentence:
    lexical_entries: list[dict[str, Any]] = []
    words_without_lexical_entry: list[WordWithoutLexicalEntry] = []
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
            if part_of_speech is None:
                continue
            key = index.resolve(
                tokens[position].text.lower(), part_of_speech, tokens[position].lemma
            )
            if key is None:
                words_without_lexical_entry.append(
                    WordWithoutLexicalEntry(form=text[start:end], start=start, end=end)
                )
                continue
            keys = [key]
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
    return LexicalEntriesOfSentence(lexical_entries, words_without_lexical_entry)


class SentenceTagger:
    def __init__(
        self,
        model_name: str,
        load_lexical_entries: Callable[[], Iterable[dict[str, Any]]],
    ) -> None:
        self._nlp = spacy.load(model_name, disable=SPACY_DISABLED_PIPES)
        self._multiwords = multiword_entries(load_lexical_entries())
        self._limits = multiword_limits(self._multiwords)
        self._index = EntryIndex(load_lexical_entries())

    def lexical_entries_of_sentences(
        self, texts: list[str]
    ) -> list[LexicalEntriesOfSentence]:
        return [
            lexical_entries_of_sentence(
                text, tagged_words(doc), self._multiwords, self._limits, self._index
            )
            for text, doc in zip(
                texts, self._nlp.pipe(texts, batch_size=SPACY_BATCH_SIZE), strict=True
            )
        ]
