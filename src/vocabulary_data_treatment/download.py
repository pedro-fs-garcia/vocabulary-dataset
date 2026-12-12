import gzip
import shutil
import tarfile
from pathlib import Path

import requests

from vocabulary_data_treatment.pinned_dump import (
    load_pinned_corpus,
    load_pinned_dump,
    verify_dump,
)


def _download(url: str, path: Path) -> None:
    response = requests.get(url, stream=True, timeout=(10, 60))
    response.raise_for_status()
    partial_path = path.with_name(path.name + ".part")
    try:
        with partial_path.open("wb") as file:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    file.write(chunk)
        partial_path.replace(path)
    except Exception:
        partial_path.unlink(missing_ok=True)
        raise
    finally:
        response.close()


def kaikki_source(url: str, destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    name = url.split("/")[-1]
    file_path = destination / name.removesuffix(".gz")

    if file_path.exists():
        return file_path

    if not name.endswith(".gz"):
        _download(url, file_path)
        return file_path

    compressed_file_path = destination / name
    if not compressed_file_path.exists():
        _download(url, compressed_file_path)

    try:
        with gzip.open(compressed_file_path, "rb") as source, file_path.open("wb") as file:
            shutil.copyfileobj(source, file, length=1024 * 1024)
    except Exception:
        file_path.unlink(missing_ok=True)
        raise
    finally:
        compressed_file_path.unlink(missing_ok=True)

    return file_path


def verified_kaikki_dump(language_tag: str, destination: Path) -> Path:
    pinned_dump = load_pinned_dump(language_tag)
    dump_path = kaikki_source(pinned_dump.url, destination)
    verify_dump(dump_path, pinned_dump.sha256)
    return dump_path


def compressed_source(url: str, destination: Path) -> Path:
    destination.mkdir(parents=True, exist_ok=True)
    corpus_path = destination / url.split("/")[-1]
    if not corpus_path.exists():
        _download(url, corpus_path)
    return corpus_path


def verified_opensubtitles_corpus(language_tag: str, destination: Path) -> Path:
    pinned_corpus = load_pinned_corpus(language_tag)
    corpus_path = compressed_source(pinned_corpus.url, destination)
    verify_dump(corpus_path, pinned_corpus.sha256)
    return corpus_path


def omw_source(destination: Path):
    url = "https://github.com/omwn/omw-data/releases/download/v2.0/omw-2.0.tar.xz"

    destination = Path(destination)
    destination.mkdir(parents=True, exist_ok=True)

    compressed = destination / url.split("/")[-1]

    if not compressed.exists():
        response = requests.get(url, stream=True, timeout=(10, 60))
        response.raise_for_status()

        try:
            with compressed.open("wb") as f:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if chunk:
                        f.write(chunk)
        except Exception:
            compressed.unlink(missing_ok=True)
            raise
        finally:
            response.close()

    try:
        with tarfile.open(compressed, mode="r:xz") as archive:
            archive.extractall(destination, filter="data")
    finally:
        compressed.unlink(missing_ok=True)
