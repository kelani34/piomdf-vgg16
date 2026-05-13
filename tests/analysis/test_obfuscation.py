from piomdf.analysis.obfuscation import shannon_entropy


def test_entropy_non_negative(sample_bytes):
    assert shannon_entropy(sample_bytes) >= 0.0
