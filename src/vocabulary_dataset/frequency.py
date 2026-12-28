import gzip
import hashlib
import json
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from concurrent.futures import FIRST_COMPLETED, Future, ProcessPoolExecutor, wait
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, NamedTuple

import spacy

from vocabulary_dataset.pinned_dump import PinnedCorpus
from vocabulary_dataset.treated_files import read_records

CHUNK_SIZE = 2000
COUNTED_PART_OF_SPEECH = {
    "NOUN": "NOUN",
    "VERB": "VERB",
    "AUX": "VERB",
    "ADJ": "ADJ",
    "ADV": "ADV",
    "NUM": "NUM",
    "INTJ": "INTJ",
    "DET": "DET",
    "PRON": "PRON",
    "ADP": "ADP",
    "CCONJ": "CCONJ",
    "SCONJ": "SCONJ",
    "PROPN": "PROPN",
}

# The parser stays on, because a multiword occurrence needs the word each word depends on.
SPACY_DISABLED_PIPES = ["ner"]

Multiwords = dict[tuple[str, ...], list[tuple[str, str]]]


class TaggedWord(NamedTuple):
    text: str
    spacy_tag: str
    lemma: str
    start: int
    head: int


@dataclass
class Counts:
    tokens: Counter[tuple[str, str, str]] = field(default_factory=Counter)
    multiwords: Counter[tuple[str, str]] = field(default_factory=Counter)
    total: int = 0

    def add(self, other: Counts) -> None:
        self.tokens.update(other.tokens)
        self.multiwords.update(other.multiwords)
        self.total += other.total


def counted_part_of_speech(upos: str) -> str | None:
    return COUNTED_PART_OF_SPEECH.get(upos)


def read_sentences(corpus_path: Path, stride: int) -> Iterator[str]:
    position = 0
    with gzip.open(corpus_path, "rt", encoding="utf-8", errors="replace") as file:
        for line in file:
            sentence = line.strip()
            if not sentence:
                continue
            if position % stride == 0:
                yield sentence
            position += 1


def read_lexical_entries(path: Path) -> Iterator[dict[str, Any]]:
    for record in read_records(path):
        entry = record["lexical_entry"]
        yield {
            "lexical_entry": {
                "lemma": entry["lemma"],
                "part_of_speech": entry["part_of_speech"],
                "forms": [{"text": form["text"]} for form in entry["forms"]],
                "senses": [
                    {"source_gloss": sense["source_gloss"]} for sense in entry["senses"]
                ],
            }
        }


def multiword_entries(lexical_entry_records: Iterable[dict[str, Any]]) -> Multiwords:
    multiwords: Multiwords = {}
    for record in lexical_entry_records:
        entry = record["lexical_entry"]
        words = tuple(entry["lemma"].lower().split())
        if len(words) > 1:
            multiwords.setdefault(words, []).append(
                (entry["lemma"], entry["part_of_speech"])
            )
    return multiwords


def multiword_limits(multiwords: Multiwords) -> tuple[int, set[str]]:
    return (
        max((len(words) for words in multiwords), default=1),
        {words[0] for words in multiwords},
    )


def is_one_unit(heads: list[int], start: int, end: int) -> bool:
    """Returns whether at most one word of the run depends on a word outside the run."""
    return (
        sum(not start <= heads[position] < end for position in range(start, end)) <= 1
    )


def multiword_matches(
    texts: list[str],
    heads: list[int],
    multiwords: Multiwords,
    limits: tuple[int, set[str]],
) -> Iterator[tuple[int, int, list[tuple[str, str]] | None]]:
    longest, first_words = limits
    position = 0
    while position < len(texts):
        matched = None
        candidate_lengths = (
            range(min(longest, len(texts) - position), 1, -1)
            if texts[position] in first_words
            else ()
        )
        for length in candidate_lengths:
            candidate = tuple(texts[position : position + length])
            if candidate in multiwords and is_one_unit(
                heads, position, position + length
            ):
                matched = (length, multiwords[candidate])
                break
        if matched is None:
            yield position, 1, None
            position += 1
        else:
            yield position, matched[0], matched[1]
            position += matched[0]


def count_sentence(
    tokens: list[TaggedWord],
    multiwords: Multiwords,
    limits: tuple[int, set[str]] | None = None,
) -> Counts:
    counts = Counts()
    texts = [token.text.lower() for token in tokens]
    for position, _, entries in multiword_matches(
        texts,
        [token.head for token in tokens],
        multiwords,
        limits or multiword_limits(multiwords),
    ):
        if entries is not None:
            counts.multiwords.update(entries)
            counts.total += 1
            continue
        part_of_speech = counted_part_of_speech(tokens[position].spacy_tag)
        if part_of_speech is not None:
            counts.tokens[
                (texts[position], part_of_speech, tokens[position].lemma)
            ] += 1
            counts.total += 1
    return counts


_nlp: Any = None
_multiwords: Multiwords = {}
_limits: tuple[int, set[str]] = (1, set())


def _load_model(model_name: str, multiwords: Multiwords) -> None:
    global _nlp, _multiwords, _limits
    _nlp = spacy.load(model_name, disable=SPACY_DISABLED_PIPES)
    _multiwords = multiwords
    _limits = multiword_limits(multiwords)


def _count_chunk(sentences: list[str]) -> Counts:
    counts = Counts()
    for doc in _nlp.pipe(sentences, batch_size=500):
        counts.add(count_sentence(tagged_words(doc), _multiwords, _limits))
    return counts


def tagged_words(doc: Any) -> list[TaggedWord]:
    return [
        TaggedWord(token.text, token.pos_, token.lemma_, token.idx, token.head.i)
        for token in doc
    ]


def _tag_chunk(sentences: list[str]) -> list[list[TaggedWord]]:
    return [tagged_words(doc) for doc in _nlp.pipe(sentences, batch_size=500)]


def tag_documents(
    model_name: str, sentences: list[str], processes: int
) -> list[list[TaggedWord]]:
    with ProcessPoolExecutor(
        max_workers=processes, initializer=_load_model, initargs=(model_name, {})
    ) as executor:
        return [
            tagged
            for chunk in executor.map(_tag_chunk, _chunks(sentences))
            for tagged in chunk
        ]


def _chunks(sentences: Iterable[str]) -> Iterator[list[str]]:
    chunk: list[str] = []
    for sentence in sentences:
        chunk.append(sentence)
        if len(chunk) == CHUNK_SIZE:
            yield chunk
            chunk = []
    if chunk:
        yield chunk


def tag_sentences(
    model_name: str,
    sentences: Iterable[str],
    multiwords: Multiwords,
    processes: int,
) -> Counts:
    counts = Counts()
    with ProcessPoolExecutor(
        max_workers=processes,
        initializer=_load_model,
        initargs=(model_name, multiwords),
    ) as executor:
        pending: set[Future[Counts]] = set()
        for chunk in _chunks(sentences):
            pending.add(executor.submit(_count_chunk, chunk))
            if len(pending) >= processes * 2:
                done, pending = wait(pending, return_when=FIRST_COMPLETED)
                for future in done:
                    counts.add(future.result())
        for future in pending:
            counts.add(future.result())
    return counts


class EntryIndex:
    def __init__(self, lexical_entry_records: Iterable[dict[str, Any]]) -> None:
        self.keys: set[tuple[str, str]] = set()
        self._by_form: dict[tuple[str, str], set[tuple[str, str]]] = {}
        self._by_text: dict[str, set[tuple[str, str]]] = {}
        for record in lexical_entry_records:
            entry = record["lexical_entry"]
            key = (entry["lemma"], entry["part_of_speech"])
            self.keys.add(key)
            for form in entry["forms"]:
                text = form["text"].lower()
                self._by_form.setdefault((text, entry["part_of_speech"]), set()).add(
                    key
                )
                self._by_text.setdefault(text, set()).add(key)

    def resolve(
        self, text: str, part_of_speech: str, lemma: str
    ) -> tuple[str, str] | None:
        candidates = self._by_form.get((text, part_of_speech), set())
        if len(candidates) > 1:
            candidates = {key for key in candidates if key[0] == lemma}
        if not candidates and (lemma, part_of_speech) in self.keys:
            candidates = {(lemma, part_of_speech)}
        if not candidates:
            candidates = self._by_text.get(text, set())
            if len(candidates) > 1:
                candidates = {
                    key for key in candidates if key[0].lower() == lemma.lower()
                }
        return next(iter(candidates)) if len(candidates) == 1 else None


def resolve_frequencies(
    token_counts: Counter[tuple[str, str, str]],
    multiword_counts: Counter[tuple[str, str]],
    total: int,
    lexical_entry_records: Iterable[dict[str, Any]],
    language_tag: str,
) -> list[dict[str, Any]]:
    index = EntryIndex(lexical_entry_records)
    counts: Counter[tuple[str, str]] = Counter()
    for (text, part_of_speech, lemma), count in token_counts.items():
        key = index.resolve(text, part_of_speech, lemma)
        if key is not None:
            counts[key] += count
    for key, count in multiword_counts.items():
        if key in index.keys:
            counts[key] += count

    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return [
        {
            "frequency": {
                "language_tag": language_tag,
                "lemma": lemma,
                "part_of_speech": part_of_speech,
                "count": count,
                "rank": rank,
                "share": count / total,
            }
        }
        for rank, ((lemma, part_of_speech), count) in enumerate(ranked, start=1)
    ]


def dump_counts(counts: Counts, path: Path) -> None:
    path.write_text(
        json.dumps(
            {
                "total": counts.total,
                "tokens": [[*key, count] for key, count in counts.tokens.items()],
                "multiwords": [
                    [*key, count] for key, count in counts.multiwords.items()
                ],
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def load_counts(path: Path) -> Counts:
    content = json.loads(path.read_text(encoding="utf-8"))
    return Counts(
        tokens=Counter({(t, p, lemma): c for t, p, lemma, c in content["tokens"]}),
        multiwords=Counter({(lemma, p): c for lemma, p, c in content["multiwords"]}),
        total=content["total"],
    )


def treat_frequencies(
    language_tag: str,
    corpus_path: Path,
    pinned_corpus: PinnedCorpus,
    load_lexical_entries: Callable[[], Iterable[dict[str, Any]]],
    cache_directory: Path,
    processes: int,
) -> tuple[list[dict[str, Any]], int]:
    multiwords = multiword_entries(load_lexical_entries())
    cache_key = hashlib.sha256(
        json.dumps(
            [
                pinned_corpus.sha256,
                pinned_corpus.sample_every,
                pinned_corpus.model,
                spacy.__version__,
                SPACY_DISABLED_PIPES,
                sorted(" ".join(words) for words in multiwords),
            ]
        ).encode()
    ).hexdigest()[:16]
    cache_path = cache_directory / f"{language_tag}-counts-{cache_key}.json"
    if cache_path.exists():
        counts = load_counts(cache_path)
    else:
        counts = tag_sentences(
            pinned_corpus.model,
            read_sentences(corpus_path, pinned_corpus.sample_every),
            multiwords,
            processes,
        )
        cache_directory.mkdir(parents=True, exist_ok=True)
        dump_counts(counts, cache_path)
    return (
        resolve_frequencies(
            counts.tokens,
            counts.multiwords,
            counts.total,
            load_lexical_entries(),
            language_tag,
        ),
        counts.total,
    )
