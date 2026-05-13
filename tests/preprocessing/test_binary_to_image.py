from piomdf.preprocessing import binary_to_image


def test_binary_to_image_basic(tmp_path, sample_bytes):
    f = tmp_path / "sample.bin"
    f.write_bytes(sample_bytes)
    img = binary_to_image.binary_to_image(str(f))
    assert img.mode == "L"
    assert img.size[0] > 0
    assert img.size[1] > 0
