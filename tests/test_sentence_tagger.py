import bz2
from pathlib import Path
from typing import Any

from vocabulary_dataset.sentence_tagger import (
    LexicalEntriesOfSentence,
    SentenceTagger,
    WordWithoutLexicalEntry,
)
from vocabulary_dataset.sentences import treat_sentences


def entry(lemma: str, part_of_speech: str, *forms: str) -> dict[str, Any]:
    return {
        "lexical_entry": {
            "lemma": lemma,
            "part_of_speech": part_of_speech,
            "forms": [{"text": form} for form in forms],
        }
    }


def test_a_counted_word_with_no_lexical_entry_is_in_the_second_list() -> None:
    tagger = SentenceTagger(
        "es_core_news_sm", lambda: [entry("casa", "NOUN", "casa", "casas")]
    )

    result = tagger.lexical_entries_of_sentences(["Las casas son grandes."])

    assert result == [
        LexicalEntriesOfSentence(
            lexical_entries=[
                {
                    "lemma": "casa",
                    "part_of_speech": "NOUN",
                    "form": "casas",
                    "start": 4,
                    "end": 9,
                }
            ],
            words_without_lexical_entry=[
                WordWithoutLexicalEntry(form="Las", start=0, end=3),
                WordWithoutLexicalEntry(form="son", start=10, end=13),
                WordWithoutLexicalEntry(form="grandes", start=14, end=21),
            ],
        )
    ]


def test_a_multiword_lemma_matches_only_where_its_words_are_one_unit() -> None:
    tagger = SentenceTagger(
        "es_core_news_sm", lambda: [entry("de una", "ADV", "de una")]
    )

    inside, outside = tagger.lexical_entries_of_sentences(
        ["Lo entendí de una", "el deseo de una mujer"]
    )

    assert inside.lexical_entries == [
        {
            "lemma": "de una",
            "part_of_speech": "ADV",
            "form": "de una",
            "start": 11,
            "end": 17,
        }
    ]
    assert outside.lexical_entries == []
    assert [word.form for word in outside.words_without_lexical_entry] == [
        "el",
        "deseo",
        "de",
        "una",
        "mujer",
    ]


def test_the_result_has_one_item_for_each_sentence_in_the_order_given() -> None:
    tagger = SentenceTagger(
        "es_core_news_sm", lambda: [entry("casa", "NOUN", "casa", "casas")]
    )

    results = tagger.lexical_entries_of_sentences(["Xyz.", "Una casa.", ""])

    assert [len(result.lexical_entries) for result in results] == [0, 1, 0]


def test_the_lexical_entries_are_those_of_the_treatment(tmp_path: Path) -> None:
    texts = [
        "Las casas son grandes.",
        "Lo entendí de una.",
        "¿Cómo está el deseo de una mujer?",
    ]
    sentences_path = tmp_path / "spa_sentences_detailed.tsv.bz2"
    sentences_path.write_bytes(
        bz2.compress(
            "".join(
                f"{id_}\tspa\t{text}\t\\N\t\\N\t2020-01-01 00:00:00\n"
                for id_, text in enumerate(texts, start=1)
            ).encode()
        )
    )
    entries = [
        entry("casa", "NOUN", "casa", "casas"),
        entry("grande", "ADJ", "grande", "grandes"),
        entry("de una", "ADV", "de una"),
        entry("mujer", "NOUN", "mujer"),
    ]

    records = treat_sentences(
        "es", "es_core_news_sm", sentences_path, {}, lambda: entries, processes=1
    )
    results = SentenceTagger(
        "es_core_news_sm", lambda: entries
    ).lexical_entries_of_sentences(texts)

    assert [record["sentence"]["lexical_entries"] for record in records] == [
        result.lexical_entries for result in results if result.lexical_entries
    ]
