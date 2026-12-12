import functools
import gzip
import http.server
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest

from vocabulary_data_treatment.download import compressed_source, kaikki_source


@pytest.fixture
def served_directory(tmp_path: Path) -> Iterator[tuple[Path, str]]:
    served = tmp_path / "served"
    served.mkdir()
    handler = functools.partial(
        http.server.SimpleHTTPRequestHandler, directory=str(served)
    )
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield served, f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def test_kaikki_source_decompresses_a_gzip_dump(
    served_directory: tuple[Path, str], tmp_path: Path
) -> None:
    served, url = served_directory
    (served / "xx-extract.jsonl.gz").write_bytes(gzip.compress(b'{"word": "a"}\n'))

    path = kaikki_source(f"{url}/xx-extract.jsonl.gz", tmp_path / "xx")

    assert path == tmp_path / "xx" / "xx-extract.jsonl"
    assert path.read_bytes() == b'{"word": "a"}\n'
    assert [p.name for p in (tmp_path / "xx").iterdir()] == ["xx-extract.jsonl"]


def test_kaikki_source_keeps_a_plain_dump_under_its_own_name(
    served_directory: tuple[Path, str], tmp_path: Path
) -> None:
    served, url = served_directory
    (served / "kaikki.org-dictionary-Xx.jsonl").write_bytes(b'{"word": "a"}\n')

    path = kaikki_source(f"{url}/kaikki.org-dictionary-Xx.jsonl", tmp_path / "xx")

    assert path == tmp_path / "xx" / "kaikki.org-dictionary-Xx.jsonl"
    assert path.read_bytes() == b'{"word": "a"}\n'


def test_compressed_source_keeps_the_compressed_file(
    served_directory: tuple[Path, str], tmp_path: Path
) -> None:
    served, url = served_directory
    (served / "xx.txt.gz").write_bytes(gzip.compress(b"hola\n"))

    path = compressed_source(f"{url}/xx.txt.gz", tmp_path / "xx")

    assert path == tmp_path / "xx" / "xx.txt.gz"
    assert gzip.decompress(path.read_bytes()) == b"hola\n"


def test_compressed_source_does_not_download_an_existing_file(
    tmp_path: Path,
) -> None:
    destination = tmp_path / "xx"
    destination.mkdir()
    (destination / "xx.txt.gz").write_bytes(b"already here")

    path = compressed_source("http://127.0.0.1:1/xx.txt.gz", destination)

    assert path.read_bytes() == b"already here"
