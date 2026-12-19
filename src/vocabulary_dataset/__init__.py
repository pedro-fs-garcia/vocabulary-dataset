import gc
import json
import os
import shutil
import sys
from pathlib import Path

from vocabulary_dataset import download
from vocabulary_dataset.dump_relations import (
    read_dump_claims,
    treat_dump_synonyms,
    treat_dump_translations,
)
from vocabulary_dataset.frequency import (
    read_lexical_entries,
    treat_frequencies,
)
from vocabulary_dataset.pinned_dump import (
    load_pinned_corpus,
    load_pinned_tatoeba,
)
from vocabulary_dataset.profiles import PROFILES
from vocabulary_dataset.sentences import (
    read_tatoeba_sentences,
    read_tatoeba_translations,
    treat_sentences,
)
from vocabulary_dataset.treated_files import treated_path, write_records
from vocabulary_dataset.treatment import (
    read_lexical_entry_glosses,
    treat_dump,
    treat_omw_synonyms,
    treat_omw_translations,
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DUMP_PATH = PROJECT_ROOT / "dump"
TREATED_DATA_DIR = PROJECT_ROOT / "treated_data"


def write_documentation(treated_data_dir: Path) -> None:
    treated_data_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(
        PROJECT_ROOT / "ATTRIBUTION.md", treated_data_dir / "ATTRIBUTION.md"
    )
    shutil.copytree(
        PROJECT_ROOT / "docs",
        treated_data_dir / "docs",
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("sentence-tagger.md"),
    )


def write_frequencies(report: dict[str, dict[str, int]]) -> None:
    gc.collect()
    processes = max(1, (os.cpu_count() or 1) - 2)
    for tag in PROFILES:
        print(f"{tag} frequencies", file=sys.stderr)
        corpus_directory = DUMP_PATH / "opensubtitles" / tag
        frequencies, words_counted = treat_frequencies(
            tag,
            download.verified_opensubtitles_corpus(tag, corpus_directory),
            load_pinned_corpus(tag),
            lambda tag=tag: read_lexical_entries(
                treated_path(TREATED_DATA_DIR, tag, "lexical-entries")
            ),
            corpus_directory,
            processes,
        )
        write_records(treated_path(TREATED_DATA_DIR, tag, "frequencies"), frequencies)
        report.setdefault(tag, {})["frequencies"] = len(frequencies)
        report[tag]["words_counted"] = words_counted


def write_sentences(report: dict[str, dict[str, int]]) -> None:
    print("Tatoeba export", file=sys.stderr)
    pinned = load_pinned_tatoeba()
    directory = DUMP_PATH / "tatoeba" / pinned.exported
    links_path = download.compressed_source(pinned.links_url, directory)
    sentence_paths = {
        tag: download.compressed_source(language.url, directory)
        for tag, language in pinned.languages.items()
    }
    sentences_by_id_by_language_tag = {
        tag: {sentence.id: sentence for sentence in read_tatoeba_sentences(path)}
        for tag, path in sentence_paths.items()
    }
    language_of_sentence = {
        sentence_id: tag
        for tag, sentences_by_id in sentences_by_id_by_language_tag.items()
        for sentence_id in sentences_by_id
    }
    processes = max(1, (os.cpu_count() or 1) - 2)
    for tag, language in pinned.languages.items():
        if not language.has_sentences:
            continue
        print(f"{tag} sentences", file=sys.stderr)
        linked = read_tatoeba_translations(
            links_path,
            set(sentences_by_id_by_language_tag[tag]),
            {
                sentence_id
                for other, sentences_by_id in sentences_by_id_by_language_tag.items()
                if other != tag
                for sentence_id in sentences_by_id
            },
        )
        translations = {
            sentence_id: [
                (
                    language_of_sentence[translation_id],
                    sentences_by_id_by_language_tag[
                        language_of_sentence[translation_id]
                    ][translation_id],
                )
                for translation_id in translation_ids
            ]
            for sentence_id, translation_ids in linked.items()
        }
        records = treat_sentences(
            tag,
            load_pinned_corpus(tag).model,
            sentence_paths[tag],
            translations,
            lambda tag=tag: read_lexical_entries(
                treated_path(TREATED_DATA_DIR, tag, "lexical-entries")
            ),
            processes,
        )
        write_records(treated_path(TREATED_DATA_DIR, tag, "sentences"), records)
        report.setdefault(tag, {})["sentences"] = len(records)


def main() -> None:
    write_documentation(TREATED_DATA_DIR)
    print("Open Multilingual Wordnet archive", file=sys.stderr)
    download.verified_omw_source(DUMP_PATH / "omw")
    omw_dir = DUMP_PATH / "omw" / "omw-2.0"
    report: dict[str, dict[str, int]] = {}
    lexical_entries_by_language: dict[str, list[dict]] = {}
    dump_paths: dict[str, Path] = {}

    for tag, profile in PROFILES.items():
        print(f"{tag} lexical entries", file=sys.stderr)
        dump_path = download.verified_kaikki_dump(tag, DUMP_PATH / "kaikki" / tag)
        lexical_entries_path = treated_path(TREATED_DATA_DIR, tag, "lexical-entries")
        dump_paths[tag] = dump_path
        report[tag] = treat_dump(profile, dump_path, lexical_entries_path)
        lexical_entries = list(read_lexical_entry_glosses(lexical_entries_path))
        lexical_entries_by_language[tag] = lexical_entries

        print(f"{tag} sense synonyms", file=sys.stderr)
        omw_synonyms = treat_omw_synonyms(
            omw_dir / f"omw-{tag}" / f"omw-{tag}.xml", lexical_entries
        )
        dump_synonyms = treat_dump_synonyms(
            read_dump_claims(profile, dump_path, "synonyms", {tag}),
            {tag: lexical_entries},
        )
        synonyms = list(
            {
                json.dumps(record, sort_keys=True): record
                for record in [*omw_synonyms, *dump_synonyms]
            }.values()
        )
        write_records(treated_path(TREATED_DATA_DIR, tag, "sense-synonyms"), synonyms)
        report[tag]["sense_synonyms"] = len(synonyms)
        report[tag]["sense_synonyms_from_dumps"] = len(dump_synonyms)

    print("sense translations in the Kaikki dumps", file=sys.stderr)
    claims = [
        claim
        for tag, profile in PROFILES.items()
        for claim in read_dump_claims(
            profile, dump_paths[tag], "translations", set(PROFILES) - {tag}
        )
    ]
    dump_translations = treat_dump_translations(claims, lexical_entries_by_language)

    for tag in PROFILES:
        target_tags = sorted(other for other in PROFILES if other > tag)
        if not target_tags:
            continue
        print(f"{tag} sense translations", file=sys.stderr)
        translations = treat_omw_translations(
            omw_dir / f"omw-{tag}" / f"omw-{tag}.xml",
            [omw_dir / f"omw-{other}" / f"omw-{other}.xml" for other in target_tags],
            lexical_entries_by_language,
        )
        from_dumps = [
            record
            for record in dump_translations
            if record["sense_translation"]["sense_a"]["language_tag"] == tag
        ]
        merged = {
            json.dumps(record, sort_keys=True): record
            for record in [*translations, *from_dumps]
        }
        write_records(
            treated_path(TREATED_DATA_DIR, tag, "sense-translations"),
            list(merged.values()),
        )
        report[tag]["sense_translations"] = len(merged)
        report[tag]["sense_translations_from_dumps"] = len(from_dumps)

    lexical_entries_by_language.clear()
    write_frequencies(report)
    write_sentences(report)

    (TREATED_DATA_DIR / "treatment-report.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(report, ensure_ascii=False))
