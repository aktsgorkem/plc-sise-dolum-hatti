# I/O List

Addresses use IEC (OpenPLC) notation. On a Siemens S7-1200, `%IX0.0` becomes `%I0.0` and `%QX0.0` becomes `%Q0.0`.

## Digital inputs

| Address | Variable | Type | Description |
|---|---|---|---|
| %IX0.0 | BTN_START | NO button | Start automatic operation |
| %IX0.1 | BTN_STOP | **NC** button | Stop at the end of the cycle |
| %IX0.2 | BTN_RESET | NO button | Clear the alarm |
| %IX0.3 | ESTOP_OK | **NC** mushroom button | Stop immediately |
| %IX0.4 | SEL_AUTO | 2-position switch | 1 = auto, 0 = manual |
| %IX0.5 | BTN_CASE_ACK | NO button | Full case removed |
| %IX0.6 | MAN_CONVEYOR | NO button | Manual: conveyor |
| %IX0.7 | MAN_VALVE | NO button | Manual: filling valve |
| %IX1.0 | MAN_CAPPER | NO button | Manual: capping cylinder |
| %IX1.1 | S_INFEED | Photoelectric | Bottle at the infeed |
| %IX1.2 | S_AT_FILLER | Photoelectric | Bottle under the filling valve |
| %IX1.3 | S_LEVEL | Capacitive | Bottle full |
| %IX1.4 | S_CAPPER_UP | Magnetic (reed) | Cylinder up |
| %IX1.5 | S_CAPPER_DOWN | Magnetic (reed) | Cylinder down |
| %IX1.6 | S_OUTFEED | Photoelectric | Bottle at the outfeed |
| %IX1.7 | S_TANK_EMPTY | Float switch | Tank empty |

## Digital outputs

| Address | Variable | Drives |
|---|---|---|
| %QX0.0 | M_CONVEYOR | Conveyor motor contactor |
| %QX0.1 | V_FILL | Filling solenoid valve |
| %QX0.2 | Y_CAPPER_DOWN | 5/2 directional valve coil (spring return) |
| %QX0.3 | L_RUNNING | Green lamp |
| %QX0.4 | L_ALARM | Red lamp |
| %QX0.5 | L_CASE_FULL | Yellow lamp |
| %QX0.6 | HORN | Horn |

## Words sent to the HMI

| Address | Variable | Meaning |
|---|---|---|
| %QW0 | PRODUCED | Bottles in the current case |
| %QW1 | STEP_NO | Active step (0, 10, 20 … 90) |
| %QW2 | ALARM_CODE | 0 = none, 1–5 alarm |
