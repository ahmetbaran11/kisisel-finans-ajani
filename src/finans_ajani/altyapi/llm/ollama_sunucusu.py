"""Ollama sunucusunu gerektiğinde arka planda başlatır.

Zaten çalışan sunucuya DOKUNULMAZ: başkasının başlattığı süreç, programdan
çıkılınca da kapatılmaz. Yalnızca buradan başlatılan durdurulur.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

from finans_ajani.altyapi.llm.ollama_istemcisi import (
    VARSAYILAN_ADRES,
    VARSAYILAN_MODEL,
    OllamaIstemcisi,
)


def _programi_bul() -> str | None:
    # Kurulumdan sonra açık kalmış terminalin PATH'i eskidir.
    kurulum = Path(os.environ.get("LOCALAPPDATA", ""), "Programs", "Ollama",
                   "ollama.exe")
    return shutil.which("ollama") or (
        str(kurulum) if kurulum.is_file() else None)


class OllamaSunucusu:
    def __init__(
        self, adres: str = VARSAYILAN_ADRES, model: str = VARSAYILAN_MODEL,
        bekleme_sn: float = 20.0, programi_bul=_programi_bul,
    ) -> None:
        self._istemci = OllamaIstemcisi(model, adres)
        self._adres = adres
        self._bekleme_sn = bekleme_sn
        self._programi_bul = programi_bul
        self._surec: subprocess.Popen | None = None

    def baslat(self) -> str:
        """Sunucuyu hazır eder; kullanıcıya gösterilecek tek satırı döndürür."""
        if self._istemci.sunucu_ayakta_mi():
            return self._model_durumu("zaten açık")
        program = self._programi_bul()
        if program is None:
            return ("Yapay zekâ kapalı: Ollama kurulu değil (ollama.com). "
                    "Kurallar yine çalışır.")
        ayar = {}
        if sys.platform == "win32":
            # Ayrı grup: Ctrl+C önce web'i kapatsın, Ollama'yı biz kapatalım.
            ayar["creationflags"] = (subprocess.CREATE_NO_WINDOW
                                     | subprocess.CREATE_NEW_PROCESS_GROUP)
        else:
            ayar["start_new_session"] = True
        try:
            self._surec = subprocess.Popen(
                [program, "serve"], stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                env={**os.environ, "OLLAMA_HOST": urlsplit(self._adres).netloc},
                **ayar)
        except OSError as hata:
            return f"Yapay zekâ kapalı: Ollama başlatılamadı ({hata})."
        son = time.monotonic() + self._bekleme_sn
        while time.monotonic() < son and self._surec.poll() is None:
            if self._istemci.sunucu_ayakta_mi():
                return self._model_durumu("arka planda başlatıldı")
            time.sleep(0.2)
        self.durdur()
        return ("Yapay zekâ kapalı: Ollama açılamadı. Kurallar yine çalışır; "
                "`ollama serve` ile elle deneyebilirsiniz.")

    def _model_durumu(self, durum: str) -> str:
        if self._istemci.erisilebilir_mi():
            return f"Yapay zekâ hazır: Ollama {durum}."
        return (f"Ollama {durum}, ama model inmemiş: "
                f"`ollama pull {self._istemci.model_adi}`")

    def durdur(self) -> None:
        surec, self._surec = self._surec, None
        if surec is None or surec.poll() is not None:
            return
        if sys.platform == "win32":
            # Modeli taşıyan alt süreç de kapansın; bellek boşalsın.
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(surec.pid)],
                           stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, check=False)
        else:
            surec.terminate()
        try:
            surec.wait(timeout=10)
        except subprocess.TimeoutExpired:
            surec.kill()
