import bz2
import random
from functools import partial
from pathlib import Path
from typing import Any

import pytest

from vocabulary_dataset import TREATED_DATA_DIR
from vocabulary_dataset.frequency import read_lexical_entries
from vocabulary_dataset.sentence_tagger import (
    LexicalEntriesOfSentence,
    SentenceTagger,
    WordWithoutLexicalEntry,
)
from vocabulary_dataset.sentences import treat_sentences
from vocabulary_dataset.treated_files import read_records, treated_path

SAMPLE_SIZE = 500


def entry(
    lemma: str,
    part_of_speech: str,
    *forms: str,
    source_glosses: tuple[str, ...] = ("Primera acepción.", "Segunda acepción."),
) -> dict[str, Any]:
    return {
        "lexical_entry": {
            "lemma": lemma,
            "part_of_speech": part_of_speech,
            "forms": [{"text": form} for form in forms],
            "senses": [{"source_gloss": gloss} for gloss in source_glosses],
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
                    "source_gloss": None,
                }
            ],
            words_without_lexical_entry=[
                WordWithoutLexicalEntry(form="Las", start=0, end=3),
                WordWithoutLexicalEntry(form="son", start=10, end=13),
                WordWithoutLexicalEntry(form="grandes", start=14, end=21),
            ],
        )
    ]


def test_the_tagger_names_the_sense_of_a_lexical_entry_with_one_sense() -> None:
    tagger = SentenceTagger(
        "es_core_news_sm",
        lambda: [
            entry(
                "casa",
                "NOUN",
                "casa",
                "casas",
                source_glosses=("Edificio para habitar.",),
            )
        ],
    )

    (result,) = tagger.lexical_entries_of_sentences(["Las casas."])

    (lexical_entry,) = result.lexical_entries
    assert lexical_entry["source_gloss"] == "Edificio para habitar."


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
            "source_gloss": None,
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
        entry(
            "casa",
            "NOUN",
            "casa",
            "casas",
            source_glosses=("Edificio para habitar.",),
        ),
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


@pytest.mark.parametrize(
    ("language_tag", "model_name"),
    [("es", "es_core_news_sm"), ("pt", "pt_core_news_sm")],
)
def test_the_lexical_entries_are_those_of_sentences_json(
    language_tag: str, model_name: str
) -> None:
    sentences_path = treated_path(TREATED_DATA_DIR, language_tag, "sentences")
    lexical_entries_path = treated_path(
        TREATED_DATA_DIR, language_tag, "lexical-entries"
    )
    if not sentences_path.exists() or not lexical_entries_path.exists():
        pytest.skip(f"the treated data of {language_tag} is not in treated_data/")
    generator = random.Random(0)
    sample: list[tuple[str, list[dict[str, Any]]]] = []
    for number, record in enumerate(read_records(sentences_path)):
        sentence = record["sentence"]
        item = (sentence["text"], sentence["lexical_entries"])
        if len(sample) < SAMPLE_SIZE:
            sample.append(item)
        elif (slot := generator.randint(0, number)) < SAMPLE_SIZE:
            sample[slot] = item

    results = SentenceTagger(
        model_name, partial(read_lexical_entries, lexical_entries_path)
    ).lexical_entries_of_sentences([text for text, _ in sample])

    assert len(sample) == SAMPLE_SIZE
    assert [
        (text, result.lexical_entries) for (text, _), result in zip(sample, results)
    ] == [(text, expected) for text, expected in sample]
