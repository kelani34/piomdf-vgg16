"""Shared pytest fixtures."""

import pytest


@pytest.fixture
def sample_bytes() -> bytes:
    return bytes(range(256))
