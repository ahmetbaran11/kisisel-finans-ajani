"""Arka plan kuyruğu ve canlı yayın — arayüzü "reaktif" yapan sunucu yarısı.

Tarayıcı "bitti mi?" diye SORMAZ; sunucu bitince söyler (Observer,
Server-Sent Events üzerinden). Klasör izleyicinin dosya geldi olayıyla
aynı fikir, bu kez dinleyici tarayıcıdır.

Belgeler TEK işçide sırayla işlenir: aynı kullanıcının iki ekstresi aynı
anda yazılırsa idempotentlik sayımı yarışa girer.
"""
from __future__ import annotations

import queue
import threading
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime


SON_ASAMALAR = frozenset({"BITTI", "HATA", "MODEL_YOK"})


class Yayin:
    def __init__(self) -> None:
        self._kilit = threading.Lock()
        self._aboneler: dict[str, list[queue.Queue]] = defaultdict(list)

    def abone_ol(self, kimlik: str) -> queue.Queue:
        kuyruk: queue.Queue = queue.Queue(maxsize=100)
        with self._kilit:
            self._aboneler[kimlik].append(kuyruk)
        return kuyruk

    def ayril(self, kimlik: str, kuyruk: queue.Queue) -> None:
        with self._kilit:
            if kuyruk in self._aboneler[kimlik]:
                self._aboneler[kimlik].remove(kuyruk)
            if not self._aboneler[kimlik]:
                del self._aboneler[kimlik]

    def yayinla(self, kimlik: str, olay: dict) -> None:
        """Yalnızca O kullanıcının sekmelerine gider."""
        with self._kilit:
            hedefler = list(self._aboneler.get(kimlik, ()))
        for kuyruk in hedefler:
            try:
                kuyruk.put_nowait(olay)
            except queue.Full:
                pass   # okumayan sekme diğerlerini bekletmesin


class Ilerlemeler:
    """Süren analizlerin son durumu.

    Yayın yalnızca o an bağlı sekmelere ulaşır. Sayfayı yenileyen kullanıcı
    kaldığı yüzdeyi görsün diye son durum burada da tutulur.
    """

    def __init__(self, yayin: Yayin) -> None:
        self._yayin = yayin
        self._kilit = threading.Lock()
        self._suren: dict[str, dict[str, dict]] = defaultdict(dict)

    def bildir(self, kimlik: str, no: str, asama: str, **alanlar) -> None:
        with self._kilit:
            onceki = self._suren[kimlik].pop(no, {})
            olay = {**onceki, **alanlar, "id": no, "asama": asama}
            if asama not in SON_ASAMALAR:
                self._suren[kimlik][no] = olay
        self._yayin.yayinla(kimlik, {"tur": "ilerleme", **olay})

    def surenler(self, kimlik: str) -> list[dict]:
        with self._kilit:
            return list(self._suren.get(kimlik, {}).values())


@dataclass
class Is:
    kimlik: str
    ad: str
    zaman: datetime
    calistir: Callable[[], dict]
    no: int = 0
    duyur: bool = True          # bitince "bitti" olayı yayınlansın mı


@dataclass
class IsKuyrugu:
    yayin: Yayin
    _kuyruk: queue.Queue = field(default_factory=queue.Queue)
    _bekleyen: dict[int, Is] = field(default_factory=dict)
    _kilit: threading.Lock = field(default_factory=threading.Lock)
    _sayac: int = 0

    def __post_init__(self) -> None:
        threading.Thread(target=self._dongu, daemon=True).start()

    def ekle(self, is_: Is) -> int:
        with self._kilit:
            self._sayac += 1
            is_.no = self._sayac
            self._bekleyen[is_.no] = is_
        self._kuyruk.put(is_)
        if is_.duyur:
            self.yayin.yayinla(is_.kimlik, {"tur": "basladi", "ad": is_.ad})
        return is_.no

    def bekleyenler(self, kimlik: str) -> list[Is]:
        with self._kilit:
            return [i for i in self._bekleyen.values() if i.kimlik == kimlik]

    def bitmesini_bekle(self) -> None:
        self._kuyruk.join()

    def _dongu(self) -> None:
        while True:
            is_ = self._kuyruk.get()
            try:
                sonuc = is_.calistir()
            except Exception as hata:  # işçi ölürse kuyruk sonsuza dek durur
                print(f"[!] {is_.ad}: {type(hata).__name__}: {hata}")
                sonuc = {"durum": "HATA",
                         "mesaj": "Beklenmeyen bir hata oluştu."}
            with self._kilit:
                self._bekleyen.pop(is_.no, None)
            if is_.duyur:
                self.yayin.yayinla(
                    is_.kimlik, {"tur": "bitti", "ad": is_.ad, **sonuc}
                )
            self._kuyruk.task_done()
