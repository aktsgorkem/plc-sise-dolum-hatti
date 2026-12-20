"""Line-by-line Python port of st/FillingLine.st and st/FB_Cylinder.st.

Purpose: run and test the ST logic on a PC without PLC software. If you change
the ST file, make the same change here and run the tests.
"""
from dataclasses import dataclass, field
from .iec import TON, R_TRIG, CTU

# Step numbers (same as the CASE in ST)
IDLE, INFEED, FILL, DRIP = 0, 10, 20, 25
CAP_DOWN, CAP_PRESS, CAP_UP = 30, 35, 40
OUTFEED, DROP_TO_CASE, COUNT, CASE_FULL, ALARM = 50, 55, 60, 70, 90

STEP_NAME = {
    IDLE: "IDLE", INFEED: "INFEED", FILL: "FILL", DRIP: "DRIP",
    CAP_DOWN: "CAP DOWN", CAP_PRESS: "CAP PRESS", CAP_UP: "CAP UP",
    OUTFEED: "OUTFEED", DROP_TO_CASE: "DROP TO CASE", COUNT: "COUNT", CASE_FULL: "CASE FULL", ALARM: "ALARM",
}

ALARM_NAME = {
    0: "-", 1: "EMERGENCY STOP", 2: "FILL TIMEOUT", 3: "CAPPER CYLINDER FAULT",
    4: "TANK EMPTY", 5: "BOTTLE JAM",
}

CASE_SIZE = 6
FILL_MAX = 8.0
DRIP_TIME = 0.5
PRESS_TIME = 0.7
TRANSPORT_MAX = 6.0


@dataclass
class Inputs:
    BTN_START: bool = False
    BTN_STOP: bool = True          # NC
    BTN_RESET: bool = False
    ESTOP_OK: bool = True          # NC
    SEL_AUTO: bool = True
    BTN_CASE_ACK: bool = False
    MAN_CONVEYOR: bool = False
    MAN_VALVE: bool = False
    MAN_CAPPER: bool = False
    S_INFEED: bool = False
    S_AT_FILLER: bool = False
    S_LEVEL: bool = False
    S_CAPPER_UP: bool = True
    S_CAPPER_DOWN: bool = False
    S_OUTFEED: bool = False
    S_TANK_EMPTY: bool = False


@dataclass
class Outputs:
    M_CONVEYOR: bool = False
    V_FILL: bool = False
    Y_CAPPER_DOWN: bool = False
    L_RUNNING: bool = False
    L_ALARM: bool = False
    L_CASE_FULL: bool = False
    HORN: bool = False
    PRODUCED: int = 0
    STEP_NO: int = 0
    ALARM_CODE: int = 0


class FB_Cylinder:
    def __init__(self):
        self.tWatch = TON()
        self.VALVE_EXTEND = self.VALVE_RETRACT = False
        self.EXTENDED = self.RETRACTED = False
        self.FAULT = False

    def __call__(self, EXTEND_CMD, SENS_EXTENDED, SENS_RETRACTED, ALLOWED_TIME, RESET, now):
        self.VALVE_EXTEND = EXTEND_CMD and not self.FAULT
        self.VALVE_RETRACT = not EXTEND_CMD
        self.EXTENDED = EXTEND_CMD and SENS_EXTENDED
        self.RETRACTED = (not EXTEND_CMD) and SENS_RETRACTED
        self.tWatch((EXTEND_CMD and not SENS_EXTENDED) or (not EXTEND_CMD and not SENS_RETRACTED),
                    ALLOWED_TIME, now)
        if self.tWatch.Q:
            self.FAULT = True
        if RESET:
            self.FAULT = False


@dataclass
class FillingLine:
    q: Outputs = field(default_factory=Outputs)
    STEP: int = IDLE
    RUNNING: bool = False
    STOP_REQUEST: bool = False
    PREV_STEP: int = IDLE
    flash: bool = False

    def __post_init__(self):
        self.tStep, self.tFillTimeout, self.tTransport, self.tFlash = TON(), TON(), TON(), TON()
        self.ctBottles = CTU()
        self.Capper = FB_Cylinder()
        self.rtStart, self.rtReset, self.rtCaseAck = R_TRIG(), R_TRIG(), R_TRIG()

    def scan(self, i: Inputs, now: float) -> Outputs:
        """One PLC scan, in the same order as the ST program."""
        q = self.q
        self.rtStart(i.BTN_START)
        self.rtReset(i.BTN_RESET)
        self.rtCaseAck(i.BTN_CASE_ACK)

        self.tFlash(not self.tFlash.Q, 0.5, now)
        if self.tFlash.Q:
            self.flash = not self.flash

        self.tStep(self.STEP == self.PREV_STEP, 3600, now)
        self.PREV_STEP = self.STEP

        self.Capper(q.Y_CAPPER_DOWN, i.S_CAPPER_DOWN, i.S_CAPPER_UP, 2.0, self.rtReset.Q, now)

        # ---------------- Alarms
        if not i.ESTOP_OK:
            q.ALARM_CODE = 1
        elif self.Capper.FAULT:
            q.ALARM_CODE = 3
        elif i.S_TANK_EMPTY and self.STEP == FILL:
            q.ALARM_CODE = 4

        self.tFillTimeout(self.STEP == FILL, FILL_MAX, now)
        if self.tFillTimeout.Q:
            q.ALARM_CODE = 2

        self.tTransport(self.STEP in (INFEED, OUTFEED, DROP_TO_CASE) and i.SEL_AUTO, TRANSPORT_MAX, now)
        if self.tTransport.Q and self.STEP in (OUTFEED, DROP_TO_CASE):
            q.ALARM_CODE = 5

        if q.ALARM_CODE != 0 and self.STEP != ALARM:
            self.STEP = ALARM

        # ---------------- Run command
        if i.SEL_AUTO:
            if self.rtStart.Q and q.ALARM_CODE == 0:
                self.RUNNING = True
                self.STOP_REQUEST = False
            if not i.BTN_STOP:
                self.STOP_REQUEST = True
        else:
            self.RUNNING = False
            if self.STEP != ALARM:
                self.STEP = IDLE

        # ---------------- Steps
        count_pulse = False
        clear_count = False
        s = self.STEP
        if s == IDLE:
            if self.STOP_REQUEST:
                self.RUNNING = False
                self.STOP_REQUEST = False
            if self.RUNNING and i.SEL_AUTO and (i.S_INFEED or i.S_AT_FILLER) and not i.S_TANK_EMPTY:
                self.STEP = INFEED
        elif s == INFEED:
            if i.S_AT_FILLER:
                self.STEP = FILL
            if self.tTransport.Q:
                self.STEP = IDLE
        elif s == FILL:
            if i.S_LEVEL:
                self.STEP = DRIP
        elif s == DRIP:
            if self.tStep.ET >= DRIP_TIME:
                self.STEP = CAP_DOWN
        elif s == CAP_DOWN:
            if self.Capper.EXTENDED:
                self.STEP = CAP_PRESS
        elif s == CAP_PRESS:
            if self.tStep.ET >= PRESS_TIME:
                self.STEP = CAP_UP
        elif s == CAP_UP:
            if self.Capper.RETRACTED:
                self.STEP = OUTFEED
        elif s == OUTFEED:
            if i.S_OUTFEED:
                self.STEP = DROP_TO_CASE
        elif s == DROP_TO_CASE:
            if not i.S_OUTFEED:
                count_pulse = True
                self.STEP = COUNT
        elif s == COUNT:
            self.STEP = CASE_FULL if self.ctBottles.Q else IDLE
        elif s == CASE_FULL:
            if self.rtCaseAck.Q:
                clear_count = True
                self.STEP = IDLE
        elif s == ALARM:
            self.RUNNING = False
            if self.rtReset.Q and i.ESTOP_OK and not self.Capper.FAULT:
                q.ALARM_CODE = 0
                self.STEP = IDLE

        self.ctBottles(count_pulse, clear_count, CASE_SIZE)

        # ---------------- Outputs
        if self.STEP == ALARM or not i.ESTOP_OK:
            q.M_CONVEYOR = q.V_FILL = q.Y_CAPPER_DOWN = False
        elif i.SEL_AUTO:
            q.M_CONVEYOR = self.STEP in (INFEED, OUTFEED, DROP_TO_CASE)
            q.V_FILL = self.STEP == FILL and i.S_AT_FILLER
            q.Y_CAPPER_DOWN = self.STEP in (CAP_DOWN, CAP_PRESS)
        else:
            q.M_CONVEYOR = i.MAN_CONVEYOR and self.Capper.RETRACTED
            q.V_FILL = i.MAN_VALVE and i.S_AT_FILLER and not q.M_CONVEYOR
            q.Y_CAPPER_DOWN = i.MAN_CAPPER and not q.M_CONVEYOR

        q.L_RUNNING = self.RUNNING
        q.L_ALARM = self.STEP == ALARM and self.flash
        q.L_CASE_FULL = self.STEP == CASE_FULL
        q.HORN = self.STEP == ALARM and self.tStep.ET < 3.0
        q.PRODUCED = self.ctBottles.CV
        q.STEP_NO = self.STEP
        return q
