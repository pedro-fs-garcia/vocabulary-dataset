import json
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

CHUNK_CHARACTER_CAP = 64 * 1024 * 1024


def read_records(path: Path) -> Iterator[dict[str, Any]]:
    record_lines: list[str] = []
    with path.open("r", encoding="utf-8") as file:
        for line in file:
            if line == "  {\n":
                record_lines = [line]
            elif line in ("  },\n", "  }\n"):
                record_lines.append("  }\n")
                yield json.loads("".join(record_lines))
            elif record_lines:
                record_lines.append(line)


def treated_path(directory: Path, language_tag: str, kind: str) -> Path:
    return directory / language_tag / f"{kind}.json"


def _record_texts(records: Iterable[Any]) -> Iterator[str]:
    separator = "[\n  "
    for record in records:
        yield separator + json.dumps(record, ensure_ascii=False, indent=2).replace(
            "\n", "\n  "
        )
        separator = ",\n  "
    yield "[]\n" if separator == "[\n  " else "\n]\n"


def write_records(path: Path, records: Iterable[Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        chunk: list[str] = []
        chunk_characters = 0
        for text in _record_texts(records):
            chunk.append(text)
            chunk_characters += len(text)
            if chunk_characters >= CHUNK_CHARACTER_CAP:
                file.write("".join(chunk))
                chunk, chunk_characters = [], 0
        file.write("".join(chunk))
