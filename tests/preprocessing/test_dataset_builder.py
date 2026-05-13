from piomdf.preprocessing.dataset_builder import ensure_split_dirs


def test_ensure_split_dirs(tmp_path):
    ensure_split_dirs(str(tmp_path))
    assert (tmp_path / "train").exists()
    assert (tmp_path / "val").exists()
    assert (tmp_path / "test").exists()
