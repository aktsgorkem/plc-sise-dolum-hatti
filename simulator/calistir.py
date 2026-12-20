"""Şişe dolum hattı simülatörü.

Kullanım:
    python -m simulator.calistir                 # normal senaryo, canlı görünüm
    python -m simulator.calistir acil_stop       # başka senaryo
    python -m simulator.calistir --liste         # senaryoları göster
    python -m simulator.calistir normal --hiz 5  # 5 kat hızlı
    python -m simulator.calistir normal --sessiz # sadece olay günlüğü
"""
import argparse
import sys
import time

from .dolum_hatti import DolumHatti, Girisler, ADIM_ADI, ALARM_ADI
from .tesis import Tesis, DOLUM_KONUM, CIKIS_KONUM, KOLI_KONUM
from .senaryolar import SENARYOLAR

TARAMA = 0.01      # PLC tarama süresi: 10 ms


def simule_et(senaryo_adi, gozlemci=None):
    """Senaryoyu baştan sona çalıştırır. Her taramada gozlemci(t, plc, g, q, tesis) çağrılır.
    Olay günlüğünü (zaman, metin) listesi olarak döndürür."""
    sen = SENARYOLAR[senaryo_adi]
    plc, g, tesis = DolumHatti(), Girisler(), Tesis()
    olaylar = sorted(sen["olaylar"], key=lambda o: o[0])
    gunluk = []
    onceki_adim, onceki_alarm = None, 0
    t = 0.0
    while t <= sen["sure"]:
        while olaylar and olaylar[0][0] <= t:
            _, metin, f = olaylar.pop(0)
            f(g, tesis)
            if metin:
                gunluk.append((t, f">> {metin}"))
        tesis.sensorler(g)
        q = plc.tara(g, t)
        tesis.adim(q, t, TARAMA)
        if plc.ADIM != onceki_adim:
            gunluk.append((t, f"Adim: {ADIM_ADI.get(plc.ADIM, plc.ADIM)}  (uretim={q.URETIM_SAYISI})"))
            onceki_adim = plc.ADIM
        if q.ALARM_KODU != onceki_alarm:
            if q.ALARM_KODU:
                gunluk.append((t, f"!! ALARM {q.ALARM_KODU}: {ALARM_ADI[q.ALARM_KODU]}"))
            else:
                gunluk.append((t, "Alarm temizlendi"))
            onceki_alarm = q.ALARM_KODU
        if gozlemci:
            gozlemci(t, plc, g, q, tesis)
        t = round(t + TARAMA, 4)
    return gunluk, plc, tesis


def ciz(t, plc, g, q, tesis):
    """Konveyörü ve paneli terminale çizer."""
    genislik = 56
    bant = ["="] * genislik
    olcek = genislik / (KOLI_KONUM + 4)
    for s in tesis.siseler:
        i = round(s.konum * olcek)
        if 0 <= i < genislik:
            bant[i] = "K" if s.kapakli else ("D" if s.doluluk >= 1.0 else ("d" if s.doluluk > 0 else "o"))
    di, ci = round(DOLUM_KONUM * olcek), round(CIKIS_KONUM * olcek)
    ust = [" "] * genislik
    ust[di] = "V" if q.V_DOLUM else "|"
    silindir = [" "] * genislik
    silindir[di] = "#" if tesis.silindir > 0.5 else "^"
    ust[ci] = "S"
    lamba = lambda b, c: c if b else "."
    satirlar = [
        f" t = {t:6.2f} s   ADIM: {ADIM_ADI.get(plc.ADIM, plc.ADIM):<14} URETIM: {q.URETIM_SAYISI}/6   TANK: {tesis.tank_litre:5.1f}",
        "",
        "   " + "".join(ust),
        "   " + "".join(silindir),
        "   " + "".join(bant) + " [KOLI]",
        "",
        f" Lambalar: CALISIYOR[{lamba(q.L_CALISIYOR, 'Y')}]  ALARM[{lamba(q.L_ALARM, 'K')}]  KOLI DOLU[{lamba(q.L_KOLI_DOLU, 'S')}]  KORNA[{lamba(q.KORNA, '!')}]",
        f" Cikislar: Konveyor={int(q.M_KONVEYOR)} Valf={int(q.V_DOLUM)} KapakAsagi={int(q.Y_KAPAK_ASAGI)}",
        f" Sensorler: giris={int(g.S_GIRIS)} dolum={int(g.S_DOLUM_NOKTASI)} seviye={int(g.S_SEVIYE)} "
        f"kapakUst={int(g.S_KAPAK_YUKARI)} kapakAlt={int(g.S_KAPAK_ASAGI)} cikis={int(g.S_CIKIS)}",
        f" Alarm: {ALARM_ADI[q.ALARM_KODU]:<26} Mod: {'OTOMATIK' if g.SEC_OTOMATIK else 'MANUEL'}",
        "",
        " Sembol: o bos  d doluyor  D dolu  K kapakli  V valf acik  # kapak asagida  S cikis sensoru",
    ]
    sys.stdout.write("\x1b[H\x1b[J" + "\n".join(satirlar) + "\n")
    sys.stdout.flush()


def main(argv=None):
    p = argparse.ArgumentParser(description="PLC şişe dolum hattı simülatörü")
    p.add_argument("senaryo", nargs="?", default="normal")
    p.add_argument("--liste", action="store_true", help="senaryoları listele")
    p.add_argument("--hiz", type=float, default=2.0, help="simülasyon hızı (1 = gerçek zaman)")
    p.add_argument("--sessiz", action="store_true", help="animasyon yok, sadece olay günlüğü")
    a = p.parse_args(argv)

    if a.liste or a.senaryo not in SENARYOLAR:
        print("Senaryolar:")
        for ad, s in SENARYOLAR.items():
            print(f"  {ad:<16} {s['aciklama']}")
        return 0

    gozlemci = None
    if not a.sessiz:
        sayac = {"n": 0}
        def gozlemci(t, plc, g, q, tesis):
            sayac["n"] += 1
            if sayac["n"] % 5 == 0:               # her 50 ms'de bir çiz
                ciz(t, plc, g, q, tesis)
                time.sleep(0.05 / a.hiz)

    gunluk, plc, tesis = simule_et(a.senaryo, gozlemci)
    print("\n--- Olay gunlugu ---")
    for t, m in gunluk:
        print(f"{t:7.2f} s  {m}")
    print(f"\nKoliye dusen sise: {len(tesis.teslim_edilen)}, "
          f"kapakli: {sum(s.kapakli for s in tesis.teslim_edilen)}, "
          f"dolu: {sum(s.doluluk >= 1.0 for s in tesis.teslim_edilen)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
