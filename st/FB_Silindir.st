(* ============================================================================
   FB_Silindir : Çift etkili pnömatik silindir kontrolü (uç konum sensörlü)
   - ILERI_KOMUT TRUE iken ileri valfi açılır, FALSE iken geri valfi açılır.
   - Komut verildikten sonra IZIN_SURE içinde uç sensörü gelmezse HATA = TRUE.
     (Hava basıncı yok, silindir sıkıştı veya sensör bozuk olabilir.)
   ============================================================================ *)
FUNCTION_BLOCK FB_Silindir
VAR_INPUT
    ILERI_KOMUT : BOOL;
    SENS_ILERI  : BOOL;     (* Silindir ileri uçta *)
    SENS_GERI   : BOOL;     (* Silindir geri uçta *)
    IZIN_SURE   : TIME := T#2s;
    RESET       : BOOL;
END_VAR
VAR_OUTPUT
    VALF_ILERI  : BOOL;
    VALF_GERI   : BOOL;
    ILERIDE     : BOOL;
    GERIDE      : BOOL;
    HATA        : BOOL;
END_VAR
VAR
    tIzleme : TON;
END_VAR

VALF_ILERI := ILERI_KOMUT AND NOT HATA;
VALF_GERI  := NOT ILERI_KOMUT;

ILERIDE := ILERI_KOMUT AND SENS_ILERI;
GERIDE  := NOT ILERI_KOMUT AND SENS_GERI;

(* Komut verildi ama beklenen uç sensörü gelmedi mi? *)
tIzleme(IN := (ILERI_KOMUT AND NOT SENS_ILERI) OR (NOT ILERI_KOMUT AND NOT SENS_GERI),
        PT := IZIN_SURE);

IF tIzleme.Q THEN
    HATA := TRUE;
END_IF;
IF RESET THEN
    HATA := FALSE;
END_IF;
END_FUNCTION_BLOCK
