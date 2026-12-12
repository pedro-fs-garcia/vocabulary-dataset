import gzip
import hashlib
import http.server
import io
import tarfile
import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
import requests

from vocabulary_dataset import download
from vocabulary_dataset.download import (
    compressed_source,
    kaikki_source,
    verified_kaikki_dump,
    verified_omw_source,
    verified_opensubtitles_corpus,
)
from vocabulary_dataset.pinned_dump import DumpChecksumError, PinnedCorpus, PinnedDump


class ShortBodyHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(200)
        self.send_header("Content-Length", "100")
        self.end_headers()
        self.wfile.write(b"0123456789")


@pytest.fixture
def short_body_url() -> Iterator[str]:
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), ShortBodyHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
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


def test_verified_kaikki_dump_returns_the_pinned_dump(
    served_directory: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    served, url = served_directory
    (served / "xx-extract.jsonl.gz").write_bytes(gzip.compress(b'{"word": "a"}\n'))
    sha256 = hashlib.sha256(b'{"word": "a"}\n').hexdigest()
    pinned_dump_by_language_tag = {
        "xx": PinnedDump(url=f"{url}/xx-extract.jsonl.gz", sha256=sha256)
    }
    monkeypatch.setattr(
        download, "load_pinned_dump", pinned_dump_by_language_tag.__getitem__
    )

    path = verified_kaikki_dump("xx", tmp_path / "xx")

    assert path.read_bytes() == b'{"word": "a"}\n'


def test_verified_kaikki_dump_rejects_another_dump(
    served_directory: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    served, url = served_directory
    (served / "xx-extract.jsonl.gz").write_bytes(gzip.compress(b'{"word": "a"}\n'))
    pinned_dump_by_language_tag = {
        "xx": PinnedDump(url=f"{url}/xx-extract.jsonl.gz", sha256="0" * 64)
    }
    monkeypatch.setattr(
        download, "load_pinned_dump", pinned_dump_by_language_tag.__getitem__
    )

    with pytest.raises(DumpChecksumError):
        verified_kaikki_dump("xx", tmp_path / "xx")


def test_verified_opensubtitles_corpus_returns_the_pinned_corpus(
    served_directory: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    served, url = served_directory
    (served / "xx.txt.gz").write_bytes(gzip.compress(b"hola\n"))
    sha256 = hashlib.sha256((served / "xx.txt.gz").read_bytes()).hexdigest()
    pinned_corpus_by_language_tag = {
        "xx": PinnedCorpus(
            url=f"{url}/xx.txt.gz", sha256=sha256, sample_every=1, model="xx_model"
        )
    }
    monkeypatch.setattr(
        download, "load_pinned_corpus", pinned_corpus_by_language_tag.__getitem__
    )

    path = verified_opensubtitles_corpus("xx", tmp_path / "xx")

    assert gzip.decompress(path.read_bytes()) == b"hola\n"


def test_verified_opensubtitles_corpus_rejects_another_corpus(
    served_directory: tuple[Path, str], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    served, url = served_directory
    (served / "xx.txt.gz").write_bytes(gzip.compress(b"hola\n"))
    pinned_corpus_by_language_tag = {
        "xx": PinnedCorpus(
            url=f"{url}/xx.txt.gz", sha256="0" * 64, sample_every=1, model="xx_model"
        )
    }
    monkeypatch.setattr(
        download, "load_pinned_corpus", pinned_corpus_by_language_tag.__getitem__
    )

    with pytest.raises(DumpChecksumError):
        verified_opensubtitles_corpus("xx", tmp_path / "xx")


def test_an_interrupted_download_leaves_no_file(
    short_body_url: str, tmp_path: Path
) -> None:
    with pytest.raises(requests.exceptions.RequestException):
        compressed_source(f"{short_body_url}/xx.txt.gz", tmp_path / "xx")

    assert list((tmp_path / "xx").iterdir()) == []


def test_kaikki_source_leaves_no_file_when_the_dump_is_not_gzip(
    served_directory: tuple[Path, str], tmp_path: Path
) -> None:
    served, url = served_directory
    (served / "xx-extract.jsonl.gz").write_bytes(b'{"word": "a"}\n')

    with pytest.raises(gzip.BadGzipFile):
        kaikki_source(f"{url}/xx-extract.jsonl.gz", tmp_path / "xx")

    assert list((tmp_path / "xx").iterdir()) == []
