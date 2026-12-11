"""Unit tests for src.copy_dataset_files."""

import pytest

from src.copy_dataset_files import copy_dataset_files


# Normal cases
def test_copy_dataset_files_copies_default_csvs(tmp_path):
    """Default train.csv and test.csv are copied to output_dir with identical bytes."""
    source_dir = tmp_path / "cache"
    output_dir = tmp_path / "raw"
    source_dir.mkdir()
    (source_dir / "train.csv").write_text("ID,target\n1,25\n", encoding="utf-8")
    (source_dir / "test.csv").write_text("ID\n2\n", encoding="utf-8")

    destinations = copy_dataset_files(source_dir, output_dir)

    assert destinations == [output_dir / "train.csv", output_dir / "test.csv"]
    assert (output_dir / "train.csv").read_text(encoding="utf-8") == "ID,target\n1,25\n"
    assert (output_dir / "test.csv").read_text(encoding="utf-8") == "ID\n2\n"


def test_copy_dataset_files_custom_filenames_and_nested_output(tmp_path):
    """Custom filenames are copied and nested output directories are created."""
    source_dir = tmp_path / "src_data"
    output_dir = tmp_path / "nested" / "raw" / "v1"
    source_dir.mkdir()
    (source_dir / "sample.csv").write_text("a,b\n1,2\n", encoding="utf-8")

    destinations = copy_dataset_files(
        str(source_dir), str(output_dir), filenames=("sample.csv",)
    )

    assert destinations == [output_dir / "sample.csv"]
    assert destinations[0].read_text(encoding="utf-8") == "a,b\n1,2\n"


# Edge case
def test_copy_dataset_files_same_source_and_output_dir(tmp_path):
    """Copying when source_dir and output_dir are identical preserves files cleanly."""
    (tmp_path / "train.csv").write_text("ID\n1\n", encoding="utf-8")
    (tmp_path / "test.csv").write_text("ID\n2\n", encoding="utf-8")

    destinations = copy_dataset_files(tmp_path, tmp_path)

    assert destinations == [tmp_path / "train.csv", tmp_path / "test.csv"]
    assert (tmp_path / "train.csv").read_text(encoding="utf-8") == "ID\n1\n"
    assert (tmp_path / "test.csv").read_text(encoding="utf-8") == "ID\n2\n"


# Error cases
def test_copy_dataset_files_missing_source_dir_raises_file_not_found(tmp_path):
    """A non-existent source directory raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError, match="Source directory"):
        copy_dataset_files(tmp_path / "missing_dir", tmp_path / "out")


def test_copy_dataset_files_missing_expected_file_raises_file_not_found(tmp_path):
    """A missing file in source_dir raises FileNotFoundError before copying."""
    source_dir = tmp_path / "cache"
    source_dir.mkdir()
    (source_dir / "train.csv").write_text("ID\n1\n", encoding="utf-8")

    with pytest.raises(FileNotFoundError, match="Expected dataset file"):
        copy_dataset_files(source_dir, tmp_path / "out")


def test_copy_dataset_files_invalid_arguments_raise_errors(tmp_path):
    """Invalid directory types or empty/string filenames raise TypeError/ValueError."""
    with pytest.raises(TypeError, match="source_dir"):
        copy_dataset_files(123, tmp_path)

    with pytest.raises(TypeError, match="filenames"):
        copy_dataset_files(tmp_path, tmp_path / "out", filenames="train.csv")

    with pytest.raises(ValueError, match="non-empty"):
        copy_dataset_files(tmp_path, tmp_path / "out", filenames=())
