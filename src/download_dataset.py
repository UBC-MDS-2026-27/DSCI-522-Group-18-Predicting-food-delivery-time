"""Download a Kaggle dataset and copy its required CSV files to a target directory."""

from collections.abc import Callable, Sequence
from pathlib import Path
import shutil

import kagglehub

DEFAULT_FILENAMES = ("train.csv", "test.csv")


def download_dataset(
    dataset: str,
    output_dir: str | Path,
    filenames: Sequence[str] = DEFAULT_FILENAMES,
    downloader: Callable[[str], str | Path] = kagglehub.dataset_download,
) -> list[Path]:
    """Download a Kaggle dataset and copy its expected files into ``output_dir``.

    Creates ``output_dir`` if it does not already exist and skips copying any
    file whose downloaded path and destination resolve to the same location.

    Args:
        dataset: Non-empty Kaggle dataset handle (optionally with a version),
            for example ``"gauravmalik26/food-delivery-dataset/versions/1"``.
        output_dir: Destination directory where the dataset files will be
            copied.
        filenames: Non-empty sequence of file names expected inside the
            downloaded dataset directory. Defaults to
            ``("train.csv", "test.csv")``.
        downloader: Callable that takes ``dataset`` and returns the local
            directory path where the files were downloaded. Defaults to
            ``kagglehub.dataset_download``.

    Returns:
        List of destination ``Path`` objects in the same order as
        ``filenames``.

    Raises:
        TypeError: ``dataset`` is not a string, ``output_dir`` is not a string
            or ``Path``, ``filenames`` is not a sequence of strings, or
            ``downloader`` is not callable.
        ValueError: ``dataset`` is blank or ``filenames`` is empty / contains a
            blank file name.
        FileNotFoundError: The downloaded directory does not exist or any
            requested file is missing from it.
    """
    if not isinstance(dataset, str):
        raise TypeError("dataset must be a string.")
    if not dataset.strip():
        raise ValueError("dataset must be a non-empty string.")
    if not isinstance(output_dir, (str, Path)):
        raise TypeError("output_dir must be a string or pathlib.Path.")
    if isinstance(filenames, (str, bytes)) or not isinstance(filenames, Sequence):
        raise TypeError("filenames must be a sequence of file names.")
    if len(filenames) == 0 or any(
        not isinstance(name, str) or not name.strip() for name in filenames
    ):
        raise ValueError("filenames must be a non-empty sequence of file names.")
    if not callable(downloader):
        raise TypeError("downloader must be callable.")

    source_path = Path(downloader(dataset.strip()))
    output_path = Path(output_dir)

    if not source_path.exists() or not source_path.is_dir():
        raise FileNotFoundError(f"Downloaded directory does not exist: {source_path}")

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
