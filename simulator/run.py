"""Bottle filling line simulator.

Usage:
    python -m simulator.run                 # normal scenario, live view
    python -m simulator.run estop           # another scenario
    python -m simulator.run --list          # list scenarios
    python -m simulator.run normal --speed 5  # 5x faster
    python -m simulator.run normal --quiet  # event log only
"""
import argparse
import sys
import time

from .filling_line import FillingLine, Inputs, STEP_NAME, ALARM_NAME
from .plant import Plant, FILLER_POS, OUTFEED_POS, CASE_POS
from .scenarios import SCENARIOS

SCAN = 0.01      # PLC scan time: 10 ms


def simulate(name, observer=None):
    """Runs a scenario start to finish. observer(t, plc, i, q, plant) is called every scan.
    Returns the event log as a list of (time, text)."""
    sc = SCENARIOS[name]
    plc, i, plant = FillingLine(), Inputs(), Plant()
    events = sorted(sc["events"], key=lambda e: e[0])
    log = []
    prev_step, prev_alarm = None, 0
    t = 0.0
    while t <= sc["duration"]:
        while events and events[0][0] <= t:
            _, text, f = events.pop(0)
            f(i, plant)
            if text:
                log.append((t, f">> {text}"))
        plant.sensors(i)
        q = plc.scan(i, t)
        plant.step(q, t, SCAN)
        if plc.STEP != prev_step:
            log.append((t, f"Step: {STEP_NAME.get(plc.STEP, plc.STEP)}  (produced={q.PRODUCED})"))
            prev_step = plc.STEP
        if q.ALARM_CODE != prev_alarm:
            if q.ALARM_CODE:
                log.append((t, f"!! ALARM {q.ALARM_CODE}: {ALARM_NAME[q.ALARM_CODE]}"))
            else:
                log.append((t, "Alarm cleared"))
            prev_alarm = q.ALARM_CODE
        if observer:
            observer(t, plc, i, q, plant)
        t = round(t + SCAN, 4)
    return log, plc, plant


def draw(t, plc, i, q, plant):
    """Draws the conveyor and the panel in the terminal."""
    width = 56
    belt = ["="] * width
    scale = width / (CASE_POS + 4)
    for b in plant.bottles:
        k = round(b.pos * scale)
        if 0 <= k < width:
            belt[k] = "C" if b.capped else ("F" if b.fill >= 1.0 else ("f" if b.fill > 0 else "o"))
    fi, oi = round(FILLER_POS * scale), round(OUTFEED_POS * scale)
    top = [" "] * width
    top[fi] = "V" if q.V_FILL else "|"
    cyl = [" "] * width
    cyl[fi] = "#" if plant.cylinder > 0.5 else "^"
    top[oi] = "S"
    lamp = lambda on, c: c if on else "."
    lines = [
        f" t = {t:6.2f} s   STEP: {STEP_NAME.get(plc.STEP, plc.STEP):<13} PRODUCED: {q.PRODUCED}/6   TANK: {plant.tank_litres:5.1f}",
        "",
        "   " + "".join(top),
        "   " + "".join(cyl),
        "   " + "".join(belt) + " [CASE]",
        "",
        f" Lamps:   RUNNING[{lamp(q.L_RUNNING, 'G')}]  ALARM[{lamp(q.L_ALARM, 'R')}]  CASE FULL[{lamp(q.L_CASE_FULL, 'Y')}]  HORN[{lamp(q.HORN, '!')}]",
        f" Outputs: Conveyor={int(q.M_CONVEYOR)} Valve={int(q.V_FILL)} CapperDown={int(q.Y_CAPPER_DOWN)}",
        f" Sensors: infeed={int(i.S_INFEED)} filler={int(i.S_AT_FILLER)} level={int(i.S_LEVEL)} "
        f"capUp={int(i.S_CAPPER_UP)} capDown={int(i.S_CAPPER_DOWN)} outfeed={int(i.S_OUTFEED)}",
        f" Alarm: {ALARM_NAME[q.ALARM_CODE]:<26} Mode: {'AUTO' if i.SEL_AUTO else 'MANUAL'}",
        "",
        " Legend: o empty  f filling  F full  C capped  V valve open  # capper down  S outfeed sensor",
    ]
    sys.stdout.write("\x1b[H\x1b[J" + "\n".join(lines) + "\n")
    sys.stdout.flush()


def main(argv=None):
    p = argparse.ArgumentParser(description="PLC bottle filling line simulator")
    p.add_argument("scenario", nargs="?", default="normal")
    p.add_argument("--list", action="store_true", help="list scenarios")
    p.add_argument("--speed", type=float, default=2.0, help="simulation speed (1 = real time)")
    p.add_argument("--quiet", action="store_true", help="no animation, event log only")
    a = p.parse_args(argv)

    if a.list or a.scenario not in SCENARIOS:
        print("Scenarios:")
        for name, s in SCENARIOS.items():
            print(f"  {name:<14} {s['description']}")
        return 0

    observer = None
    if not a.quiet:
        counter = {"n": 0}
        def observer(t, plc, i, q, plant):
            counter["n"] += 1
            if counter["n"] % 5 == 0:               # draw every 50 ms
                draw(t, plc, i, q, plant)
                time.sleep(0.05 / a.speed)

    log, plc, plant = simulate(a.scenario, observer)
    print("\n--- Event log ---")
    for t, m in log:
        print(f"{t:7.2f} s  {m}")
    print(f"\nBottles in the case: {len(plant.delivered)}, "
          f"capped: {sum(b.capped for b in plant.delivered)}, "
          f"full: {sum(b.fill >= 1.0 for b in plant.delivered)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
