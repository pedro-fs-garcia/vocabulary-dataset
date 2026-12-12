import json
from pathlib import Path

import pytest

from vocabulary_dataset import PROJECT_ROOT, treated_files, write_documentation
from vocabulary_dataset.treated_files import (
    read_records,
    treated_path,
    write_records,
)


def test_records_are_read_one_by_one_from_an_indented_json_array(
    tmp_path: Path,
) -> None:
    path = tmp_path / "records.json"
    records = [{"a": {"text": "uno\n  },\n"}}, {"a": {"text": "dos"}}]
    path.write_text(
        json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )

    assert list(read_records(path)) == records


def test_an_empty_array_has_no_records(tmp_path: Path) -> None:
    path = tmp_path / "records.json"
    path.write_text("[]\n", encoding="utf-8")

    assert list(read_records(path)) == []


def test_the_treated_file_of_a_language_is_in_the_directory_of_its_tag(
    tmp_path: Path,
) -> None:
    assert (
        treated_path(tmp_path, "es", "lexical-entries")
        == tmp_path / "es" / "lexical-entries.json"
    )


def test_records_are_written_in_a_directory_that_does_not_exist_yet(
    tmp_path: Path,
) -> None:
    path = treated_path(tmp_path, "pt", "sentences")
    records = [{"a": {"text": "olá"}}, {"a": {"text": "adeus"}}]

    write_records(path, records)

    assert list(read_records(path)) == records


def test_records_are_written_from_an_iterator_in_chunks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(treated_files, "CHUNK_CHARACTER_CAP", 1)
    path = tmp_path / "records.json"
    records = [{"a": {"text": "uno\n  },\n"}}, {"a": {"text": "dos"}}]

    write_records(path, iter(records))

    assert (
        path.read_text(encoding="utf-8")
        == json.dumps(records, ensure_ascii=False, indent=2) + "\n"
    )


def test_no_records_are_written_as_an_empty_array(tmp_path: Path) -> None:
    path = tmp_path / "records.json"

    write_records(path, iter([]))

    assert path.read_text(encoding="utf-8") == "[]\n"


def test_the_documentation_is_written_into_the_treated_data_directory(
    tmp_path: Path,
) -> None:
    write_documentation(tmp_path)

    for name in ("ATTRIBUTION.md", "docs/dataset.md", "docs/sources.md"):
        assert (tmp_path / name).read_text(encoding="utf-8") == (
            PROJECT_ROOT / name
        ).read_text(encoding="utf-8")
