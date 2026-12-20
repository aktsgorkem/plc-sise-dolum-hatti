# ST Kodunu PLC Ortamına Yükleme

## OpenPLC Editor (ücretsiz)

1. OpenPLC Editor'ü kur ve **File → New Project** ile boş proje aç.
2. Sol panelde **Add → Function Block**, adı `FB_Silindir`, dili **ST** seç. `st/FB_Silindir.st`
   içindeki değişkenleri değişken tablosuna, gövdeyi (VAR bloklarından sonraki kısım) kod alanına yapıştır.
3. Aynısını `DolumHatti` için **Program** olarak yap.
4. Değişken tablosunda `VAR_INPUT` / `VAR_OUTPUT` olanlara **Location** sütununa adreslerini yaz
   (`%IX0.0` gibi, `docs/io-listesi.md`'de).
5. **Resource / Configuration** kısmında görev (task) süresini 10 ms yap ve programı ona bağla.
6. Simülasyonu başlat, değişkenleri sağ tıklayıp **Force** ile değiştirerek sensörleri taklit et.

## CODESYS

1. Yeni **Standard Project**, cihaz olarak **CODESYS Control Win V3** seç.
2. `PLC_PRG` yerine `DolumHatti` adında bir POU (Program, ST) ekle, `FB_Silindir`'i Function Block olarak ekle.
3. Kodları yapıştır. **Task Configuration → MainTask**'a `DolumHatti`'yı ekle, aralığı `T#10MS` yap.
4. **Online → Simulation** işaretle, **Login** ve **Start**. Watch penceresinden girişleri değiştir.

## Olası derleme farkları

- `VAR CONSTANT` desteklenmiyorsa normal `VAR` yap.
- Bazı ortamlar `TIME` karşılaştırmasında `tAdim.ET >= T#500ms` yerine `TIME_TO_DINT` dönüşümü ister.
- CODESYS'te `CTU` girişi `RESET`, bazı eski sürümlerde `R` adındadır.
- `VAR_INPUT` / `VAR_OUTPUT` olarak tanımlanan program değişkenleri bazı ortamlarda doğrudan
  adreslenemez; o durumda bunları `VAR` içine alıp `AT %IX0.0` ile adresle:
  `BTN_START AT %IX0.0 : BOOL;`
