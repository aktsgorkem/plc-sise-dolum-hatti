# PLC Bottle Filling Line

*[Türkçe](README.tr.md)*

A PLC program for a small bottle filling line: a conveyor brings a bottle in, it gets filled, capped,
dropped into a case and counted. I wrote it in IEC 61131-3 Structured Text because I'm learning PLC
programming and wanted something bigger than a start/stop motor circuit. Since I don't have a PLC at home,
the same logic also comes as a Python simulator, so you can run the line and break it on purpose from a terminal.

```
 t =  19.99 s   STEP: DRIP          PRODUCED: 1/6   TANK:  48.0

                             |                          S
                             ^
   =========================F============================== [CASE]

 Lamps:   RUNNING[G]  ALARM[.]  CASE FULL[.]  HORN[.]
 Outputs: Conveyor=0 Valve=0 CapperDown=0
```

## How the line works

1. **Infeed:** the conveyor carries the bottle to the filling station.
2. **Fill:** the valve opens and closes when the level sensor says the bottle is full.
3. **Drip:** half a second of waiting so the last drops from the nozzle land in the bottle.
4. **Cap:** a pneumatic cylinder presses the cap on, holds it for 0.7 s and goes back up.
5. **Outfeed:** the conveyor moves the bottle past the outfeed sensor and it drops into the case.
6. **Count:** after 6 bottles the "case full" lamp comes on and the line waits for the operator.

The whole thing is a step chain (0, 10, 20 … 90). Each step waits for one thing only, which made the logic
much easier to reason about and lets the HMI show exactly where the line is stuck. The diagram is in
[docs/step-diagram.md](docs/step-diagram.md).

## Alarms

| Code | Alarm | How it's detected |
|---|---|---|
| 1 | Emergency stop | Signal from the NC button is lost (so a broken wire also stops the line) |
| 2 | Fill timeout | Bottle not full after 8 s: level sensor broken or valve blocked |
| 3 | Capper cylinder fault | Cylinder didn't reach its end sensor in 2 s: no air or jammed |
| 4 | Tank empty | Tank sensor reports empty during filling |
| 5 | Bottle jam | Conveyor ran for 6 s and the bottle never reached the outfeed |

On an alarm every output switches off, the red lamp flashes and the horn sounds for 3 seconds. Once the cause
is gone, **RESET** clears it and **START** carries on, including a half-filled bottle still at the station.

**STOP** doesn't cut a cycle in half. The line finishes the bottle it's working on and stops at the idle step,
so it never leaves a half-filled bottle behind. The emergency stop is there for stopping right away.

In **manual mode** the conveyor, valve and capper can be driven one by one for maintenance, but the interlocks
stay on: the belt won't move with the capper down, the valve won't open without a bottle, and the capper won't
come down while the belt is moving.

## Running the simulator

Python 3.9+ is enough, no extra libraries needed.

```bash
python -m simulator.run --list            # list scenarios
python -m simulator.run normal            # normal production, live view
python -m simulator.run estop --speed 4   # 4x faster
python -m simulator.run tank_empty --quiet  # event log only
```

| Scenario | What happens |
|---|---|
| `normal` | 8 bottles, the case fills at 6, the operator acknowledges, STOP ends at the end of the cycle |
| `estop` | E-stop during filling, then RESET + START picks up where it left off |
| `capper_jam` | The cylinder loses air: alarm 3, then maintenance + RESET |
| `level_sensor` | Broken sensor, the bottle never reads full: alarm 2 after 8 s |
| `belt_jam` | The belt jams mechanically: alarm 5 |
| `tank_empty` | The tank runs dry on the second bottle: alarm 4 |
| `manual` | Maintenance mode and an attempt to break the interlocks |

You can add your own scenarios in `simulator/scenarios.py`.

To load the ST code into OpenPLC or CODESYS, see [docs/openplc-codesys.md](docs/openplc-codesys.md).
The full I/O list with addresses is in [docs/io-list.md](docs/io-list.md).

## The tricky parts

- **Counting each bottle exactly once.** My first idea was to count when the outfeed sensor turns on, but the
  counter and the step change have to agree on the same scan. I ended up raising a one-scan pulse when the
  bottle *leaves* the sensor and feeding that into the CTU, and clearing the count the same way when the case
  is acknowledged.
- **Resuming after an alarm.** After an e-stop in the middle of filling, the bottle is still under the valve.
  The idle step accepts either a bottle at the infeed or one already at the filler, so the line finishes that
  bottle instead of skipping it.
- **Keeping ST and Python identical.** The real program is the ST code in `st/`. `simulator/filling_line.py` is
  a line-by-line copy of it so it can run on a PC. If you change one, change the other and run the tests.

## Tests

```bash
pip install pytest
python -m pytest -v
```

12 tests check the timer and counter blocks, that all 8 bottles come out full and capped, that nothing
overflows, that each alarm fires at the right time and that the manual interlocks hold. So far the logic has
been tested in this simulator only; the ST code hasn't been through a PLC compiler yet.

## What's next

A small HMI screen in OpenPLC or CODESYS Visualization, a second filling head to double the output,
and a ladder version of the same program to compare the two.

---
*This is a study project. I wrote it together with Claude, an AI assistant, and I'm using it to learn how
each part works.*
