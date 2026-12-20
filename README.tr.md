# PLC Şişe Dolum Hattı

*[English](README.md)*

Küçük bir şişe dolum hattının PLC programı: konveyör şişeyi getiriyor, şişe doluyor, kapağı takılıyor,
koliye düşüyor ve sayılıyor. IEC 61131-3 Structured Text ile yazdım, çünkü PLC programlamayı öğreniyorum ve
basit bir motor start/stop devresinden daha büyük bir şey istedim. Evde PLC'm olmadığı için aynı mantığı bir
Python simülatörüne de aktardım. Böylece hattı terminalden çalıştırıp bilerek arıza çıkarabiliyorsun.

```
 t =  19.99 s   STEP: DRIP          PRODUCED: 1/6   TANK:  48.0

                             |                          S
                             ^
   =========================F============================== [CASE]

 Lamps:   RUNNING[G]  ALARM[.]  CASE FULL[.]  HORN[.]
 Outputs: Conveyor=0 Valve=0 CapperDown=0
```

## Hat nasıl çalışıyor?

1. **Şişe getirme:** Konveyör şişeyi dolum istasyonuna taşıyor.
2. **Dolum:** Valf açılıyor, seviye sensörü "doldu" deyince kapanıyor.
3. **Damlama:** Valfin ucundaki son damlalar şişeye düşsün diye yarım saniye bekliyor.
4. **Kapak:** Pnömatik silindir kapağı bastırıyor, 0.7 sn tutuyor ve yukarı kalkıyor.
5. **Çıkış:** Konveyör şişeyi çıkış sensöründen geçiriyor, şişe koliye düşüyor.
6. **Sayma:** 6 şişede "koli dolu" lambası yanıyor ve hat operatörü bekliyor.

Program bir adım zinciri (0, 10, 20 … 90). Her adım sadece tek bir şeyi bekliyor. Bu, mantığı düşünmeyi
çok kolaylaştırdı ve HMI'de hattın tam olarak nerede takıldığını göstermeyi sağlıyor. Diyagram
[docs/step-diagram.md](docs/step-diagram.md) dosyasında.

## Alarmlar

| Kod | Alarm | Nasıl algılanıyor |
|---|---|---|
| 1 | Acil stop | NC butondan gelen sinyal kesildi (kablo kopsa da hat durur) |
| 2 | Dolum zaman aşımı | 8 sn'de şişe dolmadı: seviye sensörü bozuk ya da valf tıkalı |
| 3 | Kapak silindiri hatası | Silindir 2 sn'de uç sensörüne varmadı: hava yok ya da sıkıştı |
| 4 | Tank boş | Dolum sırasında tank sensörü boş dedi |
| 5 | Şişe sıkıştı | Konveyör 6 sn çalıştı ama şişe çıkışa varmadı |

Alarmda bütün çıkışlar kapanıyor, kırmızı lamba yanıp sönüyor ve korna 3 saniye ötüyor. Sebep ortadan
kalkınca **RESET** alarmı temizliyor, **START** ile hat devam ediyor; istasyonda yarım dolmuş bir şişe varsa
ondan devam ediyor.

**STOP** çevrimi yarıda kesmiyor. Hat elindeki şişeyi bitirip bekleme adımında duruyor, böylece arkada yarım
dolmuş şişe kalmıyor. Hemen durdurmak için acil stop var.

**Manuel modda** bakım için konveyör, valf ve kapak tek tek sürülebiliyor ama kilitlemeler devam ediyor:
kapak aşağıdayken bant dönmüyor, şişe yokken valf açılmıyor, bant dönerken kapak inmiyor.

## Simülatörü çalıştırma

Python 3.9 ve üstü yeterli, ek kütüphane gerekmiyor.

```bash
python -m simulator.run --list            # senaryoları listele
python -m simulator.run normal            # normal üretim, canlı görünüm
python -m simulator.run estop --speed 4   # 4 kat hızlı
python -m simulator.run tank_empty --quiet  # sadece olay günlüğü
```

| Senaryo | Ne oluyor |
|---|---|
| `normal` | 8 şişe, koli 6'da doluyor, operatör onaylıyor, STOP çevrim sonunda durduruyor |
| `estop` | Dolum sırasında acil stop, sonra RESET + START ile kaldığı yerden devam |
| `capper_jam` | Silindir havasız kalıyor: alarm 3, sonra bakım + RESET |
| `level_sensor` | Sensör bozuk, şişe hiç dolu görünmüyor: 8 sn sonra alarm 2 |
| `belt_jam` | Bant mekanik olarak sıkışıyor: alarm 5 |
| `tank_empty` | Tank ikinci şişede bitiyor: alarm 4 |
| `manual` | Bakım modu ve kilitlemeleri bozma denemesi |

Kendi senaryonu `simulator/scenarios.py` dosyasına ekleyebilirsin.

ST kodunu OpenPLC veya CODESYS'e yüklemek için [docs/openplc-codesys.md](docs/openplc-codesys.md) dosyasına bak.
Adresleriyle birlikte bütün giriş/çıkış listesi [docs/io-list.md](docs/io-list.md) dosyasında.

## Zorlandığım kısımlar

- **Her şişeyi tam bir kez saymak.** İlk aklıma gelen, çıkış sensörü açıldığında saymaktı, ama sayıcıyla adım
  değişiminin aynı taramada uyuşması gerekiyor. Sonunda şişe sensörden *ayrıldığında* tek taramalık bir darbe
  üretip CTU'ya onu verdim. Koli onaylandığında sayacı sıfırlamayı da aynı şekilde yaptım.
- **Alarmdan sonra devam etmek.** Dolumun ortasında acil stop olunca şişe hâlâ valfin altında kalıyor. Bekleme
  adımı hem girişteki hem de zaten dolum noktasındaki şişeyi kabul ediyor, böylece hat o şişeyi atlamadan
  bitiriyor.
- **ST ile Python'u aynı tutmak.** Asıl program `st/` klasöründeki ST kodu. `simulator/filling_line.py` onun
  satır satır kopyası, sadece bilgisayarda çalışabilsin diye var. Birini değiştirirsen diğerini de değiştir ve
  testleri çalıştır.

## Testler

```bash
pip install pytest
python -m pytest -v
```

12 test; zamanlayıcı ve sayıcı bloklarını, 8 şişenin hepsinin dolu ve kapaklı çıktığını, hiçbir şişenin
taşmadığını, her alarmın doğru zamanda geldiğini ve manuel moddaki kilitlemeleri kontrol ediyor. Şimdiye kadar
mantık sadece bu simülatörde test edildi; ST kodu henüz bir PLC derleyicisinden geçmedi.

## Sırada ne var?

OpenPLC ya da CODESYS Visualization ile küçük bir HMI ekranı, üretimi ikiye katlamak için ikinci bir dolum kafası
ve iki yaklaşımı karşılaştırmak için aynı programın ladder versiyonu.

---
*Bu bir öğrenme projesi. Claude adlı yapay zekâ asistanıyla birlikte yazdım ve her parçanın nasıl çalıştığını
öğrenmek için kullanıyorum.*
