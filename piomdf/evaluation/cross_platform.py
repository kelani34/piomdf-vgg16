"""Cross-platform evaluation protocol helpers."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CrossPlatformProtocol:
    slug: str
    label: str
    train_platforms: tuple[str, ...]
    test_platforms: tuple[str, ...]


PROTOCOLS: tuple[CrossPlatformProtocol, ...] = (
    CrossPlatformProtocol(
        slug="pe_to_elf",
        label="PE -> ELF",
        train_platforms=("windows",),
        test_platforms=("linux",),
    ),
    CrossPlatformProtocol(
        slug="pe_to_apk",
        label="PE -> APK",
        train_platforms=("windows",),
        test_platforms=("android",),
    ),
    CrossPlatformProtocol(
        slug="pe_elf_to_apk",
        label="PE + ELF -> APK",
        train_platforms=("windows", "linux"),
        test_platforms=("android",),
    ),
)

PROTOCOL_LABELS = {protocol.slug: protocol.label for protocol in PROTOCOLS}


def protocol_name(source_platform: str, target_platform: str) -> str:
    return f"{source_platform}_to_{target_platform}"


def protocol_slug(source_platforms: str | tuple[str, ...], target_platform: str) -> str:
    """Return the repository output-directory slug for a transfer protocol."""
    if isinstance(source_platforms, str):
        sources = (source_platforms,)
    else:
        sources = source_platforms
    source_part = "_".join(platform.strip().lower() for platform in sources if platform.strip())
    return f"{source_part}_to_{target_platform.strip().lower()}"


def protocol_label(slug: str) -> str:
    """Return a display label for a protocol slug."""
    return PROTOCOL_LABELS.get(slug, slug)
