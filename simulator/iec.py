"""Python equivalents of the IEC 61131-3 standard function blocks.

Like on a PLC, they are called once per scan. Time comes from the simulation's
virtual clock (seconds), so tests don't have to wait in real time.
"""


class TON:
    """On-delay timer: Q goes TRUE PT seconds after IN goes TRUE."""

    def __init__(self):
        self.Q = False
        self.ET = 0.0
        self._start = None

    def __call__(self, IN: bool, PT: float, now: float):
        if IN:
            if self._start is None:
                self._start = now
            self.ET = min(now - self._start, PT)
            self.Q = self.ET >= PT
        else:
            self._start = None
            self.ET = 0.0
            self.Q = False
        return self.Q


class R_TRIG:
    """Rising edge: Q is TRUE for exactly one scan when CLK goes FALSE→TRUE."""

    def __init__(self):
        self.Q = False
        self._prev = False

    def __call__(self, CLK: bool):
        self.Q = CLK and not self._prev
        self._prev = CLK
        return self.Q


class CTU:
    """Up counter: CV increases on each rising edge of CU, Q is TRUE when CV >= PV."""

    def __init__(self):
        self.CV = 0
        self.Q = False
        self._prev = False

    def __call__(self, CU: bool, RESET: bool, PV: int):
        if RESET:
            self.CV = 0
        elif CU and not self._prev:
            self.CV += 1
        self._prev = CU
        self.Q = self.CV >= PV
        return self.Q
