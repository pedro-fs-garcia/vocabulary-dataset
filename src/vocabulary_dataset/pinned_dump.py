import hashlib
import tomllib
from dataclasses import dataclass
from pathlib import Path

PINNED_DUMP_PATH = Path(__file__).resolve().parents[2] / "pinned-dump.toml"


class DumpChecksumError(Exception):
    pass


@dataclass(frozen=True)
class PinnedDump:
    url: str
    sha256: str


@dataclass(frozen=True)
class PinnedCorpus:
    url: str
    sha256: str
    sample_every: int
    model: str


@dataclass(frozen=True)
class TatoebaLanguage:
    code: str
    url: str
    has_sentences: bool


@dataclass(frozen=True)
class PinnedTatoeba:
    exported: str
    links_url: str
    languages: dict[str, TatoebaLanguage]


def load_pinned_tatoeba() -> PinnedTatoeba:
    with PINNED_DUMP_PATH.open("rb") as file:
        tatoeba = tomllib.load(file)["tatoeba"]
    return PinnedTatoeba(
        exported=tatoeba["exported"],
        links_url=tatoeba["links_url"],
        languages={
            tag: TatoebaLanguage(
                code=pin["code"], url=pin["url"], has_sentences=pin["has_sentences"]
            )
            for tag, pin in tatoeba.items()
            if isinstance(pin, dict)
        },
    )


def load_pinned_corpus(language_tag: str) -> PinnedCorpus:
    with PINNED_DUMP_PATH.open("rb") as file:
        pinned = tomllib.load(file)
    corpus_pin = pinned["opensubtitles"][language_tag]
    return PinnedCorpus(
        url=corpus_pin["url"],
        sha256=corpus_pin["sha256"],
        sample_every=corpus_pin["sample_every"],
        model=corpus_pin["model"],
    )


def load_pinned_dump(language_tag: str) -> PinnedDump:
    with PINNED_DUMP_PATH.open("rb") as file:
        pinned = tomllib.load(file)
    language_pin = pinned[language_tag]
    return PinnedDump(url=language_pin["url"], sha256=language_pin["sha256"])


def load_pinned_omw() -> PinnedDump:
    with PINNED_DUMP_PATH.open("rb") as file:
        omw_pin = tomllib.load(file)["omw"]
    return PinnedDump(url=omw_pin["url"], sha256=omw_pin["sha256"])


def verify_dump(dump_path: Path, sha256: str) -> None:
    digest = hashlib.sha256()
    with dump_path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    if digest.hexdigest() != sha256:
        raise DumpChecksumError(f"{dump_path} does not match the pinned dump")
