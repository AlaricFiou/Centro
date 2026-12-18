"""What the pairing screen shows: the address of the remote, its QR code and the PIN"""

from __future__ import annotations

import socket

import segno
from PySide6.QtCore import Property, QObject


def lan_ip() -> str:
    """Address of this machine on the local network, which the phone can reach"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
            probe.connect(("192.0.2.1", 9))  # nothing is sent: it only picks the right network
            return probe.getsockname()[0]
    except OSError:
        return "127.0.0.1"


class PairingInfo(QObject):
    def __init__(self, pin: str, port: int, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._pin = pin
        self._url = f"http://{lan_ip()}:{port}/"
        qr = segno.make(self._url, error="m")
        self._qr = qr.svg_data_uri(scale=8, border=2, dark="#000000", light="#ffffff")

    @Property(str, constant=True)
    def pin(self) -> str:
        return self._pin

    @Property(str, constant=True)
    def url(self) -> str:
        return self._url

    @Property(str, constant=True)
    def qrCode(self) -> str:
        return self._qr
