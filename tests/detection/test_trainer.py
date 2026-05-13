from piomdf.detection.trainer import train
from piomdf.detection.trainer import grouped_metrics, image_paths_and_labels, load_manifest, select_rows


def test_train_returns_metrics():
    out = train()
    assert "loss" in out
    assert "accuracy" in out


def test_manifest_resolves_full_filename_png_paths(tmp_path):
    manifest = tmp_path / "manifest.csv"
    manifest.write_text(
        "split,platform,label,subtype,path\n"
        "train,windows,malicious,malicious_obfuscated,windows/malicious_obfuscated/sample.exe\n"
        "train,windows,malicious,malicious_obfuscated,windows/malicious_obfuscated/sample.dll\n",
        encoding="utf-8",
    )
    images_root = tmp_path / "images"
    sample_dir = images_root / "windows" / "malicious_obfuscated"
    sample_dir.mkdir(parents=True)
    (sample_dir / "sample.exe.png").write_bytes(b"png")
    (sample_dir / "sample.dll.png").write_bytes(b"png")

    rows = load_manifest(manifest)
    paths, labels = image_paths_and_labels(rows, images_root)

    assert paths == [
        str(sample_dir / "sample.exe.png"),
        str(sample_dir / "sample.dll.png"),
    ]
    assert labels == [1, 1]


def test_train_dry_run_counts_dataset(tmp_path):
    manifest = tmp_path / "manifest.csv"
    manifest.write_text(
        "split,platform,label,subtype,path\n"
        "train,android,benign,benign,android/benign/a.apk\n"
        "train,android,malicious,malicious_unpacked,android/malicious_unpacked/b.apk\n"
        "test,android,benign,benign,android/benign/c.apk\n"
        "test,android,malicious,malicious_unpacked,android/malicious_unpacked/d.apk\n",
        encoding="utf-8",
    )
    images_root = tmp_path / "images"
    for relative in (
        "android/benign/a.apk.png",
        "android/malicious_unpacked/b.apk.png",
        "android/benign/c.apk.png",
        "android/malicious_unpacked/d.apk.png",
    ):
        path = images_root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"png")

    out = train(manifest, images_root, dry_run=True, validation_ratio=0)

    assert out["train_samples"] == 2.0
    assert out["test_samples"] == 2.0


def test_train_dry_run_filters_cross_platform_rows(tmp_path):
    manifest = tmp_path / "manifest.csv"
    manifest.write_text(
        "split,platform,label,subtype,path\n"
        "train,windows,benign,benign,windows/benign/a.exe\n"
        "train,windows,malicious,malicious_unpacked,windows/malicious_unpacked/b.exe\n"
        "train,linux,benign,benign,linux/benign/c.elf\n"
        "train,linux,malicious,malicious_unpacked,linux/malicious_unpacked/d.elf\n"
        "test,android,benign,benign,android/benign/e.apk\n"
        "test,android,malicious,malicious_unpacked,android/malicious_unpacked/f.apk\n",
        encoding="utf-8",
    )
    images_root = tmp_path / "images"
    for relative in (
        "windows/benign/a.exe.png",
        "windows/malicious_unpacked/b.exe.png",
        "linux/benign/c.elf.png",
        "linux/malicious_unpacked/d.elf.png",
        "android/benign/e.apk.png",
        "android/malicious_unpacked/f.apk.png",
    ):
        path = images_root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"png")

    out = train(
        manifest,
        images_root,
        dry_run=True,
        validation_ratio=0,
        train_platforms="windows,linux",
        test_platforms="android",
    )

    assert out["selected_train_rows"] == 4.0
    assert out["selected_test_rows"] == 2.0
    assert out["train_samples"] == 4.0
    assert out["test_samples"] == 2.0


def test_select_rows_filters_platforms(tmp_path):
    manifest = tmp_path / "manifest.csv"
    manifest.write_text(
        "split,platform,label,subtype,path\n"
        "train,windows,benign,benign,windows/benign/a.exe\n"
        "train,linux,benign,benign,linux/benign/b.elf\n"
        "test,android,benign,benign,android/benign/c.apk\n",
        encoding="utf-8",
    )

    rows = load_manifest(manifest)

    selected = select_rows(rows, "train", "windows")
    assert len(selected) == 1
    assert selected[0].platform == "windows"


def test_grouped_metrics_includes_platforms(tmp_path):
    manifest = tmp_path / "manifest.csv"
    manifest.write_text(
        "split,platform,label,subtype,path\n"
        "test,windows,benign,benign,windows/benign/a.exe\n"
        "test,windows,malicious,malicious_unpacked,windows/malicious_unpacked/b.exe\n"
        "test,linux,benign,benign,linux/benign/c.elf\n"
        "test,linux,malicious,malicious_unpacked,linux/malicious_unpacked/d.elf\n",
        encoding="utf-8",
    )

    rows = load_manifest(manifest)
    metrics = grouped_metrics(rows, [0, 1, 1, 1])

    assert metrics["overall"]["accuracy"] == 0.75
    assert metrics["platform:windows"]["accuracy"] == 1.0
    assert metrics["platform:linux"]["accuracy"] == 0.5
