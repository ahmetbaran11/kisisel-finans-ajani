"""`python web.py` GERÇEKTEN açılıyor mu? Diğer testler sunucuyu atlar."""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

KOK = Path(__file__).resolve().parents[2]


def test_web_py_acilir_ve_sayfayi_sunar(tmp_path):
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        kapi = s.getsockname()[1]
    surec = subprocess.Popen(
        [sys.executable, str(KOK / "web.py"), "--tarayici-acma", "--ollama-acma",
         "--kapi", str(kapi), "--veri", str(tmp_path)],
        cwd=tmp_path, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    try:
        for _ in range(100):
            if surec.poll() is not None:
                raise AssertionError(surec.stdout.read().decode("utf-8"))
            try:
                with urlopen(f"http://127.0.0.1:{kapi}/", timeout=2) as c:
                    assert c.status == 200
                    assert b"<html" in c.read()
                return
            except OSError:
                time.sleep(0.1)
        raise AssertionError("sunucu 10 saniyede açılmadı")
    finally:
        surec.kill()
        surec.communicate()
