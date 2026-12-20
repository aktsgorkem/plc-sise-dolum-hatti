(* ============================================================================
   BOTTLE FILLING LINE – main program (IEC 61131-3 Structured Text)
   Flow: the conveyor brings a bottle under the filler → the valve opens and
         closes when the level sensor trips → the capping cylinder presses a cap
         → the conveyor moves the bottle out → counter +1 → after 6 bottles the
         case is full and the line waits for the operator.

   Operating modes:
     AUTO   : full cycle, START to run, STOP finishes the current cycle first
     MANUAL : operator drives conveyor, valve and cylinder by button (maintenance)
   E-stop: switches every output off in any mode; only RESET leaves the alarm.
   ============================================================================ *)
PROGRAM FillingLine
VAR_INPUT
    (* Operator panel *)
    BTN_START       : BOOL;   (* %IX0.0  NO *)
    BTN_STOP        : BOOL;   (* %IX0.1  NC: TRUE while not pressed *)
    BTN_RESET       : BOOL;   (* %IX0.2  NO *)
    ESTOP_OK        : BOOL;   (* %IX0.3  NC: TRUE while not pressed *)
    SEL_AUTO        : BOOL;   (* %IX0.4  Key switch: TRUE = auto, FALSE = manual *)
    BTN_CASE_ACK    : BOOL;   (* %IX0.5  Operator removed the full case *)
    (* Manual buttons *)
    MAN_CONVEYOR    : BOOL;   (* %IX0.6 *)
    MAN_VALVE       : BOOL;   (* %IX0.7 *)
    MAN_CAPPER      : BOOL;   (* %IX1.0 *)
    (* Field sensors *)
    S_INFEED        : BOOL;   (* %IX1.1  Bottle at the infeed *)
    S_AT_FILLER     : BOOL;   (* %IX1.2  Bottle under the filling valve *)
    S_LEVEL         : BOOL;   (* %IX1.3  Bottle full (capacitive level sensor) *)
    S_CAPPER_UP     : BOOL;   (* %IX1.4  Capping cylinder up *)
    S_CAPPER_DOWN   : BOOL;   (* %IX1.5  Capping cylinder down *)
    S_OUTFEED       : BOOL;   (* %IX1.6  Bottle at the outfeed sensor *)
    S_TANK_EMPTY    : BOOL;   (* %IX1.7  Supply tank empty *)
END_VAR
VAR_OUTPUT
    M_CONVEYOR      : BOOL;   (* %QX0.0 *)
    V_FILL          : BOOL;   (* %QX0.1 *)
    Y_CAPPER_DOWN   : BOOL;   (* %QX0.2  5/2 valve solenoid *)
    L_RUNNING       : BOOL;   (* %QX0.3  Green lamp *)
    L_ALARM         : BOOL;   (* %QX0.4  Red lamp (flashing) *)
    L_CASE_FULL     : BOOL;   (* %QX0.5  Yellow lamp *)
    HORN            : BOOL;   (* %QX0.6 *)
    PRODUCED        : INT;    (* %QW0    to HMI *)
    STEP_NO         : INT;    (* %QW1    to HMI: active step *)
    ALARM_CODE      : INT;    (* %QW2    0 none, 1 e-stop, 2 fill timeout, 3 capper, 4 tank empty, 5 bottle jam *)
END_VAR
VAR
    (* Steps *)
    STEP            : INT := 0;
    (* 0 IDLE, 10 INFEED, 20 FILL, 25 DRIP, 30 CAP_DOWN, 35 CAP_PRESS,
       40 CAP_UP, 50 OUTFEED, 55 DROP_TO_CASE, 60 COUNT, 70 CASE_FULL, 90 ALARM *)
    RUNNING         : BOOL;
    STOP_REQUEST    : BOOL;

    tStep           : TON;      (* Time spent in the current step *)
    tFillTimeout    : TON;
    tTransport      : TON;
    tFlash          : TON;
    flash           : BOOL;
    ctBottles       : CTU;
    Capper          : FB_Cylinder;
    rtStart         : R_TRIG;
    rtReset         : R_TRIG;
    rtCaseAck       : R_TRIG;
    PREV_STEP       : INT;
    countPulse      : BOOL;     (* TRUE in the scan where a bottle has left the line *)
    clearCount      : BOOL;     (* TRUE in the scan where the case is acknowledged *)
END_VAR
VAR CONSTANT
    CASE_SIZE       : INT  := 6;
    FILL_MAX        : TIME := T#8s;
    DRIP_TIME       : TIME := T#500ms;
    PRESS_TIME      : TIME := T#700ms;
    TRANSPORT_MAX   : TIME := T#6s;
END_VAR

(* ---------------------------------------------------------------- edges *)
rtStart(CLK := BTN_START);
rtReset(CLK := BTN_RESET);
rtCaseAck(CLK := BTN_CASE_ACK);

(* ---------------------------------------------------------------- 1 Hz flasher *)
tFlash(IN := NOT tFlash.Q, PT := T#500ms);
IF tFlash.Q THEN flash := NOT flash; END_IF;

(* ---------------------------------------------------------------- step timer
   Resets whenever the step changes, so it measures "time in this step" *)
tStep(IN := (STEP = PREV_STEP), PT := T#1h);
PREV_STEP := STEP;

(* ---------------------------------------------------------------- capping cylinder *)
Capper(EXTEND_CMD := Y_CAPPER_DOWN, SENS_EXTENDED := S_CAPPER_DOWN, SENS_RETRACTED := S_CAPPER_UP,
       ALLOWED_TIME := T#2s, RESET := rtReset.Q);

(* ================================================================ ALARMS *)
IF NOT ESTOP_OK THEN
    ALARM_CODE := 1;
ELSIF Capper.FAULT THEN
    ALARM_CODE := 3;
ELSIF S_TANK_EMPTY AND (STEP = 20) THEN
    ALARM_CODE := 4;
END_IF;

tFillTimeout(IN := (STEP = 20), PT := FILL_MAX);
IF tFillTimeout.Q THEN ALARM_CODE := 2; END_IF;

tTransport(IN := (STEP = 10 OR STEP = 50 OR STEP = 55) AND SEL_AUTO, PT := TRANSPORT_MAX);
IF tTransport.Q AND (STEP = 50 OR STEP = 55) THEN ALARM_CODE := 5; END_IF;   (* never reached the outfeed = jam *)

IF ALARM_CODE <> 0 AND STEP <> 90 THEN
    STEP := 90;
END_IF;

(* ================================================================ RUN COMMAND *)
IF SEL_AUTO THEN
    IF rtStart.Q AND ALARM_CODE = 0 THEN
        RUNNING := TRUE;
        STOP_REQUEST := FALSE;
    END_IF;
    IF NOT BTN_STOP THEN
        STOP_REQUEST := TRUE;          (* The cycle is not cut short; the line stops in IDLE *)
    END_IF;
ELSE
    RUNNING := FALSE;
    IF STEP <> 90 THEN STEP := 0; END_IF;   (* Switching to manual cancels the auto cycle *)
END_IF;

(* ================================================================ STEPS (auto) *)
countPulse := FALSE;
clearCount := FALSE;
CASE STEP OF
    0: (* IDLE *)
        IF STOP_REQUEST THEN
            RUNNING := FALSE;
            STOP_REQUEST := FALSE;
        END_IF;
        (* Start with a bottle at the infeed, or one left half-filled under the filler after an alarm *)
        IF RUNNING AND SEL_AUTO AND (S_INFEED OR S_AT_FILLER) AND NOT S_TANK_EMPTY THEN
            STEP := 10;
        END_IF;

    10: (* INFEED: move the bottle under the filler *)
        IF S_AT_FILLER THEN STEP := 20; END_IF;
        IF tTransport.Q THEN STEP := 0; END_IF;     (* The bottle never arrived: start over *)

    20: (* FILL *)
        IF S_LEVEL THEN STEP := 25; END_IF;

    25: (* DRIP: short wait after the valve closes *)
        IF tStep.ET >= DRIP_TIME THEN STEP := 30; END_IF;

    30: (* CAP_DOWN *)
        IF Capper.EXTENDED THEN STEP := 35; END_IF;

    35: (* CAP_PRESS: hold the cap down *)
        IF tStep.ET >= PRESS_TIME THEN STEP := 40; END_IF;

    40: (* CAP_UP *)
        IF Capper.RETRACTED THEN STEP := 50; END_IF;

    50: (* OUTFEED: carry the bottle to the outfeed sensor *)
        IF S_OUTFEED THEN STEP := 55; END_IF;

    55: (* DROP_TO_CASE: keep the belt running until the bottle passes the sensor *)
        IF NOT S_OUTFEED THEN
            countPulse := TRUE;         (* The counter adds one in this scan *)
            STEP := 60;
        END_IF;

    60: (* COUNT: look at the new counter value (counted in the previous scan) *)
        IF ctBottles.Q THEN STEP := 70; ELSE STEP := 0; END_IF;

    70: (* CASE_FULL: wait until the operator swaps the case *)
        IF rtCaseAck.Q THEN
            clearCount := TRUE;
            STEP := 0;
        END_IF;

    90: (* ALARM: leave only with RESET and only once the cause is gone *)
        RUNNING := FALSE;
        IF rtReset.Q AND ESTOP_OK AND NOT Capper.FAULT THEN
            ALARM_CODE := 0;
            STEP := 0;
        END_IF;
END_CASE;

(* Counter: CU counts on the rising edge *)
ctBottles(CU := countPulse, RESET := clearCount, PV := CASE_SIZE);

(* ================================================================ OUTPUTS *)
IF STEP = 90 OR NOT ESTOP_OK THEN
    (* Safe state: everything off, capper up *)
    M_CONVEYOR    := FALSE;
    V_FILL        := FALSE;
    Y_CAPPER_DOWN := FALSE;
ELSIF SEL_AUTO THEN
    M_CONVEYOR    := (STEP = 10) OR (STEP = 50) OR (STEP = 55);
    V_FILL        := (STEP = 20) AND S_AT_FILLER;
    Y_CAPPER_DOWN := (STEP = 30) OR (STEP = 35);
ELSE
    (* MANUAL: interlocks still apply *)
    M_CONVEYOR    := MAN_CONVEYOR AND Capper.RETRACTED;            (* Belt can't run with the capper down *)
    V_FILL        := MAN_VALVE AND S_AT_FILLER AND NOT M_CONVEYOR;
    Y_CAPPER_DOWN := MAN_CAPPER AND NOT M_CONVEYOR;
END_IF;

L_RUNNING   := RUNNING;
L_ALARM     := (STEP = 90) AND flash;
L_CASE_FULL := (STEP = 70);
HORN        := (STEP = 90) AND (tStep.ET < T#3s);              (* Horn for 3 s on an alarm *)
PRODUCED    := ctBottles.CV;
STEP_NO     := STEP;
END_PROGRAM
