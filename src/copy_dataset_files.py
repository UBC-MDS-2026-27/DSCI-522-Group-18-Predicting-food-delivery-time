"""Copy required dataset files from a source directory into a target directory."""

from collections.abc import Sequence
from pathlib import Path
import shutil

DEFAULT_FILENAMES = ("train.csv", "test.csv")


def copy_dataset_files(
    source_dir: str | Path,
    output_dir: str | Path,
    filenames: Sequence[str] = DEFAULT_FILENAMES,
) -> list[Path]:
    """Copy expected dataset files from ``source_dir`` to ``output_dir``.

    Creates ``output_dir`` if it does not already exist and skips copying any
    file whose source and destination resolve to the same path.

    Args:
        source_dir: Directory containing the downloaded dataset files.
        output_dir: Destination directory where files will be copied.
        filenames: Non-empty sequence of file names to copy from
            ``source_dir``. Defaults to ``("train.csv", "test.csv")``.

    Returns:
        List of destination ``Path`` objects in the same order as
        ``filenames``.

    Raises:
        TypeError: ``source_dir`` or ``output_dir`` is not a path or string, or
            ``filenames`` is a string/bytes instead of a sequence of names.
        ValueError: ``filenames`` is empty or contains an empty file name.
        FileNotFoundError: ``source_dir`` does not exist (or is not a
            directory) or any requested file is missing from ``source_dir``.
    """
    if not isinstance(source_dir, (str, Path)):
        raise TypeError("source_dir must be a string or pathlib.Path.")
    if not isinstance(output_dir, (str, Path)):
        raise TypeError("output_dir must be a string or pathlib.Path.")
    if isinstance(filenames, (str, bytes)) or not isinstance(filenames, Sequence):
        raise TypeError("filenames must be a sequence of file names.")
    if len(filenames) == 0 or any(
        not isinstance(name, str) or not name.strip() for name in filenames
    ):
        raise ValueError("filenames must be a non-empty sequence of file names.")

    source_path = Path(source_dir)
    output_path = Path(output_dir)

    if not source_path.exists() or not source_path.is_dir():
        raise FileNotFoundError(f"Source directory does not exist: {source_path}")

    for filename in filenames:
        source_file = source_path / filename
        if not source_file.is_file():
            raise FileNotFoundError(f"Expected dataset file not found: {source_file}")

    output_path.mkdir(parents=True, exist_ok=True)
    destinations: list[Path] = []
    for filename in filenames:
        source_file = source_path / filename
        destination = output_path / filename
        if source_file.resolve() != destination.resolve():
            shutil.copy2(source_file, destination)
        destinations.append(destination)

    return destinations
