# Step Diagram (GRAFCET)

```
        ┌──────────────┐
   ┌───►│  0  IDLE     │◄────────────────────────────────────┐
   │    └──────┬───────┘                                     │
   │           │ RUNNING · AUTO · (S_INFEED + S_AT_FILLER) · /TANK_EMPTY
   │    ┌──────▼───────┐                                     │
   │    │ 10 INFEED    │  M_CONVEYOR                         │
   │    └──────┬───────┘                                     │
   │           │ S_AT_FILLER                                 │
   │    ┌──────▼───────┐                                     │
   │    │ 20 FILL      │  V_FILL                             │
   │    └──────┬───────┘                                     │
   │           │ S_LEVEL                                     │
   │    ┌──────▼───────┐                                     │
   │    │ 25 DRIP      │                                     │
   │    └──────┬───────┘                                     │
   │           │ t ≥ 0.5 s                                   │
   │    ┌──────▼───────┐                                     │
   │    │ 30 CAP DOWN  │  Y_CAPPER_DOWN                      │
   │    └──────┬───────┘                                     │
   │           │ S_CAPPER_DOWN                               │
   │    ┌──────▼───────┐                                     │
   │    │ 35 CAP PRESS │  Y_CAPPER_DOWN                      │
   │    └──────┬───────┘                                     │
   │           │ t ≥ 0.7 s                                   │
   │    ┌──────▼───────┐                                     │
   │    │ 40 CAP UP    │                                     │
   │    └──────┬───────┘                                     │
   │           │ S_CAPPER_UP                                 │
   │    ┌──────▼───────┐                                     │
   │    │ 50 OUTFEED   │  M_CONVEYOR                         │
   │    └──────┬───────┘                                     │
   │           │ S_OUTFEED                                   │
   │    ┌──────▼───────┐                                     │
   │    │ 55 DROP      │  M_CONVEYOR                         │
   │    └──────┬───────┘                                     │
   │           │ /S_OUTFEED   (counter +1)                   │
   │    ┌──────▼───────┐   count < 6                         │
   └────┤ 60 COUNT     ├─────────────────────────────────────┘
        └──────┬───────┘
               │ count = 6
        ┌──────▼───────┐
        │ 70 CASE FULL │  L_CASE_FULL ── CASE_ACK ──► 0
        └──────────────┘

  Alarm in any step ──► 90 ALARM ── RESET (if the cause is gone) ──► 0
```

## Why a step structure?

Each step waits for **exactly one thing**. That means:
- You can see where the line is stuck from `STEP_NO` on the HMI, which makes fault finding easy.
- Timeout alarms are tied to a step ("the fill step took longer than 8 s").
- Outputs are derived from the steps, so why an output is on can be read in a single line.

## Ladder equivalent (step 10 → 20)

```
   STEP=10      S_AT_FILLER
|----[==]-----------| |------------------(MOVE 20 → STEP)-----|

   STEP=10         STEP=50         STEP=55
|----[==]----+------------------------------------(M_CONVEYOR)----|
|            |
|----[==]----+
|   STEP=50  |
|----[==]----+
    STEP=55
```
