"""Rapor yazarı portu — raporu bir dosya biçimine çeviren sözleşme.

Neden port. Sunum katmanı (CLI) rapor satırlarını ÜRETİR ama onları
PDF'e çevirmeyi BİLMEZ. `arayuz` katmanının `altyapi`'yı doğrudan import
etmesi bağımlılık kuralını çiğner ve `tests/mimari` bunu yakalar — nitekim
bu port, o testin bir ihlali yakalaması üzerine eklendi. CLI artık somut
PDF kodunu değil, bu sözleşmeyi tanır; gerçeklemeyi bileşim kökü takar.

Sözleşme kısa:
  Y1  `yaz` bir SORGUDUR: dosyaya yazmaz, diske dokunmaz, yalnızca
      baytları döndürür. Dosyayı nereye koyacağına çağıran karar verir.
  Y2  Satır listesi boş olabilir; gerçekleme çökmez, geçerli bir belge
      döndürür.
  Y3  Satırlar OLDUĞU GİBİ yazılır. Rapor sütunlarını boşlukla hizalar;
      gerçekleme satırları sarmaz, kırpmaz, yeniden biçimlemez.
"""

from __future__ import annotations

from typing import Protocol


class RaporYazari(Protocol):
    """Rapor satırlarını bir belge biçimine çevirir."""

    def yaz(self, satirlar: list[str], baslik: str = "") -> bytes:
        """Satırları belgeye çevirir ve baytlarını döndürür."""
        ...

    @property
    def uzanti(self) -> str:
        """Bu yazarın ürettiği dosya uzantısı, nokta dahil (ör. '.pdf')."""
        ...
