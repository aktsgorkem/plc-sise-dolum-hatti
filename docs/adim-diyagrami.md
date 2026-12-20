# Adım Diyagramı (GRAFCET)

```
        ┌──────────────┐
   ┌───►│  0  BEKLE    │◄────────────────────────────────────┐
   │    └──────┬───────┘                                     │
   │           │ CALISMA · OTOMATIK · (S_GIRIS + S_DOLUM) · /TANK_BOS
   │    ┌──────▼───────┐                                     │
   │    │ 10 SISE GETIR│  M_KONVEYOR                         │
   │    └──────┬───────┘                                     │
   │           │ S_DOLUM_NOKTASI                             │
   │    ┌──────▼───────┐                                     │
   │    │ 20 DOLUM     │  V_DOLUM                            │
   │    └──────┬───────┘                                     │
   │           │ S_SEVIYE                                    │
   │    ┌──────▼───────┐                                     │
   │    │ 25 DAMLAMA   │                                     │
   │    └──────┬───────┘                                     │
   │           │ t ≥ 0.5 s                                   │
   │    ┌──────▼───────┐                                     │
   │    │ 30 KAPAK IN  │  Y_KAPAK_ASAGI                      │
   │    └──────┬───────┘                                     │
   │           │ S_KAPAK_ASAGI                               │
   │    ┌──────▼───────┐                                     │
   │    │ 35 BASKI     │  Y_KAPAK_ASAGI                      │
   │    └──────┬───────┘                                     │
   │           │ t ≥ 0.7 s                                   │
   │    ┌──────▼───────┐                                     │
   │    │ 40 KAPAK KALK│                                     │
   │    └──────┬───────┘                                     │
   │           │ S_KAPAK_YUKARI                              │
   │    ┌──────▼───────┐                                     │
   │    │ 50 CIKIS     │  M_KONVEYOR                         │
   │    └──────┬───────┘                                     │
   │           │ S_CIKIS                                     │
   │    ┌──────▼───────┐                                     │
   │    │ 55 AKTAR     │  M_KONVEYOR                         │
   │    └──────┬───────┘                                     │
   │           │ /S_CIKIS   (sayıcı +1)                      │
   │    ┌──────▼───────┐   sayı < 6                          │
   └────┤ 60 SAY       ├─────────────────────────────────────┘
        └──────┬───────┘
               │ sayı = 6
        ┌──────▼───────┐
        │ 70 KOLI DOLU │  L_KOLI_DOLU ── KOLI_ONAY ──► 0
        └──────────────┘

  Herhangi bir adımda alarm ──► 90 ALARM ── RESET (sebep yoksa) ──► 0
```

## Neden adım (step) yapısı?

Her adımda sadece **tek bir şey beklenir**. Bu sayede:
- Hangi adımda takıldığı HMI'de `ADIM_NO`'dan görülür (arıza bulmak kolaylaşır).
- Zaman aşımı alarmları adım bazında kurulur ("dolum adımı 8 sn'den uzun sürdü").
- Çıkışlar adımlardan türetilir, bir çıkışın neden açık olduğu tek satırda okunur.

## Ladder karşılığı (adım 10 → 20 geçişi)

```
   ADIM=10      S_DOLUM_NOKTASI
|----[==]-----------| |------------------(MOVE 20 → ADIM)----|

   ADIM=10         ADIM=50         ADIM=55
|----[==]----+------------------------------------(M_KONVEYOR)----|
|            |
|----[==]----+
|   ADIM=50  |
|----[==]----+
    ADIM=55
```
