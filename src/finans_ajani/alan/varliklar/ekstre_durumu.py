"""EkstreDurumu — State kalıbı (h10).

Durum geçişleri if/else zinciriyle değil, nesnelerle modellenir.
`Tamamlandi.isle()` çağrıyı SESSİZCE YUTAR — idempotentliğin nesne yönelimli
ifadesi budur ve State kalıbının bu projedeki varlık gerekçesidir.

h10 uyarısı: "State'i yalnızca davranış duruma göre gerçekten değişiyorsa
kullanın." Burada değişiyor: aynı `isle()` çağrısı duruma göre ya işi başlatır,
ya yutar, ya da kurtarma ister.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum

# Bu süre boyunca ISLENIYOR kalan bir kayıt, çökmüş bir çalıştırma sayılır.
BAYATLIK_ESIGI = timedelta(minutes=10)


class Durum(Enum):
    BEKLEMEDE = "BEKLEMEDE"
    ISLENIYOR = "ISLENIYOR"
    TAMAMLANDI = "TAMAMLANDI"
    KARANTINA = "KARANTINA"
    MUTABAKAT_GEREKLI = "MUTABAKAT_GEREKLI"


class Karar(Enum):
    """`isle()` çağrısının sonucu."""

    BASLAT = "BASLAT"          # normal işleme
    ATLA = "ATLA"              # idempotentlik: hiçbir şey yapma
    KURTAR = "KURTAR"          # bayat ISLENIYOR: yeniden dene
    ELLE_MUDAHALE = "ELLE_MUDAHALE"   # karantina / mutabakat: kullanıcı karar versin


@dataclass(frozen=True, slots=True)
class EkstreDurumu:
    durum: Durum
    son_isleme_zamani: datetime | None = None

    def isle(self, simdi: datetime, zorla: bool = False) -> Karar:
        """Bu durumdaki bir ekstre yeniden görüldüğünde ne yapılmalı?"""
        if self.durum is Durum.TAMAMLANDI:
            return Karar.BASLAT if zorla else Karar.ATLA

        if self.durum is Durum.ISLENIYOR:
            if self.son_isleme_zamani is None:
                return Karar.KURTAR
            tazelik = simdi - self.son_isleme_zamani
            # Taze ise BAŞKA bir çalıştırma sürüyor demektir; ikinci kez
            # başlatmak gerçek satır kaybettirir (eşzamanlı yazma yarışı).
            return Karar.ATLA if tazelik < BAYATLIK_ESIGI else Karar.KURTAR

        if self.durum in (Durum.KARANTINA, Durum.MUTABAKAT_GEREKLI):
            return Karar.BASLAT if zorla else Karar.ELLE_MUDAHALE

        return Karar.BASLAT  # BEKLEMEDE
