"""Unit tests for src.download_dataset."""

import pytest

from src.download_dataset import download_dataset


# Normal cases
def test_download_dataset_copies_default_csvs(tmp_path):
    """Default train.csv and test.csv are copied from the downloaded directory."""
    cache_dir = tmp_path / "cache"
    output_dir = tmp_path / "raw"
    cache_dir.mkdir()
    (cache_dir / "train.csv").write_text("ID,target\n1,25\n", encoding="utf-8")
    (cache_dir / "test.csv").write_text("ID\n2\n", encoding="utf-8")

    requested: list[str] = []

    def fake_downloader(handle: str) -> str:
        requested.append(handle)
        return str(cache_dir)

    destinations = download_dataset(
        "owner/dataset/versions/1", output_dir, downloader=fake_downloader
    )

    assert requested == ["owner/dataset/versions/1"]
    assert destinations == [output_dir / "train.csv", output_dir / "test.csv"]
    assert (output_dir / "train.csv").read_text(encoding="utf-8") == "ID,target\n1,25\n"
    assert (output_dir / "test.csv").read_text(encoding="utf-8") == "ID\n2\n"


def test_download_dataset_custom_filenames_and_nested_output(tmp_path):
    """Custom filenames are copied and nested output directories are created."""
    cache_dir = tmp_path / "cache"
    output_dir = tmp_path / "nested" / "raw" / "v1"
    cache_dir.mkdir()
    (cache_dir / "sample.csv").write_text("a,b\n1,2\n", encoding="utf-8")

    destinations = download_dataset(
        " owner/sample ",
        str(output_dir),
        filenames=("sample.csv",),
        downloader=lambda handle: cache_dir,
    )

    assert destinations == [output_dir / "sample.csv"]
    assert destinations[0].read_text(encoding="utf-8") == "a,b\n1,2\n"


# Edge case
def test_download_dataset_same_source_and_output_dir(tmp_path):
    """When download directory equals output_dir, files remain intact without error."""
    (tmp_path / "train.csv").write_text("ID\n1\n", encoding="utf-8")
    (tmp_path / "test.csv").write_text("ID\n2\n", encoding="utf-8")

    destinations = download_dataset(
        "owner/dataset", tmp_path, downloader=lambda _: tmp_path
    )

    assert destinations == [tmp_path / "train.csv", tmp_path / "test.csv"]
    assert (tmp_path / "train.csv").read_text(encoding="utf-8") == "ID\n1\n"
    assert (tmp_path / "test.csv").read_text(encoding="utf-8") == "ID\n2\n"


# Error cases
def test_download_dataset_missing_download_dir_raises_file_not_found(tmp_path):
    """A non-existent directory returned by the downloader raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError, match="Downloaded directory"):
        download_dataset(
            "owner/dataset",
            tmp_path / "out",
            downloader=lambda _: tmp_path / "missing_dir",
        )


def test_download_dataset_missing_expected_file_raises_file_not_found(tmp_path):
    """A missing expected file in the downloaded directory raises FileNotFoundError."""
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    (cache_dir / "train.csv").write_text("ID\n1\n", encoding="utf-8")

    with pytest.raises(FileNotFoundError, match="Expected dataset file"):
        download_dataset(
            "owner/dataset", tmp_path / "out", downloader=lambda _: cache_dir
        )


def test_download_dataset_invalid_arguments_raise_errors(tmp_path):
    """Invalid dataset handle, paths, filenames, or downloader raise Type/ValueError."""
    with pytest.raises(TypeError, match="dataset"):
        download_dataset(123, tmp_path)

    with pytest.raises(ValueError, match="non-empty"):
        download_dataset("   ", tmp_path)

    with pytest.raises(TypeError, match="output_dir"):
        download_dataset("owner/dataset", 123)

    with pytest.raises(TypeError, match="filenames"):
        download_dataset("owner/dataset", tmp_path, filenames="train.csv")

    with pytest.raises(ValueError, match="non-empty"):
        download_dataset("owner/dataset", tmp_path, filenames=())

    with pytest.raises(TypeError, match="callable"):
        download_dataset("owner/dataset", tmp_path, downloader="not-callable")
