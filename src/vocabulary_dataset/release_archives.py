import zipfile
from importlib import metadata
from pathlib import Path

from vocabulary_dataset import PROJECT_ROOT, TREATED_DATA_DIR
from vocabulary_dataset.profiles import PROFILES


def write_release_archives(
    treated_data_dir: Path, release_dir: Path, release_version: str
) -> None:
    release_dir.mkdir(parents=True, exist_ok=True)
    for tag in PROFILES:
        release_archive_path = (
            release_dir / f"vocabulary-dataset-{release_version}-{tag}.zip"
        )
        treated_file_paths = [
            treated_data_dir / "ATTRIBUTION.md",
            treated_data_dir / "treatment-report.json",
            *sorted((treated_data_dir / tag).iterdir()),
        ]
        with zipfile.ZipFile(
            release_archive_path, "w", zipfile.ZIP_DEFLATED
        ) as release_archive:
            for treated_file_path in treated_file_paths:
                release_archive.write(
                    treated_file_path,
                    treated_file_path.relative_to(treated_data_dir).as_posix(),
                )


def main() -> None:
    write_release_archives(
        TREATED_DATA_DIR,
        PROJECT_ROOT / "release",
        metadata.version("vocabulary-dataset"),
    )
