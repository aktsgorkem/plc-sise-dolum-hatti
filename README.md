# PLC Şişe Dolum Hattı

Bir şişeyi konveyörle getirip **dolduran, kapağını kapatan, koliye aktaran ve sayan** otomatik
üretim hattının PLC programı. IEC 61131-3 **Structured Text (ST)** ile yazıldı; aynı mantık
bilgisayarda canlı izleyebileceğin bir **Python simülatörüyle** birlikte geliyor.
PLC'n veya lisanslı yazılımın olmasa bile hattı çalıştırıp arızaları deneyebilirsin.

```
 t =  19.99 s   ADIM: DAMLAMA        URETIM: 1/6   TANK:  48.0

                             |                         S
                             ^
   ============================D=========================== [KOLI]

 Lambalar: CALISIYOR[Y]  ALARM[.]  KOLI DOLU[.]  KORNA[.]
 Cikislar: Konveyor=0 Valf=0 KapakAsagi=0
```

## Hat ne yapıyor?

1. **SİŞE GETİR:** Konveyör girişteki şişeyi dolum istasyonuna taşır.
2. **DOLUM:** Valf açılır, seviye sensörü "doldu" deyince kapanır.
3. **DAMLAMA:** 0.5 sn bekler (valfin ucundaki damlalar şişeye düşsün).
4. **KAPAK İN → BASKI → KALK:** Pnömatik silindir kapağı bastırır, 0.7 sn tutar, kalkar.
5. **ÇIKIŞ → KOLİYE AKTAR:** Konveyör şişeyi çıkış sensöründen geçirip koliye düşürür.
6. **SAY:** Sayıcı bir artar. 6 şişede **koli dolu** lambası yanar, operatör onaylayana kadar hat bekler.

## Güvenlik ve alarmlar

| Kod | Alarm | Nasıl algılanır |
|---|---|---|
| 1 | Acil stop | NC butondan sinyal kesildi (kablo kopsa da durur) |
| 2 | Dolum zaman aşımı | 8 sn'de şişe dolmadı → seviye sensörü bozuk veya valf tıkalı |
| 3 | Kapak silindiri hatası | Silindir 2 sn'de uç sensörüne varmadı → hava yok / sıkıştı |
| 4 | Tank boş | Dolum sırasında tank sensörü boş dedi |
| 5 | Şişe sıkıştı | Konveyör 6 sn çalıştığı hâlde şişe çıkışa varmadı |

Alarmda bütün çıkışlar kapanır, kırmızı lamba yanıp söner, korna 3 sn öter. Sebep ortadan kalkınca
**RESET** ile temizlenir, **START** ile devam edilir (yarım kalan şişe istasyondaysa oradan devam eder).

**STOP** çevrimi yarıda kesmez: elindeki şişeyi bitirip bekleme adımında durur (gerçek hatlarda da böyledir,
yarım dolmuş şişe bırakmamak için). Anında durdurmak için acil stop kullanılır.

**Manuel mod** (bakım): konveyör, valf ve kapak tek tek butonla sürülür, ama kilitlemeler devam eder:
kapak aşağıdayken bant dönmez, şişe yokken valf açılmaz, bant dönerken kapak inmez.

## Klasörler

```
st/
├── DolumHatti.st     → ana program (adım zinciri, alarmlar, çıkışlar)
└── FB_Silindir.st    → uç sensörlü silindir fonksiyon bloğu (hata izlemeli)
simulator/
├── iec.py            → TON, R_TRIG, CTU bloklarının Python karşılığı
├── dolum_hatti.py    → ST programının satır satır Python karşılığı
├── tesis.py          → fiziksel model: bant, şişeler, valf, silindir, tank
├── senaryolar.py     → hazır senaryolar (normal üretim ve 6 arıza)
└── calistir.py       → canlı terminal görünümü
tests/test_hat.py     → 12 otomatik test
docs/
├── io-listesi.md     → bütün giriş/çıkışlar ve adresleri
├── adim-diyagrami.md → GRAFCET (adım-geçiş) diyagramı ve ladder karşılığı
└── openplc-codesys.md → ST kodunu gerçek PLC ortamına yükleme
```

## Simülatörü çalıştırma

Python 3.9+ yeterli, ek kütüphane gerekmez.

```bash
python -m simulator.calistir --liste           # senaryoları göster
python -m simulator.calistir normal            # normal üretim, canlı
python -m simulator.calistir acil_stop --hiz 4 # 4 kat hızlı
python -m simulator.calistir tank_bos --sessiz # sadece olay günlüğü
```

| Senaryo | Ne olur |
|---|---|
| `normal` | 8 şişe üretilir, 6'da koli dolar, operatör onaylar, STOP ile çevrim sonunda durur |
| `acil_stop` | Dolum sırasında acil stop, sonra RESET + START ile kaldığı yerden devam |
| `kapak_sikisti` | Silindir havasız kalır → alarm 3, bakım + RESET |
| `seviye_sensoru` | Sensör bozuk, şişe dolmuyor görünür → 8 sn sonra alarm 2 |
| `bant_sikisti` | Bant mekanik sıkışır → alarm 5 |
| `tank_bos` | Tank ikinci şişede biter → alarm 4 |
| `manuel` | Bakım modu ve kilitleme denemesi |

Kendi senaryonu `simulator/senaryolar.py`'ye ekleyebilirsin.

## Testler

```bash
pip install pytest
python -m pytest -v
```

Testler; zamanlayıcı ve sayıcı davranışını, 8 şişenin hepsinin dolu ve kapaklı çıktığını,
hiçbir şişenin taşmadığını, her alarmın doğru sürede geldiğini ve manuel moddaki kilitlemeleri kontrol eder.

## ST ile Python neden ayrı?

PLC programın asıl hali `st/` klasöründeki ST kodu. Python dosyası onun aynısı, sadece bilgisayarda
çalışabilsin diye çevrildi. **ST'de bir şey değiştirirsen `simulator/dolum_hatti.py`'de de değiştir**,
sonra testleri çalıştır: değişikliğin bir şeyi bozup bozmadığını hemen görürsün.

ST kodu bir PLC derleyicisinde derlenmedi. OpenPLC veya CODESYS'e yüklerken hata çıkarsa
`docs/openplc-codesys.md`'deki notlara bak.
