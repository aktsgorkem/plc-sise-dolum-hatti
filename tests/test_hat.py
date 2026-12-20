"""Dolum hattı mantığının testleri:  python -m pytest -v"""
from simulator.calistir import simule_et
from simulator.dolum_hatti import (DolumHatti, Girisler, ALARM, BEKLE, KOLI_BEKLE)
from simulator.iec import TON, R_TRIG, CTU


# ---------------------------------------------------------------- IEC blokları
def test_ton_gecikme():
    t = TON()
    assert not t(True, 2.0, 0.0)
    assert not t(True, 2.0, 1.99)
    assert t(True, 2.0, 2.0)
    assert not t(False, 2.0, 2.1) and t.ET == 0


def test_r_trig_tek_tarama():
    r = R_TRIG()
    assert r(True) and not r(True) and not r(False) and r(True)


def test_ctu_kenarda_sayar():
    c = CTU()
    for _ in range(5):
        c(True, False, 3)           # sürekli TRUE -> sadece 1 sayar
    assert c.CV == 1
    c(False, False, 3); c(True, False, 3); c(False, False, 3); c(True, False, 3)
    assert c.CV == 3 and c.Q
    c(False, True, 3)
    assert c.CV == 0 and not c.Q


# ---------------------------------------------------------------- senaryolar
def _son(senaryo):
    gunluk, plc, tesis = simule_et(senaryo)
    return gunluk, plc, tesis


def test_normal_uretim_ve_koli():
    gunluk, plc, tesis = _son("normal")
    metin = [m for _, m in gunluk]
    assert any("KOLI DOLU" in m and "uretim=6" in m for m in metin)
    assert len(tesis.teslim_edilen) == 8
    assert all(s.kapakli and s.doluluk >= 1.0 for s in tesis.teslim_edilen), "Dolmamış veya kapaksız şişe çıktı"
    assert plc.ADIM == BEKLE and not plc.CALISMA, "STOP sonrası çevrim sonunda durmalı"


def test_hic_sise_tasmiyor():
    _, _, tesis = _son("normal")
    assert all(s.doluluk < 1.1 for s in tesis.teslim_edilen)


def test_acil_stop_sonra_devam():
    gunluk, plc, tesis = _son("acil_stop")
    metin = [m for _, m in gunluk]
    assert "!! ALARM 1: ACIL STOP" in metin
    assert "Alarm temizlendi" in metin
    assert len(tesis.teslim_edilen) >= 2


def test_acil_stopta_cikislar_kapali():
    plc, g = DolumHatti(), Girisler()
    g.BTN_START = True; plc.tara(g, 0.0); g.BTN_START = False
    g.S_DOLUM_NOKTASI = True
    for k in range(1, 50):
        q = plc.tara(g, k * 0.01)
    g.ACIL_STOP = False
    q = plc.tara(g, 0.6)
    assert not (q.M_KONVEYOR or q.V_DOLUM or q.Y_KAPAK_ASAGI)
    assert plc.ADIM == ALARM


def test_kapak_silindir_alarmi():
    gunluk, plc, _ = _son("kapak_sikisti")
    assert any("ALARM 3" in m for _, m in gunluk)
    assert plc.ADIM != ALARM, "Bakım + RESET sonrası alarmdan çıkılmalı"


def test_dolum_zaman_asimi():
    gunluk, plc, _ = _son("seviye_sensoru")
    alarm = [t for t, m in gunluk if "ALARM 2" in m]
    dolum = [t for t, m in gunluk if "Adim: DOLUM" in m]
    assert alarm and abs((alarm[0] - dolum[0]) - 8.0) < 0.05


def test_bant_sikisma_alarmi():
    gunluk, _, _ = _son("bant_sikisti")
    assert any("ALARM 5" in m for _, m in gunluk)


def test_tank_bos_alarmi():
    gunluk, _, _ = _son("tank_bos")
    assert any("ALARM 4" in m for _, m in gunluk)


def test_manuel_kilitlemeler():
    kayit = []
    def gozle(t, plc, g, q, tesis):
        kayit.append((t, q.M_KONVEYOR, q.Y_KAPAK_ASAGI, q.V_DOLUM, g.S_DOLUM_NOKTASI))
    simule_et("manuel", gozle)
    assert any(k[1] for k in kayit if 0.6 < k[0] < 3.0), "Manuel konveyör çalışmalı"
    assert not any(k[1] and k[2] for k in kayit), "Kapak aşağıdayken konveyör asla çalışmamalı"
    assert not any(k[3] and not k[4] for k in kayit), "Şişe yokken valf açılmamalı"
