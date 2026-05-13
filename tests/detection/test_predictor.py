from piomdf.detection.predictor import image_array_from_binary, predict, scan_binary


def test_predict_shape():
    out = predict("dummy.png")
    assert "label" in out
    assert "score" in out


class FakeModel:
    def predict(self, tensor):
        return [[0.75]]


def test_scan_binary_with_fake_model(tmp_path, monkeypatch):
    sample = tmp_path / "sample.bin"
    sample.write_bytes(bytes(range(256)) * 4)

    monkeypatch.setattr(
        "piomdf.detection.model._keras_components",
        lambda: (
            type(
                "FakeTF",
                (),
                {
                    "keras": type(
                        "FakeKeras",
                        (),
                        {
                            "applications": type(
                                "FakeApplications",
                                (),
                                {
                                    "vgg16": type(
                                        "FakeVGG16",
                                        (),
                                        {"preprocess_input": staticmethod(lambda tensor: tensor)},
                                    )
                                },
                            )
                        },
                    )
                },
            ),
            None,
            None,
            None,
            None,
            None,
            None,
        ),
    )

    result = scan_binary(sample, model=FakeModel())

    assert result["classification"] == "Malicious"
    assert result["confidence"] == 0.75
    assert result["sha256"]
    assert "obfuscation" in result


def test_image_array_from_binary_shape(tmp_path):
    sample = tmp_path / "sample.bin"
    sample.write_bytes(bytes(range(64)))

    image_array = image_array_from_binary(sample)

    assert image_array.shape == (224, 224)
