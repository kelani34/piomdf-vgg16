from piomdf.detection.model import get_model_name


def test_model_name():
    assert "vgg16" in get_model_name()
