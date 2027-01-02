from centro.ui.pairing_info import PairingInfo


def test_pairing_info_exposes_pin_url_and_qr_code() -> None:
    info = PairingInfo("123456", 8765)
    assert info.pin == "123456"
    assert info.url.startswith("http://") and info.url.endswith(":8765/")
    assert info.qrCode.startswith("data:image/svg+xml")
