"""Tests for the filling line logic:  python -m pytest -v"""
from simulator.run import simulate
from simulator.filling_line import FillingLine, Inputs, ALARM, IDLE
from simulator.iec import TON, R_TRIG, CTU


# ---------------------------------------------------------------- IEC blocks
def test_ton_delay():
    t = TON()
    assert not t(True, 2.0, 0.0)
    assert not t(True, 2.0, 1.99)
    assert t(True, 2.0, 2.0)
    assert not t(False, 2.0, 2.1) and t.ET == 0


def test_r_trig_single_scan():
    r = R_TRIG()
    assert r(True) and not r(True) and not r(False) and r(True)


def test_ctu_counts_on_edge():
    c = CTU()
    for _ in range(5):
        c(True, False, 3)           # held TRUE -> counts only once
    assert c.CV == 1
    c(False, False, 3); c(True, False, 3); c(False, False, 3); c(True, False, 3)
    assert c.CV == 3 and c.Q
    c(False, True, 3)
    assert c.CV == 0 and not c.Q


# ---------------------------------------------------------------- scenarios
def test_normal_production_and_case():
    log, plc, plant = simulate("normal")
    text = [m for _, m in log]
    assert any("CASE FULL" in m and "produced=6" in m for m in text)
    assert len(plant.delivered) == 8
    assert all(b.capped and b.fill >= 1.0 for b in plant.delivered), "An unfilled or uncapped bottle came out"
    assert plc.STEP == IDLE and not plc.RUNNING, "After STOP the line should stop at the end of the cycle"


def test_no_bottle_overflows():
    _, _, plant = simulate("normal")
    assert all(b.fill < 1.1 for b in plant.delivered)


def test_estop_then_resume():
    log, plc, plant = simulate("estop")
    text = [m for _, m in log]
    assert "!! ALARM 1: EMERGENCY STOP" in text
    assert "Alarm cleared" in text
    assert len(plant.delivered) >= 2


def test_outputs_off_on_estop():
    plc, i = FillingLine(), Inputs()
    i.BTN_START = True; plc.scan(i, 0.0); i.BTN_START = False
    i.S_AT_FILLER = True
    for k in range(1, 50):
        q = plc.scan(i, k * 0.01)
    i.ESTOP_OK = False
    q = plc.scan(i, 0.6)
    assert not (q.M_CONVEYOR or q.V_FILL or q.Y_CAPPER_DOWN)
    assert plc.STEP == ALARM


def test_capper_cylinder_alarm():
    log, plc, _ = simulate("capper_jam")
    assert any("ALARM 3" in m for _, m in log)
    assert plc.STEP != ALARM, "After maintenance + RESET the line should leave the alarm step"


def test_fill_timeout():
    log, plc, _ = simulate("level_sensor")
    alarm = [t for t, m in log if "ALARM 2" in m]
    fill = [t for t, m in log if "Step: FILL" in m]
    assert alarm and abs((alarm[0] - fill[0]) - 8.0) < 0.05


def test_belt_jam_alarm():
    log, _, _ = simulate("belt_jam")
    assert any("ALARM 5" in m for _, m in log)


def test_tank_empty_alarm():
    log, _, _ = simulate("tank_empty")
    assert any("ALARM 4" in m for _, m in log)


def test_manual_interlocks():
    rec = []
    def watch(t, plc, i, q, plant):
        rec.append((t, q.M_CONVEYOR, q.Y_CAPPER_DOWN, q.V_FILL, i.S_AT_FILLER))
    simulate("manual", watch)
    assert any(r[1] for r in rec if 0.6 < r[0] < 3.0), "Manual conveyor should run"
    assert not any(r[1] and r[2] for r in rec), "The conveyor must never run with the capper down"
    assert not any(r[3] and not r[4] for r in rec), "The valve must not open without a bottle"
