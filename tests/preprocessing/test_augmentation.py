from PIL import Image
from piomdf.preprocessing.augmentation import horizontal_flip, zoom_center


def test_augmentation_shapes():
    img = Image.new("L", (64, 64), color=128)
    assert horizontal_flip(img).size == (64, 64)
    assert zoom_center(img, 1.2).size == (64, 64)
