import functools
import gzip
import hashlib
import http.server
import io
import tarfile
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest

from vocabulary_dataset import download
from vocabulary_dataset.download import (
    compressed_source,
    kaikki_source,
    verified_omw_source,
)
from vocabulary_dataset.pinned_dump import DumpChecksumError, PinnedDump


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


def write_omw_archive(path: Path) -> bytes:
    content = b"<LexicalResource/>"
    with tarfile.open(path, "w:xz") as archive:
        info = tarfile.TarInfo("omw-2.0/omw-xx/omw-xx.xml")
        info.size = len(content)
        archive.addfile(info, io.BytesIO(content))
    return content


def test_verified_omw_source_extracts_the_pinned_archive(
    served_directory: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    served, url = served_directory
    content = write_omw_archive(served / "omw-2.0.tar.xz")
    sha256 = hashlib.sha256((served / "omw-2.0.tar.xz").read_bytes()).hexdigest()
    monkeypatch.setattr(
        download,
        "load_pinned_omw",
        lambda: PinnedDump(url=f"{url}/omw-2.0.tar.xz", sha256=sha256),
    )

    verified_omw_source(tmp_path / "omw")

    assert (
        tmp_path / "omw" / "omw-2.0" / "omw-xx" / "omw-xx.xml"
    ).read_bytes() == content
    assert (tmp_path / "omw" / "omw-2.0.tar.xz").exists()


def test_a_second_omw_source_run_does_not_download_the_archive_again(
    served_directory: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    served, url = served_directory
    content = write_omw_archive(served / "omw-2.0.tar.xz")
    sha256 = hashlib.sha256((served / "omw-2.0.tar.xz").read_bytes()).hexdigest()
    monkeypatch.setattr(
        download,
        "load_pinned_omw",
        lambda: PinnedDump(url=f"{url}/omw-2.0.tar.xz", sha256=sha256),
    )
    verified_omw_source(tmp_path / "omw")
    monkeypatch.setattr(
        download,
        "load_pinned_omw",
        lambda: PinnedDump(url="http://127.0.0.1:1/omw-2.0.tar.xz", sha256=sha256),
    )

    verified_omw_source(tmp_path / "omw")

    assert (
        tmp_path / "omw" / "omw-2.0" / "omw-xx" / "omw-xx.xml"
    ).read_bytes() == content


def test_verified_omw_source_rejects_another_archive(
    served_directory: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    served, url = served_directory
    write_omw_archive(served / "omw-2.0.tar.xz")
    monkeypatch.setattr(
        download,
        "load_pinned_omw",
        lambda: PinnedDump(url=f"{url}/omw-2.0.tar.xz", sha256="0" * 64),
    )

    with pytest.raises(DumpChecksumError):
        verified_omw_source(tmp_path / "omw")

    assert not (tmp_path / "omw" / "omw-2.0").exists()
