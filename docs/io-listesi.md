# Giriş / Çıkış Listesi

Adresler IEC (OpenPLC) gösterimiyle. Siemens S7-1200'de `%IX0.0` → `%I0.0`, `%QX0.0` → `%Q0.0` olur.

## Dijital girişler

| Adres | Değişken | Tip | Açıklama |
|---|---|---|---|
| %IX0.0 | BTN_START | NO buton | Otomatik çalışmayı başlat |
| %IX0.1 | BTN_STOP | **NC** buton | Çevrim sonunda dur |
| %IX0.2 | BTN_RESET | NO buton | Alarmı temizle |
| %IX0.3 | ACIL_STOP | **NC** mantar buton | Anında dur |
| %IX0.4 | SEC_OTOMATIK | 2 konumlu anahtar | 1 = otomatik, 0 = manuel |
| %IX0.5 | BTN_KOLI_ONAY | NO buton | Dolu koli alındı |
| %IX0.6 | MAN_KONVEYOR | NO buton | Manuel: bant |
| %IX0.7 | MAN_VALF | NO buton | Manuel: dolum valfi |
| %IX1.0 | MAN_KAPAK | NO buton | Manuel: kapak silindiri |
| %IX1.1 | S_GIRIS | Fotoelektrik | Girişte şişe var |
| %IX1.2 | S_DOLUM_NOKTASI | Fotoelektrik | Şişe dolum valfinin altında |
| %IX1.3 | S_SEVIYE | Kapasitif | Şişe doldu |
| %IX1.4 | S_KAPAK_YUKARI | Manyetik (reed) | Silindir yukarıda |
| %IX1.5 | S_KAPAK_ASAGI | Manyetik (reed) | Silindir aşağıda |
| %IX1.6 | S_CIKIS | Fotoelektrik | Şişe çıkışta |
| %IX1.7 | S_TANK_BOS | Şamandıra | Tank boş |

## Dijital çıkışlar

| Adres | Değişken | Sürdüğü eleman |
|---|---|---|
| %QX0.0 | M_KONVEYOR | Konveyör motor kontaktörü |
| %QX0.1 | V_DOLUM | Dolum selenoid valfi |
| %QX0.2 | Y_KAPAK_ASAGI | 5/2 yön valfi bobini (yaylı geri dönüş) |
| %QX0.3 | L_CALISIYOR | Yeşil lamba |
| %QX0.4 | L_ALARM | Kırmızı lamba |
| %QX0.5 | L_KOLI_DOLU | Sarı lamba |
| %QX0.6 | KORNA | Korna |

## HMI'ye giden kelimeler

| Adres | Değişken | Anlamı |
|---|---|---|
| %QW0 | URETIM_SAYISI | Koli içindeki şişe sayısı |
| %QW1 | ADIM_NO | Aktif adım (0, 10, 20 … 90) |
| %QW2 | ALARM_KODU | 0 = yok, 1–5 alarm |
