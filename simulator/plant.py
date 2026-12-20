"""Physical plant model: conveyor, bottles, filling valve, capping cylinder, tank.

Takes the PLC outputs and produces the sensor inputs. Positions are in centimetres.
"""
from dataclasses import dataclass, field

BELT_SPEED = 20.0         # cm/s
INFEED_POS = 0.0
FILLER_POS = 50.0         # Filling valve and capping station at the same spot
OUTFEED_POS = 100.0       # Outfeed sensor
CASE_POS = 102.1          # End of belt: the bottle drops into the case right after the sensor
SENSOR_TOLERANCE = 2.0    # A sensor sees a bottle within ±2 cm
FILL_RATE = 0.25          # Fill fraction per second (0 → 1 in four seconds)
CYLINDER_TIME = 0.6       # Time for the cylinder to travel end to end (s)
BOTTLE_GAP = 1.0          # Seconds after the previous bottle clears before the next one arrives


@dataclass
class Bottle:
    pos: float = INFEED_POS
    fill: float = 0.0
    capped: bool = False


@dataclass
class Plant:
    bottles: list = field(default_factory=list)
    cylinder: float = 0.0            # 0 = up, 1 = down
    tank_litres: float = 50.0
    delivered: list = field(default_factory=list)
    last_bottle_time: float = -999.0
    # Fault scenarios
    cylinder_jammed: bool = False
    level_sensor_broken: bool = False
    belt_jammed: bool = False
    feed_bottles: bool = True

    def _at_filler(self):
        for b in self.bottles:
            if abs(b.pos - FILLER_POS) <= SENSOR_TOLERANCE:
                return b
        return None

    def sensors(self, i):
        """Updates the sensor fields of a PLC Inputs object from the plant state."""
        i.S_INFEED = any(abs(b.pos - INFEED_POS) <= SENSOR_TOLERANCE for b in self.bottles)
        b = self._at_filler()
        i.S_AT_FILLER = b is not None
        i.S_LEVEL = (b is not None and b.fill >= 1.0 and not self.level_sensor_broken)
        i.S_CAPPER_UP = self.cylinder <= 0.02
        i.S_CAPPER_DOWN = self.cylinder >= 0.98
        i.S_OUTFEED = any(abs(b.pos - OUTFEED_POS) <= SENSOR_TOLERANCE for b in self.bottles)
        i.S_TANK_EMPTY = self.tank_litres <= 0.0

    def step(self, q, now: float, dt: float):
        """Advances the plant by dt seconds according to the PLC outputs."""
        # Bottle feed: the infeed gate releases one bottle at a time.
        # (A new bottle doesn't enter until the previous one passes the outfeed sensor,
        #  so an unfilled bottle can never slide under the filler.)
        in_process = any(b.pos < OUTFEED_POS - SENSOR_TOLERANCE for b in self.bottles)
        if self.feed_bottles and not in_process:
            if now - self.last_bottle_time >= BOTTLE_GAP:
                self.bottles.append(Bottle())
                self.last_bottle_time = now
        elif in_process:
            self.last_bottle_time = now

        # Conveyor
        if q.M_CONVEYOR and not self.belt_jammed:
            for b in self.bottles:
                b.pos += BELT_SPEED * dt

        # Filling
        b = self._at_filler()
        if q.V_FILL and b is not None and self.tank_litres > 0:
            amount = FILL_RATE * dt
            b.fill = min(1.2, b.fill + amount)                # Overflows if left open
            self.tank_litres = max(0.0, self.tank_litres - amount * 1.0)

        # Capping cylinder
        if not self.cylinder_jammed:
            target = 1.0 if q.Y_CAPPER_DOWN else 0.0
            move = dt / CYLINDER_TIME
            if self.cylinder < target:
                self.cylinder = min(target, self.cylinder + move)
            else:
                self.cylinder = max(target, self.cylinder - move)
            if self.cylinder >= 0.98 and b is not None:
                b.capped = True

        # Bottles that drop off the end of the belt into the case
        for bt in list(self.bottles):
            if bt.pos >= CASE_POS:
                self.bottles.remove(bt)
                self.delivered.append(bt)
