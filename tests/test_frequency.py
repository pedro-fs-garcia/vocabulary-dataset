from __future__ import annotations

import gzip
import json
from collections import Counter
from pathlib import Path
from typing import Any

from vocabulary_dataset.frequency import (
    TaggedWord,
    count_sentence,
    counted_part_of_speech,
    read_lexical_entries,
    read_sentences,
    resolve_frequencies,
    tag_sentences,
    treat_frequencies,
)
from vocabulary_dataset.pinned_dump import PinnedCorpus
from vocabulary_dataset.schemas import FrequencyRecord


def test_sentences_are_sampled_by_a_fixed_stride(tmp_path: Path) -> None:
    path = tmp_path / "corpus.txt.gz"
    with gzip.open(path, "wt", encoding="utf-8") as file:
        file.write("uno\n\ndos\ntres\ncuatro\ncinco\n")

    assert list(read_sentences(path, 2)) == ["uno", "tres", "cinco"]
    assert list(read_sentences(path, 1)) == ["uno", "dos", "tres", "cuatro", "cinco"]


def test_auxiliaries_count_as_verbs_and_other_tags_are_not_counted() -> None:
    assert counted_part_of_speech("AUX") == "VERB"
    assert counted_part_of_speech("NOUN") == "NOUN"
    assert counted_part_of_speech("PUNCT") is None
    assert counted_part_of_speech("PART") is None


def tagged_words(*words: tuple[str, str, str, int]) -> list[TaggedWord]:
    return [TaggedWord(text, tag, lemma, 0, head) for text, tag, lemma, head in words]


def test_a_sentence_counts_each_word_by_its_text_part_of_speech_and_lemma() -> None:
    tokens = tagged_words(
        ("Las", "DET", "el", 1), ("casas", "NOUN", "casa", 1), (".", "PUNCT", ".", 1)
    )

    counts = count_sentence(tokens, {})

    assert counts.tokens == Counter(
        {("las", "DET", "el"): 1, ("casas", "NOUN", "casa"): 1}
    )
    assert counts.multiwords == Counter()
    assert counts.total == 2


def test_the_words_of_a_multiword_lexical_entry_count_only_for_the_entry() -> None:
    tokens = tagged_words(
        ("Llegó", "VERB", "llegar", 0),
        ("a", "ADP", "a", 2),
        ("tiempo", "NOUN", "tiempo", 0),
    )
    multiwords = {("a", "tiempo"): [("a tiempo", "ADV")]}

    counts = count_sentence(tokens, multiwords)

    assert counts.tokens == Counter({("llegó", "VERB", "llegar"): 1})
    assert counts.multiwords == Counter({("a tiempo", "ADV"): 1})
    assert counts.total == 2


def test_the_longest_multiword_match_wins() -> None:
    tokens = tagged_words(
        ("ida", "NOUN", "ida", 0),
        ("y", "CCONJ", "y", 2),
        ("vuelta", "NOUN", "vuelta", 0),
    )
    multiwords = {
        ("ida", "y"): [("ida y", "NOUN")],
        ("ida", "y", "vuelta"): [("ida y vuelta", "NOUN")],
    }

    counts = count_sentence(tokens, multiwords)

    assert counts.multiwords == Counter({("ida y vuelta", "NOUN"): 1})
    assert counts.tokens == Counter()


def test_a_run_of_words_that_is_not_one_unit_is_not_a_multiword_occurrence() -> None:
    tokens = tagged_words(
        ("deseo", "NOUN", "deseo", 0),
        ("de", "ADP", "de", 3),
        ("una", "DET", "uno", 3),
        ("mujer", "NOUN", "mujer", 0),
    )
    multiwords = {("de", "una"): [("de una", "ADV")]}

    counts = count_sentence(tokens, multiwords)

    assert counts.multiwords == Counter()
    assert counts.tokens == Counter(
        {
            ("deseo", "NOUN", "deseo"): 1,
            ("de", "ADP", "de"): 1,
            ("una", "DET", "uno"): 1,
            ("mujer", "NOUN", "mujer"): 1,
        }
    )


def test_the_parser_separates_a_multiword_lemma_from_the_same_ordinary_words() -> None:
    counts = tag_sentences(
        "es_core_news_sm",
        ["¿Cómo provocar el deseo de una mujer?", "Lo entendí de una."],
        {("de", "una"): [("de una", "ADV")]},
        processes=1,
    )

    assert counts.multiwords == Counter({("de una", "ADV"): 1})


def entry(lemma: str, part_of_speech: str, *forms: str) -> dict[str, Any]:
    return {
        "lexical_entry": {
            "lemma": lemma,
            "part_of_speech": part_of_speech,
            "forms": [{"text": form} for form in forms],
        }
    }


def frequencies(
    records: list[dict[str, Any]],
) -> dict[tuple[str, str], tuple[int, int, float]]:
    return {
        (r["frequency"]["lemma"], r["frequency"]["part_of_speech"]): (
            r["frequency"]["count"],
            r["frequency"]["rank"],
            r["frequency"]["share"],
        )
        for r in records
    }


def test_a_word_counts_for_the_entry_that_has_its_form_and_part_of_speech() -> None:
    entries = [entry("casa", "NOUN", "casa", "casas"), entry("casar", "VERB", "casa")]
    tokens = Counter({("casas", "NOUN", "casa"): 3, ("casa", "VERB", "casar"): 1})

    records = resolve_frequencies(tokens, Counter(), 8, entries, "es")

    assert frequencies(records) == {
        ("casa", "NOUN"): (3, 1, 3 / 8),
        ("casar", "VERB"): (1, 2, 1 / 8),
    }


def test_frequency_records_follow_the_frequency_record_type() -> None:
    entries = [entry("casa", "NOUN", "casa", "casas")]
    tokens = Counter({("casas", "NOUN", "casa"): 3})

    records = resolve_frequencies(tokens, Counter(), 8, entries, "es")

    assert [
        FrequencyRecord.model_validate(record).model_dump() for record in records
    ] == records


def test_the_lemma_picks_between_entries_that_share_a_form() -> None:
    entries = [entry("ir", "VERB", "van"), entry("venir", "VERB", "van")]
    tokens = Counter({("van", "VERB", "ir"): 2})

    records = resolve_frequencies(tokens, Counter(), 2, entries, "es")

    assert frequencies(records) == {("ir", "VERB"): (2, 1, 1.0)}


def test_a_word_that_stays_ambiguous_is_not_counted() -> None:
    entries = [entry("ir", "VERB", "van"), entry("venir", "VERB", "van")]
    tokens = Counter({("van", "VERB", "vanir"): 2})

    assert resolve_frequencies(tokens, Counter(), 2, entries, "es") == []


def test_a_word_tagged_with_another_part_of_speech_counts_for_the_only_entry_with_its_form() -> (
    None
):
    entries = [entry("policía", "NOUN", "policía", "policías")]
    tokens = Counter({("policía", "PROPN", "Policía"): 5})

    records = resolve_frequencies(tokens, Counter(), 5, entries, "es")

    assert frequencies(records) == {("policía", "NOUN"): (5, 1, 1.0)}


def test_the_lemma_picks_between_entries_of_other_parts_of_speech_that_share_a_form() -> (
    None
):
    entries = [
        entry("Ver", "VERB", "ve"),
        entry("ir", "VERB", "ve"),
        entry("ve", "NOUN", "ve"),
    ]
    tokens = Counter({("ve", "PROPN", "ver"): 2})

    records = resolve_frequencies(tokens, Counter(), 2, entries, "es")

    assert frequencies(records) == {("Ver", "VERB"): (2, 1, 1.0)}


def test_a_word_tagged_with_another_part_of_speech_stays_uncounted_when_several_entries_have_its_form() -> (
    None
):
    entries = [entry("ir", "VERB", "ve"), entry("ver", "VERB", "ve")]
    tokens = Counter({("ve", "PROPN", "Ve"): 2})

    assert resolve_frequencies(tokens, Counter(), 2, entries, "es") == []


def test_the_lemma_finds_an_entry_whose_form_is_missing() -> None:
    entries = [entry("bilhete", "NOUN", "bilhete")]
    tokens = Counter({("bilhetes", "NOUN", "bilhete"): 4})

    records = resolve_frequencies(tokens, Counter(), 4, entries, "pt")

    assert frequencies(records) == {("bilhete", "NOUN"): (4, 1, 1.0)}


def test_multiword_counts_join_the_ranking_and_ties_follow_the_lemma() -> None:
    entries = [entry("tiempo", "NOUN", "tiempo"), entry("a tiempo", "ADV", "a tiempo")]
    tokens = Counter({("tiempo", "NOUN", "tiempo"): 2})
    multiwords = Counter({("a tiempo", "ADV"): 2})

    records = resolve_frequencies(tokens, multiwords, 4, entries, "es")

    assert frequencies(records) == {
        ("a tiempo", "ADV"): (2, 1, 0.5),
        ("tiempo", "NOUN"): (2, 2, 0.5),
    }
    assert records[0]["frequency"]["language_tag"] == "es"


def test_the_tagger_counts_the_words_of_the_sentences() -> None:
    counts = tag_sentences(
        "es_core_news_sm", ["Las casas son grandes."], {}, processes=1
    )

    assert counts.tokens[("casas", "NOUN", "casa")] == 1
    assert counts.tokens[("grandes", "ADJ", "grande")] == 1
    assert counts.total == 4


def test_frequencies_are_counted_from_the_sampled_corpus_and_cached(
    tmp_path: Path,
) -> None:
    corpus_path = tmp_path / "es.txt.gz"
    with gzip.open(corpus_path, "wt", encoding="utf-8") as file:
        file.write("La casa.\nOtra frase.\nMi casa grande.\nUna frase.\n")
    pinned_corpus = PinnedCorpus(
        url="unused", sha256="a" * 64, sample_every=2, model="es_core_news_sm"
    )
    entries = [entry("casa", "NOUN", "casa", "casas"), entry("grande", "ADJ", "grande")]

    records, total = treat_frequencies(
        "es",
        corpus_path,
        pinned_corpus,
        lambda: entries,
        tmp_path / "cache",
        processes=1,
    )
    corpus_path.unlink()
    cached_records, cached_total = treat_frequencies(
        "es",
        corpus_path,
        pinned_corpus,
        lambda: entries,
        tmp_path / "cache",
        processes=1,
    )

    assert frequencies(records) == {
        ("casa", "NOUN"): (2, 1, 2 / total),
        ("grande", "ADJ"): (1, 2, 1 / total),
    }
    assert (cached_records, cached_total) == (records, total)


def test_lexical_entries_are_read_with_only_their_forms_and_source_glosses(
    tmp_path: Path,
) -> None:
    path = tmp_path / "es-lexical-entries.json"
    full = [
        {
            "lexical_entry": {
                "language_tag": "es",
                "lemma": lemma,
                "part_of_speech": "NOUN",
                "forms": [{"text": lemma, "features": {}, "variety_tags": []}],
                "senses": [{"source_gloss": "Una cosa."}],
            }
        }
        for lemma in ("casa", "a tiempo")
    ]
    path.write_text(
        json.dumps(full, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    assert list(read_lexical_entries(path)) == [
        {
            "lexical_entry": {
                "lemma": lemma,
                "part_of_speech": "NOUN",
                "forms": [{"text": lemma}],
                "senses": [{"source_gloss": "Una cosa."}],
            }
        }
        for lemma in ("casa", "a tiempo")
    ]
