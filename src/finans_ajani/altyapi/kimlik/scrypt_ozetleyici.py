"""Parola özetleyici — standart kütüphanedeki scrypt.

SHA-256 burada YANLIŞ araç olurdu: hızlıdır ve hız, parola tahmin edene
yarar. scrypt hem işlemci hem bellek harcatır. Parametreler özetin içinde
saklanır; ileride artırılırsa eski kayıtlar doğrulanmaya devam eder.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

_N, _R, _P = 2 ** 14, 8, 5


def _b64(ham: bytes) -> str:
    return base64.b64encode(ham).decode("ascii")


class ScryptOzetleyici:
    def __init__(self, n: int = _N, r: int = _R, p: int = _P) -> None:
        self._n, self._r, self._p = n, r, p

    def ozetle(self, parola: str) -> str:
        tuz = secrets.token_bytes(16)
        ozet = self._hesapla(parola, tuz, self._n, self._r, self._p)
        return f"scrypt${self._n}${self._r}${self._p}${_b64(tuz)}${_b64(ozet)}"

    def dogrula(self, parola: str, ozet: str) -> bool:
        try:
            tur, n, r, p, tuz, beklenen = ozet.split("$")
            if tur != "scrypt":
                return False
            hesaplanan = self._hesapla(
                parola, base64.b64decode(tuz), int(n), int(r), int(p)
            )
            return hmac.compare_digest(hesaplanan, base64.b64decode(beklenen))
        except ValueError:
            return False

    @staticmethod
    def _hesapla(parola: str, tuz: bytes, n: int, r: int, p: int) -> bytes:
        return hashlib.scrypt(
            parola.encode("utf-8", "surrogatepass"), salt=tuz, n=n, r=r, p=p,
            maxmem=64 * 1024 * 1024, dklen=32,
        )
