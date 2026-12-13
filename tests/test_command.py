from __future__ import annotations

import gzip
import hashlib
import http.server
import io
import json
import tarfile
from pathlib import Path
from typing import Any

import pytest
from test_dataset_document import RECORD_TYPE_BY_KEY
from test_sentences import write_links, write_sentences

import vocabulary_dataset
from vocabulary_dataset import pinned_dump

GLOSS_BY_LEMMA_BY_LANGUAGE_TAG = {
    "es": {
        "casa": "Edificio donde vive una familia.",
        "hogar": "Lugar donde vive una persona.",
    },
    "pt": {
        "casa": "Edifício onde mora uma família.",
        "lar": "Lugar onde mora uma pessoa.",
    },
    "en": {
        "house": "A building where a family lives.",
        "home": "The place where a person lives.",
    },
}
SENTENCE_BY_LANGUAGE_TAG = {
    "es": "La casa es grande.",
    "pt": "A casa é grande.",
    "en": "The house is big.",
}
TATOEBA_CODE_BY_LANGUAGE_TAG = {"es": "spa", "pt": "por", "en": "eng"}
MODEL_BY_LANGUAGE_TAG = {
    "es": "es_core_news_sm",
    "pt": "pt_core_news_sm",
    "en": "en_core_web_sm",
}
RECORD_KEY_BY_FILE_NAME = {
    "lexical-entries.json": "lexical_entry",
    "sense-synonyms.json": "sense_synonym",
    "sense-translations.json": "sense_translation",
    "frequencies.json": "frequency",
    "sentences.json": "sentence",
}


def sha256_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wordnet(language_tag: str, lemmas: list[str]) -> bytes:
    entries = "".join(
        f'<LexicalEntry id="omw-{language_tag}-{lemma}-n">'
        f'<Lemma writtenForm="{lemma}" partOfSpeech="n" />'
        f'<Sense id="omw-{language_tag}-{lemma}-1-n" synset="omw-{language_tag}-1-n" />'
        "</LexicalEntry>"
        for lemma in lemmas
    )
    members = " ".join(f"omw-{language_tag}-{lemma}-1-n" for lemma in lemmas)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        "<LexicalResource>"
        f'<Lexicon id="omw-{language_tag}" language="{language_tag}">'
        f"{entries}"
        f'<Synset id="omw-{language_tag}-1-n" ili="i1" partOfSpeech="n" members="{members}" />'
        "</Lexicon>"
        "</LexicalResource>"
    ).encode()


def write_pinned_sources(served: Path, url: str, pins_path: Path) -> None:
    pins: list[str] = []

    for tag, gloss_by_lemma in GLOSS_BY_LEMMA_BY_LANGUAGE_TAG.items():
        rows: list[dict[str, Any]] = [
            {
                "word": lemma,
                "pos": "noun",
                "lang_code": tag,
                "senses": [{"glosses": [gloss]}],
            }
            for lemma, gloss in gloss_by_lemma.items()
        ]
        dump = "".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        (served / f"{tag}-extract.jsonl.gz").write_bytes(gzip.compress(dump.encode()))
        pins.append(
            f'[{tag}]\nurl = "{url}/{tag}-extract.jsonl.gz"\n'
            f'sha256 = "{hashlib.sha256(dump.encode()).hexdigest()}"\n'
        )

    with tarfile.open(served / "omw-2.0.tar.xz", "w:xz") as archive:
        for tag, gloss_by_lemma in GLOSS_BY_LEMMA_BY_LANGUAGE_TAG.items():
            content = wordnet(tag, list(gloss_by_lemma))
            info = tarfile.TarInfo(f"omw-2.0/omw-{tag}/omw-{tag}.xml")
            info.size = len(content)
            archive.addfile(info, io.BytesIO(content))
    pins.append(
        f'[omw]\nurl = "{url}/omw-2.0.tar.xz"\n'
        f'sha256 = "{sha256_of(served / "omw-2.0.tar.xz")}"\n'
    )

    for tag, sentence in SENTENCE_BY_LANGUAGE_TAG.items():
        (served / f"{tag}.txt.gz").write_bytes(gzip.compress(f"{sentence}\n".encode()))
        pins.append(
            f'[opensubtitles.{tag}]\nurl = "{url}/{tag}.txt.gz"\n'
            f'sha256 = "{sha256_of(served / f"{tag}.txt.gz")}"\n'
            f'sample_every = 1\nmodel = "{MODEL_BY_LANGUAGE_TAG[tag]}"\n'
        )

    sentence_ids = range(1, len(SENTENCE_BY_LANGUAGE_TAG) + 1)
    write_links(
        served / "links.tar.bz2",
        [(a, b) for a in sentence_ids for b in sentence_ids if a != b],
    )
    pins.append(
        f'[tatoeba]\nexported = "2026-01-01"\nlinks_url = "{url}/links.tar.bz2"\n'
    )
    for sentence_id, (tag, sentence) in zip(
        sentence_ids, SENTENCE_BY_LANGUAGE_TAG.items(), strict=True
    ):
        code = TATOEBA_CODE_BY_LANGUAGE_TAG[tag]
        file_name = f"{code}_sentences_detailed.tsv.bz2"
        write_sentences(served / file_name, [(sentence_id, code, sentence, None)])
        pins.append(
            f'[tatoeba.{tag}]\ncode = "{code}"\nurl = "{url}/{file_name}"\n'
            f"has_sentences = {'false' if tag == 'en' else 'true'}\n"
        )

    pins_path.write_text("\n".join(pins), encoding="utf-8")


def test_the_command_writes_every_file_of_the_dataset_from_the_pinned_sources(
    served_directory: tuple[Path, str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    served, url = served_directory
    pins_path = tmp_path / "pinned-dump.toml"
    write_pinned_sources(served, url, pins_path)
    treated_data_dir = tmp_path / "treated_data"
    monkeypatch.setattr(pinned_dump, "PINNED_DUMP_PATH", pins_path)
    monkeypatch.setattr(vocabulary_dataset, "DUMP_PATH", tmp_path / "dump")
    monkeypatch.setattr(vocabulary_dataset, "TREATED_DATA_DIR", treated_data_dir)

    vocabulary_dataset.main()

    assert sorted(
        path.relative_to(treated_data_dir).as_posix()
        for path in treated_data_dir.rglob("*")
        if path.is_file()
    ) == sorted(
        [
            "ATTRIBUTION.md",
            "docs/dataset.md",
            "docs/sources.md",
            "en/lexical-entries.json",
            "en/sense-synonyms.json",
            "en/sense-translations.json",
            "en/frequencies.json",
            "es/lexical-entries.json",
            "es/sense-synonyms.json",
            "es/sense-translations.json",
            "es/frequencies.json",
            "es/sentences.json",
            "pt/lexical-entries.json",
            "pt/sense-synonyms.json",
            "pt/frequencies.json",
            "pt/sentences.json",
            "treatment-report.json",
        ]
    )
    assert (treated_data_dir / "treatment-report.json").read_text(
        encoding="utf-8"
    ) == json.dumps(
        json.loads(capsys.readouterr().out), ensure_ascii=False, indent=2
    ) + "\n"
    for path in treated_data_dir.glob("*/*.json"):
        records = json.loads(path.read_text(encoding="utf-8"))
        assert records, path
        for record in records:
            assert list(record) == [RECORD_KEY_BY_FILE_NAME[path.name]]
            record_type = RECORD_TYPE_BY_KEY[RECORD_KEY_BY_FILE_NAME[path.name]]
            assert record_type.model_validate(record).model_dump() == record


def test_the_command_prints_a_line_to_stderr_when_each_step_starts(
    served_directory: tuple[Path, str],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    served, url = served_directory
    pins_path = tmp_path / "pinned-dump.toml"
    write_pinned_sources(served, url, pins_path)
    monkeypatch.setattr(pinned_dump, "PINNED_DUMP_PATH", pins_path)
    monkeypatch.setattr(vocabulary_dataset, "DUMP_PATH", tmp_path / "dump")
    monkeypatch.setattr(vocabulary_dataset, "TREATED_DATA_DIR", tmp_path / "treated")
    monkeypatch.setattr(
        http.server.SimpleHTTPRequestHandler, "log_message", lambda *args: None
    )

    vocabulary_dataset.main()

    output = capsys.readouterr()
    assert output.err.splitlines() == [
        "Open Multilingual Wordnet archive",
        "en lexical entries",
        "en sense synonyms",
        "es lexical entries",
        "es sense synonyms",
        "pt lexical entries",
        "pt sense synonyms",
        "sense translations in the Kaikki dumps",
        "en sense translations",
        "es sense translations",
        "en frequencies",
        "es frequencies",
        "pt frequencies",
        "Tatoeba export",
        "es sentences",
        "pt sentences",
    ]
    json.loads(output.out)
