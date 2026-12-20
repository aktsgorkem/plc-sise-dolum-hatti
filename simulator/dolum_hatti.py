"""st/DolumHatti.st ve st/FB_Silindir.st programlarının satır satır Python karşılığı.

Amaç: PLC yazılımı olmadan, ST'deki mantığın doğru çalıştığını bilgisayarda
görmek ve test etmek. ST dosyasını değiştirirsen burayı da aynı şekilde değiştir.
"""
from dataclasses import dataclass, field
from .iec import TON, R_TRIG, CTU

# Adım numaraları (ST'deki CASE ile aynı)
BEKLE, SISE_GETIR, DOLUM, DAMLAMA = 0, 10, 20, 25
KAPAK_IN, KAPAK_BASKI, KAPAK_KALK = 30, 35, 40
CIKIS, KOLIYE_AKTAR, SAY, KOLI_BEKLE, ALARM = 50, 55, 60, 70, 90

ADIM_ADI = {
    BEKLE: "BEKLE", SISE_GETIR: "SISE GETIR", DOLUM: "DOLUM", DAMLAMA: "DAMLAMA",
    KAPAK_IN: "KAPAK IN", KAPAK_BASKI: "KAPAK BASKI", KAPAK_KALK: "KAPAK KALK",
    CIKIS: "CIKIS", KOLIYE_AKTAR: "KOLIYE AKTAR", SAY: "SAY", KOLI_BEKLE: "KOLI DOLU", ALARM: "ALARM",
}

ALARM_ADI = {
    0: "-", 1: "ACIL STOP", 2: "DOLUM ZAMAN ASIMI", 3: "KAPAK SILINDIRI HATASI",
    4: "TANK BOS", 5: "SISE SIKISTI",
}

KOLI_KAPASITE = 6
DOLUM_MAKS = 8.0
DAMLAMA_SURE = 0.5
BASKI_SURE = 0.7
TASIMA_MAKS = 6.0


@dataclass
class Girisler:
    BTN_START: bool = False
    BTN_STOP: bool = True          # NC
    BTN_RESET: bool = False
    ACIL_STOP: bool = True         # NC
    SEC_OTOMATIK: bool = True
    BTN_KOLI_ONAY: bool = False
    MAN_KONVEYOR: bool = False
    MAN_VALF: bool = False
    MAN_KAPAK: bool = False
    S_GIRIS: bool = False
    S_DOLUM_NOKTASI: bool = False
    S_SEVIYE: bool = False
    S_KAPAK_YUKARI: bool = True
    S_KAPAK_ASAGI: bool = False
    S_CIKIS: bool = False
    S_TANK_BOS: bool = False


@dataclass
class Cikislar:
    M_KONVEYOR: bool = False
    V_DOLUM: bool = False
    Y_KAPAK_ASAGI: bool = False
    L_CALISIYOR: bool = False
    L_ALARM: bool = False
    L_KOLI_DOLU: bool = False
    KORNA: bool = False
    URETIM_SAYISI: int = 0
    ADIM_NO: int = 0
    ALARM_KODU: int = 0


class FB_Silindir:
    def __init__(self):
        self.tIzleme = TON()
        self.VALF_ILERI = self.VALF_GERI = False
        self.ILERIDE = self.GERIDE = False
        self.HATA = False

    def __call__(self, ILERI_KOMUT, SENS_ILERI, SENS_GERI, IZIN_SURE, RESET, simdi):
        self.VALF_ILERI = ILERI_KOMUT and not self.HATA
        self.VALF_GERI = not ILERI_KOMUT
        self.ILERIDE = ILERI_KOMUT and SENS_ILERI
        self.GERIDE = (not ILERI_KOMUT) and SENS_GERI
        self.tIzleme((ILERI_KOMUT and not SENS_ILERI) or (not ILERI_KOMUT and not SENS_GERI),
                     IZIN_SURE, simdi)
        if self.tIzleme.Q:
            self.HATA = True
        if RESET:
            self.HATA = False


@dataclass
class DolumHatti:
    q: Cikislar = field(default_factory=Cikislar)
    ADIM: int = BEKLE
    CALISMA: bool = False
    DURMA_ISTEGI: bool = False
    ONCEKI_ADIM: int = BEKLE
    flas: bool = False

    def __post_init__(self):
        self.tAdim, self.tDolumAsimi, self.tTasimaAsimi, self.tFlas = TON(), TON(), TON(), TON()
        self.ctSise = CTU()
        self.Kapak = FB_Silindir()
        self.rtStart, self.rtReset, self.rtKoliOnay = R_TRIG(), R_TRIG(), R_TRIG()

    def tara(self, i: Girisler, simdi: float) -> Cikislar:
        """Bir PLC taraması (scan). ST programıyla aynı sıra."""
        q = self.q
        self.rtStart(i.BTN_START)
        self.rtReset(i.BTN_RESET)
        self.rtKoliOnay(i.BTN_KOLI_ONAY)

        self.tFlas(not self.tFlas.Q, 0.5, simdi)
        if self.tFlas.Q:
            self.flas = not self.flas

        self.tAdim(self.ADIM == self.ONCEKI_ADIM, 3600, simdi)
        self.ONCEKI_ADIM = self.ADIM

        self.Kapak(q.Y_KAPAK_ASAGI, i.S_KAPAK_ASAGI, i.S_KAPAK_YUKARI, 2.0, self.rtReset.Q, simdi)

        # ---------------- Alarmlar
        if not i.ACIL_STOP:
            q.ALARM_KODU = 1
        elif self.Kapak.HATA:
            q.ALARM_KODU = 3
        elif i.S_TANK_BOS and self.ADIM == DOLUM:
            q.ALARM_KODU = 4

        self.tDolumAsimi(self.ADIM == DOLUM, DOLUM_MAKS, simdi)
        if self.tDolumAsimi.Q:
            q.ALARM_KODU = 2

        self.tTasimaAsimi(self.ADIM in (SISE_GETIR, CIKIS, KOLIYE_AKTAR) and i.SEC_OTOMATIK,
                          TASIMA_MAKS, simdi)
        if self.tTasimaAsimi.Q and self.ADIM in (CIKIS, KOLIYE_AKTAR):
            q.ALARM_KODU = 5

        if q.ALARM_KODU != 0 and self.ADIM != ALARM:
            self.ADIM = ALARM

        # ---------------- Çalışma komutu
        if i.SEC_OTOMATIK:
            if self.rtStart.Q and q.ALARM_KODU == 0:
                self.CALISMA = True
                self.DURMA_ISTEGI = False
            if not i.BTN_STOP:
                self.DURMA_ISTEGI = True
        else:
            self.CALISMA = False
            if self.ADIM != ALARM:
                self.ADIM = BEKLE

        # ---------------- Adımlar
        sayDarbe = False
        koliSifirla = False
        a = self.ADIM
        if a == BEKLE:
            if self.DURMA_ISTEGI:
                self.CALISMA = False
                self.DURMA_ISTEGI = False
            if self.CALISMA and i.SEC_OTOMATIK and (i.S_GIRIS or i.S_DOLUM_NOKTASI) and not i.S_TANK_BOS:
                self.ADIM = SISE_GETIR
        elif a == SISE_GETIR:
            if i.S_DOLUM_NOKTASI:
                self.ADIM = DOLUM
            if self.tTasimaAsimi.Q:
                self.ADIM = BEKLE
        elif a == DOLUM:
            if i.S_SEVIYE:
                self.ADIM = DAMLAMA
        elif a == DAMLAMA:
            if self.tAdim.ET >= DAMLAMA_SURE:
                self.ADIM = KAPAK_IN
        elif a == KAPAK_IN:
            if self.Kapak.ILERIDE:
                self.ADIM = KAPAK_BASKI
        elif a == KAPAK_BASKI:
            if self.tAdim.ET >= BASKI_SURE:
                self.ADIM = KAPAK_KALK
        elif a == KAPAK_KALK:
            if self.Kapak.GERIDE:
                self.ADIM = CIKIS
        elif a == CIKIS:
            if i.S_CIKIS:
                self.ADIM = KOLIYE_AKTAR
        elif a == KOLIYE_AKTAR:
            if not i.S_CIKIS:
                sayDarbe = True
                self.ADIM = SAY
        elif a == SAY:
            self.ADIM = KOLI_BEKLE if self.ctSise.Q else BEKLE
        elif a == KOLI_BEKLE:
            if self.rtKoliOnay.Q:
                koliSifirla = True
                self.ADIM = BEKLE
        elif a == ALARM:
            self.CALISMA = False
            if self.rtReset.Q and i.ACIL_STOP and not self.Kapak.HATA:
                q.ALARM_KODU = 0
                self.ADIM = BEKLE

        self.ctSise(sayDarbe, koliSifirla, KOLI_KAPASITE)

        # ---------------- Çıkışlar
        if self.ADIM == ALARM or not i.ACIL_STOP:
            q.M_KONVEYOR = q.V_DOLUM = q.Y_KAPAK_ASAGI = False
        elif i.SEC_OTOMATIK:
            q.M_KONVEYOR = self.ADIM in (SISE_GETIR, CIKIS, KOLIYE_AKTAR)
            q.V_DOLUM = self.ADIM == DOLUM and i.S_DOLUM_NOKTASI
            q.Y_KAPAK_ASAGI = self.ADIM in (KAPAK_IN, KAPAK_BASKI)
        else:
            q.M_KONVEYOR = i.MAN_KONVEYOR and self.Kapak.GERIDE
            q.V_DOLUM = i.MAN_VALF and i.S_DOLUM_NOKTASI and not q.M_KONVEYOR
            q.Y_KAPAK_ASAGI = i.MAN_KAPAK and not q.M_KONVEYOR

        q.L_CALISIYOR = self.CALISMA
        q.L_ALARM = self.ADIM == ALARM and self.flas
        q.L_KOLI_DOLU = self.ADIM == KOLI_BEKLE
        q.KORNA = self.ADIM == ALARM and self.tAdim.ET < 3.0
        q.URETIM_SAYISI = self.ctSise.CV
        q.ADIM_NO = self.ADIM
        return q
