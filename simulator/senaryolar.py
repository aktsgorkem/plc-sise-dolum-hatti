"""Hazır senaryolar: operatör hareketleri ve arızalar zaman çizelgesiyle tanımlanır.

Her olay (zaman_s, açıklama, fonksiyon(girisler, tesis)) şeklindedir.
"""


def _bas(alan):
    """Butona bas: bir tarama TRUE, sonraki olayda bırakılır."""
    def f(g, t):
        setattr(g, alan, True)
    return f


def _birak(alan):
    def f(g, t):
        setattr(g, alan, False)
    return f


def _ayarla(nesne, alan, deger):
    def f(g, t):
        setattr(g if nesne == "g" else t, alan, deger)
    return f


SENARYOLAR = {
    "normal": {
        "aciklama": "START'a basılır, 6 şişe dolar, koli dolu olur, operatör onaylar, 2 şişe daha dolar, STOP.",
        "sure": 120.0,
        "olaylar": [
            (1.0, "START", _bas("BTN_START")), (1.2, "", _birak("BTN_START")),
            (75.0, "Operatör koliyi aldı", _bas("BTN_KOLI_ONAY")), (75.2, "", _birak("BTN_KOLI_ONAY")),
            (100.0, "STOP (çevrim sonunda durur)", _ayarla("g", "BTN_STOP", False)),
            (100.3, "", _ayarla("g", "BTN_STOP", True)),
        ],
    },
    "acil_stop": {
        "aciklama": "Dolum sırasında acil stop'a basılır, sonra bırakılıp RESET ve START ile devam edilir.",
        "sure": 40.0,
        "olaylar": [
            (1.0, "START", _bas("BTN_START")), (1.2, "", _birak("BTN_START")),
            (6.0, "ACIL STOP basildi", _ayarla("g", "ACIL_STOP", False)),
            (10.0, "Acil stop birakildi", _ayarla("g", "ACIL_STOP", True)),
            (11.0, "RESET", _bas("BTN_RESET")), (11.2, "", _birak("BTN_RESET")),
            (12.0, "START", _bas("BTN_START")), (12.2, "", _birak("BTN_START")),
        ],
    },
    "kapak_sikisti": {
        "aciklama": "Kapak silindiri havasız kalır ve hareket etmez: 2 sn sonra silindir alarmı.",
        "sure": 30.0,
        "olaylar": [
            (0.5, "Silindir sikisti", _ayarla("t", "silindir_sikisti", True)),
            (1.0, "START", _bas("BTN_START")), (1.2, "", _birak("BTN_START")),
            (20.0, "Bakim: silindir duzeltildi", _ayarla("t", "silindir_sikisti", False)),
            (22.0, "RESET", _bas("BTN_RESET")), (22.2, "", _birak("BTN_RESET")),
        ],
    },
    "seviye_sensoru": {
        "aciklama": "Seviye sensörü bozuk: şişe taşar, 8 sn sonra dolum zaman aşımı alarmı.",
        "sure": 25.0,
        "olaylar": [
            (0.5, "Seviye sensoru bozuldu", _ayarla("t", "seviye_sensoru_bozuk", True)),
            (1.0, "START", _bas("BTN_START")), (1.2, "", _birak("BTN_START")),
        ],
    },
    "bant_sikisti": {
        "aciklama": "Dolumdan sonra bant mekanik olarak sıkışır: şişe çıkışa varamaz, alarm.",
        "sure": 25.0,
        "olaylar": [
            (1.0, "START", _bas("BTN_START")), (1.2, "", _birak("BTN_START")),
            (7.5, "Bant sikisti", _ayarla("t", "bant_sikisti", True)),
        ],
    },
    "tank_bos": {
        "aciklama": "Tankta 1.5 şişelik sıvı var: ikinci şişede tank biter, alarm verilir.",
        "sure": 30.0,
        "olaylar": [
            (0.0, "Tank az dolu", _ayarla("t", "tank_litre", 1.5)),
            (1.0, "START", _bas("BTN_START")), (1.2, "", _birak("BTN_START")),
        ],
    },
    "manuel": {
        "aciklama": "Bakım: manuel modda konveyör, valf ve kapak elle sürülür; kilitlemeler test edilir.",
        "sure": 12.0,
        "olaylar": [
            (0.0, "MANUEL moda gecildi", _ayarla("g", "SEC_OTOMATIK", False)),
            (0.5, "Konveyor butonu basili", _ayarla("g", "MAN_KONVEYOR", True)),
            (3.1, "Konveyor birakildi", _ayarla("g", "MAN_KONVEYOR", False)),
            (3.5, "Valf butonu basili", _ayarla("g", "MAN_VALF", True)),
            (5.0, "Valf birakildi", _ayarla("g", "MAN_VALF", False)),
            (5.5, "Kapak butonu basili", _ayarla("g", "MAN_KAPAK", True)),
            (6.0, "Kapak asagidayken konveyor denenir (calismamali)", _ayarla("g", "MAN_KONVEYOR", True)),
            (8.0, "Butonlar birakildi", _ayarla("g", "MAN_KAPAK", False)),
            (8.1, "", _ayarla("g", "MAN_KONVEYOR", False)),
        ],
    },
}
