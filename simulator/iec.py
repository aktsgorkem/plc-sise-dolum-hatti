"""IEC 61131-3 standart fonksiyon bloklarının Python karşılıkları.

PLC'deki gibi her tarama (scan) bir kez çağrılırlar. Zaman, simülasyonun
sanal saatinden (saniye) gelir; böylece testler gerçek zamanı beklemez.
"""


class TON:
    """Çekmede gecikmeli zamanlayıcı: IN TRUE olduktan PT saniye sonra Q TRUE."""

    def __init__(self):
        self.Q = False
        self.ET = 0.0
        self._baslangic = None

    def __call__(self, IN: bool, PT: float, simdi: float):
        if IN:
            if self._baslangic is None:
                self._baslangic = simdi
            self.ET = min(simdi - self._baslangic, PT)
            self.Q = self.ET >= PT
        else:
            self._baslangic = None
            self.ET = 0.0
            self.Q = False
        return self.Q


class R_TRIG:
    """Yükselen kenar: CLK FALSE→TRUE geçtiği taramada Q bir kez TRUE."""

    def __init__(self):
        self.Q = False
        self._onceki = False

    def __call__(self, CLK: bool):
        self.Q = CLK and not self._onceki
        self._onceki = CLK
        return self.Q


class CTU:
    """Yukarı sayıcı: CU'nun her yükselen kenarında CV bir artar, CV >= PV ise Q TRUE."""

    def __init__(self):
        self.CV = 0
        self.Q = False
        self._onceki = False

    def __call__(self, CU: bool, RESET: bool, PV: int):
        if RESET:
            self.CV = 0
        elif CU and not self._onceki:
            self.CV += 1
        self._onceki = CU
        self.Q = self.CV >= PV
        return self.Q
