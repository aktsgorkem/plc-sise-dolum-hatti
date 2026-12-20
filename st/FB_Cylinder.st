(* ============================================================================
   FB_Cylinder : double-acting pneumatic cylinder with end-position sensors
   - EXTEND_CMD TRUE opens the extend valve, FALSE opens the retract valve.
   - If the expected end sensor does not arrive within ALLOWED_TIME, FAULT = TRUE
     (no air pressure, cylinder jammed, or a broken sensor).
   ============================================================================ *)
FUNCTION_BLOCK FB_Cylinder
VAR_INPUT
    EXTEND_CMD    : BOOL;
    SENS_EXTENDED : BOOL;     (* Cylinder at the extended end *)
    SENS_RETRACTED: BOOL;     (* Cylinder at the retracted end *)
    ALLOWED_TIME  : TIME := T#2s;
    RESET         : BOOL;
END_VAR
VAR_OUTPUT
    VALVE_EXTEND  : BOOL;
    VALVE_RETRACT : BOOL;
    EXTENDED      : BOOL;
    RETRACTED     : BOOL;
    FAULT         : BOOL;
END_VAR
VAR
    tWatch : TON;
END_VAR

VALVE_EXTEND  := EXTEND_CMD AND NOT FAULT;
VALVE_RETRACT := NOT EXTEND_CMD;

EXTENDED  := EXTEND_CMD AND SENS_EXTENDED;
RETRACTED := NOT EXTEND_CMD AND SENS_RETRACTED;

(* Command given but the expected end sensor never arrived? *)
tWatch(IN := (EXTEND_CMD AND NOT SENS_EXTENDED) OR (NOT EXTEND_CMD AND NOT SENS_RETRACTED),
       PT := ALLOWED_TIME);

IF tWatch.Q THEN
    FAULT := TRUE;
END_IF;
IF RESET THEN
    FAULT := FALSE;
END_IF;
END_FUNCTION_BLOCK
