from piomdf.evaluation.metrics import accuracy, binary_metrics


def test_accuracy():
    assert accuracy(1, 1, 0, 0) == 1.0


def test_binary_metrics():
    metrics = binary_metrics([0, 0, 1, 1], [0, 1, 1, 1])

    assert metrics["accuracy"] == 0.75
    assert metrics["precision"] == 0.6666666666666666
    assert metrics["recall"] == 1.0
    assert metrics["f1"] == 0.8
    assert metrics["tp"] == 2.0
    assert metrics["fp"] == 1.0
