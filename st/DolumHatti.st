(* ============================================================================
   ŞİŞE DOLUM HATTI – Ana program (IEC 61131-3 Structured Text)
   Akış: Konveyör şişeyi dolum noktasına getirir → valf açılır, seviye sensörü
         görünce kapanır → kapak silindiri iner-kalkar → konveyör şişeyi çıkışa
         taşır → sayaç artar → 6 şişede koli dolu, operatör onayı beklenir.

   Çalışma modları:
     OTOMATIK : Tam çevrim, START ile başlar, STOP ile çevrim sonunda durur
     MANUEL   : Operatör konveyör, valf ve silindiri tek tek butonla sürer (bakım)
   Acil stop: her modda bütün çıkışları anında kapatır, sadece RESET ile çıkılır.
   ============================================================================ *)
PROGRAM DolumHatti
VAR_INPUT
    (* Operatör paneli *)
    BTN_START       : BOOL;   (* %IX0.0  NO *)
    BTN_STOP        : BOOL;   (* %IX0.1  NC: basılı değilken TRUE *)
    BTN_RESET       : BOOL;   (* %IX0.2  NO *)
    ACIL_STOP       : BOOL;   (* %IX0.3  NC: basılı değilken TRUE *)
    SEC_OTOMATIK    : BOOL;   (* %IX0.4  Anahtar: TRUE = otomatik, FALSE = manuel *)
    BTN_KOLI_ONAY   : BOOL;   (* %IX0.5  Operatör dolu koliyi aldı *)
    (* Manuel butonlar *)
    MAN_KONVEYOR    : BOOL;   (* %IX0.6 *)
    MAN_VALF        : BOOL;   (* %IX0.7 *)
    MAN_KAPAK       : BOOL;   (* %IX1.0 *)
    (* Saha sensörleri *)
    S_GIRIS         : BOOL;   (* %IX1.1  Girişte şişe var *)
    S_DOLUM_NOKTASI : BOOL;   (* %IX1.2  Şişe dolum valfinin altında *)
    S_SEVIYE        : BOOL;   (* %IX1.3  Şişe doldu (kapasitif seviye sensörü) *)
    S_KAPAK_YUKARI  : BOOL;   (* %IX1.4  Kapak silindiri yukarıda *)
    S_KAPAK_ASAGI   : BOOL;   (* %IX1.5  Kapak silindiri aşağıda *)
    S_CIKIS         : BOOL;   (* %IX1.6  Şişe çıkışa ulaştı *)
    S_TANK_BOS      : BOOL;   (* %IX1.7  Ana tankta sıvı bitti *)
END_VAR
VAR_OUTPUT
    M_KONVEYOR      : BOOL;   (* %QX0.0 *)
    V_DOLUM         : BOOL;   (* %QX0.1 *)
    Y_KAPAK_ASAGI   : BOOL;   (* %QX0.2  5/2 valf bobini *)
    L_CALISIYOR     : BOOL;   (* %QX0.3  Yeşil lamba *)
    L_ALARM         : BOOL;   (* %QX0.4  Kırmızı lamba (yanıp söner) *)
    L_KOLI_DOLU     : BOOL;   (* %QX0.5  Sarı lamba *)
    KORNA           : BOOL;   (* %QX0.6 *)
    URETIM_SAYISI   : INT;    (* %QW0    HMI'ye *)
    ADIM_NO         : INT;    (* %QW1    HMI'ye: aktif adım *)
    ALARM_KODU      : INT;    (* %QW2    0 yok, 1 acil, 2 dolum zaman aşımı, 3 kapak, 4 tank boş, 5 şişe sıkıştı *)
END_VAR
VAR
    (* Adımlar *)
    ADIM            : INT := 0;
    (* 0 BEKLE, 10 SISE_GETIR, 20 DOLUM, 25 DAMLAMA, 30 KAPAK_IN, 35 KAPAK_BASKI,
       40 KAPAK_KALK, 50 CIKIS, 55 KOLIYE_AKTAR, 60 SAY, 70 KOLI_BEKLE, 90 ALARM *)
    CALISMA         : BOOL;
    DURMA_ISTEGI    : BOOL;

    tAdim           : TON;      (* Adım içi zaman *)
    tDolumAsimi     : TON;
    tTasimaAsimi    : TON;
    tFlas           : TON;
    flas            : BOOL;
    ctSise          : CTU;
    Kapak           : FB_Silindir;
    rtStart         : R_TRIG;
    rtReset         : R_TRIG;
    rtKoliOnay      : R_TRIG;
    ONCEKI_ADIM     : INT;
    sayDarbe        : BOOL;     (* Şişe çıkışa ulaştığı taramada TRUE *)
    koliSifirla     : BOOL;     (* Koli onaylandığı taramada TRUE *)
END_VAR
VAR CONSTANT
    KOLI_KAPASITE   : INT  := 6;
    DOLUM_MAKS      : TIME := T#8s;
    DAMLAMA_SURE    : TIME := T#500ms;
    BASKI_SURE      : TIME := T#700ms;
    TASIMA_MAKS     : TIME := T#6s;
END_VAR

(* ---------------------------------------------------------------- kenarlar *)
rtStart(CLK := BTN_START);
rtReset(CLK := BTN_RESET);
rtKoliOnay(CLK := BTN_KOLI_ONAY);

(* ---------------------------------------------------------------- flaşör 1 Hz *)
tFlas(IN := NOT tFlas.Q, PT := T#500ms);
IF tFlas.Q THEN flas := NOT flas; END_IF;

(* ---------------------------------------------------------------- adım zamanlayıcısı
   Adım her değiştiğinde sıfırlanır, böylece "bu adımda ne kadar kaldık" ölçülür *)
tAdim(IN := (ADIM = ONCEKI_ADIM), PT := T#1h);
ONCEKI_ADIM := ADIM;

(* ---------------------------------------------------------------- kapak silindiri *)
Kapak(ILERI_KOMUT := Y_KAPAK_ASAGI, SENS_ILERI := S_KAPAK_ASAGI, SENS_GERI := S_KAPAK_YUKARI,
      IZIN_SURE := T#2s, RESET := rtReset.Q);

(* ================================================================ ALARMLAR *)
IF NOT ACIL_STOP THEN
    ALARM_KODU := 1;
ELSIF Kapak.HATA THEN
    ALARM_KODU := 3;
ELSIF S_TANK_BOS AND (ADIM = 20) THEN
    ALARM_KODU := 4;
END_IF;

tDolumAsimi(IN := (ADIM = 20), PT := DOLUM_MAKS);
IF tDolumAsimi.Q THEN ALARM_KODU := 2; END_IF;

tTasimaAsimi(IN := (ADIM = 10 OR ADIM = 50 OR ADIM = 55) AND SEC_OTOMATIK, PT := TASIMA_MAKS);
IF tTasimaAsimi.Q AND (ADIM = 50 OR ADIM = 55) THEN ALARM_KODU := 5; END_IF;   (* çıkışa varamadı = sıkıştı *)

IF ALARM_KODU <> 0 AND ADIM <> 90 THEN
    ADIM := 90;
END_IF;

(* ================================================================ ÇALIŞMA KOMUTU *)
IF SEC_OTOMATIK THEN
    IF rtStart.Q AND ALARM_KODU = 0 THEN
        CALISMA := TRUE;
        DURMA_ISTEGI := FALSE;
    END_IF;
    IF NOT BTN_STOP THEN
        DURMA_ISTEGI := TRUE;          (* Çevrim yarıda kesilmez, bekleme adımında durulur *)
    END_IF;
ELSE
    CALISMA := FALSE;
    IF ADIM <> 90 THEN ADIM := 0; END_IF;   (* Manuele geçince otomatik çevrim iptal *)
END_IF;

(* ================================================================ ADIMLAR (otomatik) *)
sayDarbe    := FALSE;
koliSifirla := FALSE;
CASE ADIM OF
    0: (* BEKLE *)
        IF DURMA_ISTEGI THEN
            CALISMA := FALSE;
            DURMA_ISTEGI := FALSE;
        END_IF;
        (* Girişte şişe varsa ya da alarmdan sonra istasyonda yarım kalmış şişe varsa başla *)
        IF CALISMA AND SEC_OTOMATIK AND (S_GIRIS OR S_DOLUM_NOKTASI) AND NOT S_TANK_BOS THEN
            ADIM := 10;
        END_IF;

    10: (* SISE_GETIR: dolum noktasına kadar taşı *)
        IF S_DOLUM_NOKTASI THEN ADIM := 20; END_IF;
        IF tTasimaAsimi.Q THEN ADIM := 0; END_IF;   (* Girişteki şişe gelmedi: başa dön *)

    20: (* DOLUM *)
        IF S_SEVIYE THEN ADIM := 25; END_IF;

    25: (* DAMLAMA: valf kapandıktan sonra kısa bekleme *)
        IF tAdim.ET >= DAMLAMA_SURE THEN ADIM := 30; END_IF;

    30: (* KAPAK_IN *)
        IF Kapak.ILERIDE THEN ADIM := 35; END_IF;

    35: (* KAPAK_BASKI: kapağı sıkıştır *)
        IF tAdim.ET >= BASKI_SURE THEN ADIM := 40; END_IF;

    40: (* KAPAK_KALK *)
        IF Kapak.GERIDE THEN ADIM := 50; END_IF;

    50: (* CIKIS: şişeyi çıkış sensörüne kadar taşı *)
        IF S_CIKIS THEN ADIM := 55; END_IF;

    55: (* KOLIYE_AKTAR: şişe sensörü geçip koliye düşene kadar bant devam *)
        IF NOT S_CIKIS THEN
            sayDarbe := TRUE;           (* Sayıcı bu taramada bir artar *)
            ADIM := 60;
        END_IF;

    60: (* SAY: sayıcının yeni değerine bakılır (bir önceki taramada sayıldı) *)
        IF ctSise.Q THEN ADIM := 70; ELSE ADIM := 0; END_IF;

    70: (* KOLI_BEKLE: operatör koliyi değiştirene kadar *)
        IF rtKoliOnay.Q THEN
            koliSifirla := TRUE;
            ADIM := 0;
        END_IF;

    90: (* ALARM: sadece RESET ile, alarm sebebi ortadan kalkmışsa çıkılır *)
        CALISMA := FALSE;
        IF rtReset.Q AND ACIL_STOP AND NOT Kapak.HATA THEN
            ALARM_KODU := 0;
            ADIM := 0;
        END_IF;
END_CASE;

(* Sayıcı: CU yükselen kenarda bir artar *)
ctSise(CU := sayDarbe, RESET := koliSifirla, PV := KOLI_KAPASITE);

(* ================================================================ ÇIKIŞLAR *)
IF ADIM = 90 OR NOT ACIL_STOP THEN
    (* Güvenli durum: her şey kapalı, kapak yukarı *)
    M_KONVEYOR    := FALSE;
    V_DOLUM       := FALSE;
    Y_KAPAK_ASAGI := FALSE;
ELSIF SEC_OTOMATIK THEN
    M_KONVEYOR    := (ADIM = 10) OR (ADIM = 50) OR (ADIM = 55);
    V_DOLUM       := (ADIM = 20) AND S_DOLUM_NOKTASI;
    Y_KAPAK_ASAGI := (ADIM = 30) OR (ADIM = 35);
ELSE
    (* MANUEL: kilitlemeler hâlâ geçerli *)
    M_KONVEYOR    := MAN_KONVEYOR AND Kapak.GERIDE;            (* Kapak aşağıdayken bant dönmez *)
    V_DOLUM       := MAN_VALF AND S_DOLUM_NOKTASI AND NOT M_KONVEYOR;
    Y_KAPAK_ASAGI := MAN_KAPAK AND NOT M_KONVEYOR;
END_IF;

L_CALISIYOR   := CALISMA;
L_ALARM       := (ADIM = 90) AND flas;
L_KOLI_DOLU   := (ADIM = 70);
KORNA         := (ADIM = 90) AND (tAdim.ET < T#3s);            (* Alarmda 3 sn korna *)
URETIM_SAYISI := ctSise.CV;
ADIM_NO       := ADIM;
END_PROGRAM
