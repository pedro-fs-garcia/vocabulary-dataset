import zipfile
from pathlib import Path

from vocabulary_dataset.profiles import PROFILES
from vocabulary_dataset.release_archives import write_release_archives


def write_treated_data(treated_data_dir: Path) -> None:
    for tag in PROFILES:
        (treated_data_dir / tag).mkdir(parents=True)
        (treated_data_dir / tag / "lexical-entries.json").write_text(
            f'["{tag}"]\n', encoding="utf-8"
        )
        (treated_data_dir / tag / "frequencies.json").write_text(
            "[]\n", encoding="utf-8"
        )
    (treated_data_dir / "docs").mkdir()
    (treated_data_dir / "docs" / "dataset.md").write_text(
        "# Dataset\n", encoding="utf-8"
    )
    (treated_data_dir / "ATTRIBUTION.md").write_text(
        "# Attribution\n", encoding="utf-8"
    )
    (treated_data_dir / "treatment-report.json").write_text("{}\n", encoding="utf-8")


def test_each_language_has_one_release_archive_named_with_the_release_version(
    tmp_path: Path,
) -> None:
    write_treated_data(tmp_path / "treated_data")

    write_release_archives(tmp_path / "treated_data", tmp_path / "release", "0.1.0")

    assert sorted(path.name for path in (tmp_path / "release").iterdir()) == sorted(
        f"vocabulary-dataset-0.1.0-{tag}.zip" for tag in PROFILES
    )


def test_a_release_archive_holds_the_treated_files_of_its_language_the_attribution_and_the_treatment_report(
    tmp_path: Path,
) -> None:
    write_treated_data(tmp_path / "treated_data")

    write_release_archives(tmp_path / "treated_data", tmp_path / "release", "0.1.0")

    for tag in PROFILES:
        with zipfile.ZipFile(
            tmp_path / "release" / f"vocabulary-dataset-0.1.0-{tag}.zip"
        ) as release_archive:
            assert sorted(release_archive.namelist()) == sorted(
                [
                    "ATTRIBUTION.md",
                    "treatment-report.json",
                    f"{tag}/frequencies.json",
                    f"{tag}/lexical-entries.json",
                ]
            )
            assert release_archive.read(f"{tag}/lexical-entries.json") == (
                f'["{tag}"]\n'.encode()
            )
            assert all(
                member.compress_type == zipfile.ZIP_DEFLATED
                for member in release_archive.infolist()
            )
