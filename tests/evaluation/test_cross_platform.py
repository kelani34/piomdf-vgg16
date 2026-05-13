from piomdf.evaluation.cross_platform import PROTOCOL_LABELS, PROTOCOLS, protocol_label, protocol_name, protocol_slug


def test_protocol_name():
    assert protocol_name("PE", "ELF") == "PE_to_ELF"


def test_protocol_config_contains_validated_experiments():
    assert protocol_slug(("pe", "elf"), "apk") == "pe_elf_to_apk"
    assert protocol_label("pe_to_elf") == "PE -> ELF"
    assert PROTOCOL_LABELS["pe_to_apk"] == "PE -> APK"
    assert [protocol.slug for protocol in PROTOCOLS] == ["pe_to_elf", "pe_to_apk", "pe_elf_to_apk"]
