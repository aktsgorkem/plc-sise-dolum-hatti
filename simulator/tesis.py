"""Fiziksel tesis modeli: konveyör, şişeler, dolum valfi, kapak silindiri, tank.

PLC çıkışlarını alır, sensör girişlerini üretir. Konumlar santimetre cinsinden.
"""
from dataclasses import dataclass, field

BANT_HIZI = 20.0          # cm/s
GIRIS_KONUM = 0.0
DOLUM_KONUM = 50.0        # Dolum valfi ve kapak istasyonu aynı noktada
CIKIS_KONUM = 100.0       # Çıkış sensörü
KOLI_KONUM = 102.1        # Bant sonu: şişe sensörü geçer geçmez koliye düşer
SENSOR_TOLERANS = 2.0     # Sensör şişeyi ±2 cm içinde görür
DOLUM_HIZI = 0.25         # Doluluk oranı / s  (0 → 1 dört saniyede)
SILINDIR_SURE = 0.6       # Silindirin bir uçtan diğerine gitme süresi (s)
SISE_ARALIGI = 1.0        # Önceki şişe çıktıktan sonra yeni şişenin girişe gelme süresi (s)


@dataclass
class Sise:
    konum: float = GIRIS_KONUM
    doluluk: float = 0.0
    kapakli: bool = False


@dataclass
class Tesis:
    siseler: list = field(default_factory=list)
    silindir: float = 0.0            # 0 = yukarı, 1 = aşağı
    tank_litre: float = 50.0
    teslim_edilen: list = field(default_factory=list)
    son_sise_zamani: float = -999.0
    # Arıza senaryoları
    silindir_sikisti: bool = False
    seviye_sensoru_bozuk: bool = False
    bant_sikisti: bool = False
    yeni_sise_gelsin: bool = True

    def _istasyondaki(self):
        for s in self.siseler:
            if abs(s.konum - DOLUM_KONUM) <= SENSOR_TOLERANS:
                return s
        return None

    def sensorler(self, g):
        """Tesis durumuna göre PLC giriş nesnesindeki sensörleri günceller."""
        g.S_GIRIS = any(abs(s.konum - GIRIS_KONUM) <= SENSOR_TOLERANS for s in self.siseler)
        ist = self._istasyondaki()
        g.S_DOLUM_NOKTASI = ist is not None
        g.S_SEVIYE = (ist is not None and ist.doluluk >= 1.0 and not self.seviye_sensoru_bozuk)
        g.S_KAPAK_YUKARI = self.silindir <= 0.02
        g.S_KAPAK_ASAGI = self.silindir >= 0.98
        g.S_CIKIS = any(abs(s.konum - CIKIS_KONUM) <= SENSOR_TOLERANS for s in self.siseler)
        g.S_TANK_BOS = self.tank_litre <= 0.0

    def adim(self, q, simdi: float, dt: float):
        """PLC çıkışlarına göre tesisi dt saniye ilerletir."""
        # Yeni şişe beslemesi: giriş kapısı hatta aynı anda tek şişe bırakır.
        # (Önceki şişe çıkış sensörünü geçmeden yenisi girmez, böylece dolmamış
        #  bir şişenin istasyonun altından kayıp geçmesi engellenir.)
        hatta_islenen = any(s.konum < CIKIS_KONUM - SENSOR_TOLERANS for s in self.siseler)
        if self.yeni_sise_gelsin and not hatta_islenen:
            if simdi - self.son_sise_zamani >= SISE_ARALIGI:
                self.siseler.append(Sise())
                self.son_sise_zamani = simdi
        elif hatta_islenen:
            self.son_sise_zamani = simdi

        # Konveyör
        if q.M_KONVEYOR and not self.bant_sikisti:
            for s in self.siseler:
                s.konum += BANT_HIZI * dt

        # Dolum
        ist = self._istasyondaki()
        if q.V_DOLUM and ist is not None and self.tank_litre > 0:
            artis = DOLUM_HIZI * dt
            ist.doluluk = min(1.2, ist.doluluk + artis)      # Fazla açık kalırsa taşar
            self.tank_litre = max(0.0, self.tank_litre - artis * 1.0)

        # Kapak silindiri
        if not self.silindir_sikisti:
            hedef = 1.0 if q.Y_KAPAK_ASAGI else 0.0
            adim = dt / SILINDIR_SURE
            if self.silindir < hedef:
                self.silindir = min(hedef, self.silindir + adim)
            else:
                self.silindir = max(hedef, self.silindir - adim)
            if self.silindir >= 0.98 and ist is not None:
                ist.kapakli = True

        # Bant sonundan koliye düşen şişeler
        for s in list(self.siseler):
            if s.konum >= KOLI_KONUM:
                self.siseler.remove(s)
                self.teslim_edilen.append(s)
