from __future__ import annotations

import bz2
import io
import tarfile
from pathlib import Path
from typing import Any

import pytest

from vocabulary_dataset.pinned_dump import load_pinned_tatoeba
from vocabulary_dataset.schemas import SentenceRecord
from vocabulary_dataset.sentences import (
    TatoebaSentence,
    read_tatoeba_sentences,
    read_tatoeba_translations,
    treat_sentences,
)


def write_sentences(path: Path, rows: list[tuple[int, str, str, str | None]]) -> None:
    content = "".join(
        f"{id_}\t{lang}\t{text}\t{author or '\\N'}\t\\N\t2020-01-01 00:00:00\n"
        for id_, lang, text, author in rows
    )
    path.write_bytes(bz2.compress(content.encode()))


def write_links(path: Path, links: list[tuple[int, int]]) -> None:
    content = "".join(f"{a}\t{b}\n" for a, b in links).encode()
    with tarfile.open(path, "w:bz2") as archive:
        info = tarfile.TarInfo("links.csv")
        info.size = len(content)
        archive.addfile(info, io.BytesIO(content))


def test_load_pinned_tatoeba_reads_the_repository_file() -> None:
    pinned = load_pinned_tatoeba()

    assert pinned.exported.count("-") == 2
    assert pinned.links_url.endswith("/links.tar.bz2")
    assert pinned.languages["es"].code == "spa"
    assert pinned.languages["es"].url.endswith("/spa_sentences_detailed.tsv.bz2")
    assert pinned.languages["es"].has_sentences is True
    assert pinned.languages["en"].has_sentences is False


def test_sentences_are_read_with_their_ids_and_authors(tmp_path: Path) -> None:
    path = tmp_path / "spa_sentences_detailed.tsv.bz2"
    write_sentences(path, [(1, "spa", "Hola.", "Shishir"), (2, "spa", "Adiós.", None)])

    assert list(read_tatoeba_sentences(path)) == [
        TatoebaSentence(id=1, text="Hola.", author="Shishir"),
        TatoebaSentence(id=2, text="Adiós.", author=None),
    ]


def test_translations_keep_only_links_between_the_wanted_sentences(
    tmp_path: Path,
) -> None:
    path = tmp_path / "links.tar.bz2"
    write_links(path, [(1, 10), (10, 1), (1, 99), (2, 11), (2, 1)])

    translations = read_tatoeba_translations(path, {1, 2}, {10, 11})

    assert translations == {1: [10], 2: [11]}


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


def test_a_sentence_carries_its_translations_and_the_entries_it_contains(
    tmp_path: Path,
) -> None:
    sentences_path = tmp_path / "spa_sentences_detailed.tsv.bz2"
    write_sentences(
        sentences_path,
        [
            (1, "spa", "Las casas son grandes.", "Shishir"),
            (2, "spa", "Xyz.", "Shishir"),
        ],
    )
    translations = {
        1: [
            ("en", TatoebaSentence(id=10, text="The houses are big.", author="CK")),
            ("pt", TatoebaSentence(id=11, text="As casas são grandes.", author=None)),
        ]
    }
    entries = [
        entry(
            "casa",
            "NOUN",
            "casa",
            "casas",
            source_glosses=("Edificio para habitar.",),
        ),
        entry("grande", "ADJ", "grande", "grandes"),
    ]

    records = treat_sentences(
        "es",
        "es_core_news_sm",
        sentences_path,
        translations,
        lambda: entries,
        processes=1,
    )

    assert records == [
        {
            "sentence": {
                "language_tag": "es",
                "origin": {"dataset": "tatoeba", "id": 1},
                "text": "Las casas son grandes.",
                "author": "Shishir",
                "translations": [
                    {
                        "language_tag": "en",
                        "text": "The houses are big.",
                        "author": "CK",
                    },
                    {
                        "language_tag": "pt",
                        "text": "As casas são grandes.",
                        "author": None,
                    },
                ],
                "lexical_entries": [
                    {
                        "lemma": "casa",
                        "part_of_speech": "NOUN",
                        "form": "casas",
                        "start": 4,
                        "end": 9,
                        "source_gloss": "Edificio para habitar.",
                    },
                    {
                        "lemma": "grande",
                        "part_of_speech": "ADJ",
                        "form": "grandes",
                        "start": 14,
                        "end": 21,
                        "source_gloss": None,
                    },
                ],
            }
        }
    ]


def test_a_multiword_lemma_is_marked_only_where_its_words_are_one_unit(
    tmp_path: Path,
) -> None:
    sentences_path = tmp_path / "spa_sentences_detailed.tsv.bz2"
    write_sentences(
        sentences_path,
        [
            (1, "spa", "¿Cómo provocar el deseo de una mujer?", None),
            (2, "spa", "Lo entendí de una.", None),
        ],
    )

    records = treat_sentences(
        "es",
        "es_core_news_sm",
        sentences_path,
        {},
        lambda: [entry("de una", "ADV", "de una")],
        processes=1,
    )

    assert [record["sentence"]["text"] for record in records] == ["Lo entendí de una."]
    assert records[0]["sentence"]["lexical_entries"] == [
        {
            "lemma": "de una",
            "part_of_speech": "ADV",
            "form": "de una",
            "start": 11,
            "end": 17,
            "source_gloss": None,
        }
    ]


def test_sentence_records_follow_the_sentence_record_type(tmp_path: Path) -> None:
    sentences_path = tmp_path / "spa_sentences_detailed.tsv.bz2"
    write_sentences(sentences_path, [(1, "spa", "Las casas.", None)])
    translations = {1: [("pt", TatoebaSentence(id=11, text="As casas.", author=None))]}
    entries = [entry("casa", "NOUN", "casa", "casas")]

    records = treat_sentences(
        "es",
        "es_core_news_sm",
        sentences_path,
        translations,
        lambda: entries,
        processes=1,
    )

    assert records
    assert [
        SentenceRecord.model_validate(record).model_dump() for record in records
    ] == records


@pytest.mark.parametrize(
    ("source_glosses", "source_gloss"),
    [
        (("Edificio para habitar.",), "Edificio para habitar."),
        (("Edificio para habitar.", "Linaje."), None),
    ],
)
def test_a_lexical_entry_in_a_sentence_names_its_sense_only_when_it_has_one(
    tmp_path: Path, source_glosses: tuple[str, ...], source_gloss: str | None
) -> None:
    sentences_path = tmp_path / "spa_sentences_detailed.tsv.bz2"
    write_sentences(sentences_path, [(1, "spa", "Las casas.", None)])

    records = treat_sentences(
        "es",
        "es_core_news_sm",
        sentences_path,
        {},
        lambda: [entry("casa", "NOUN", "casa", "casas", source_glosses=source_glosses)],
        processes=1,
    )

    (lexical_entry,) = records[0]["sentence"]["lexical_entries"]
    assert lexical_entry["source_gloss"] == source_gloss
