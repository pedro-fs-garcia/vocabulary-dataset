import hashlib
from pathlib import Path

import pytest

from vocabulary_data_treatment.pinned_dump import (
    DumpChecksumError,
    load_pinned_corpus,
    load_pinned_dump,
    verify_dump,
)


def test_load_pinned_dump_reads_the_repository_file() -> None:
    pinned_dump = load_pinned_dump("es")

    assert pinned_dump.url.startswith("https://kaikki.org/")
    assert len(pinned_dump.sha256) == 64


def test_verify_dump_accepts_the_pinned_file(tmp_path: Path) -> None:
    dump_path = tmp_path / "dump.jsonl"
    dump_path.write_bytes(b"{}\n")
    sha256 = hashlib.sha256(b"{}\n").hexdigest()

    verify_dump(dump_path, sha256)


def test_verify_dump_rejects_another_file(tmp_path: Path) -> None:
    dump_path = tmp_path / "dump.jsonl"
    dump_path.write_bytes(b"{}\n")

    with pytest.raises(DumpChecksumError):
        verify_dump(dump_path, "0" * 64)


def test_load_pinned_corpus_reads_the_repository_file() -> None:
    pinned_corpus = load_pinned_corpus("es")

    assert pinned_corpus.url.startswith("https://object.pouta.csc.fi/OPUS-OpenSubtitles/v2018/")
    assert len(pinned_corpus.sha256) == 64
    assert pinned_corpus.sample_every >= 1
    assert pinned_corpus.model == "es_core_news_sm"
