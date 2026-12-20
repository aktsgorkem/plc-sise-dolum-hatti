# Loading the ST Code into a PLC Environment

## OpenPLC Editor (free)

1. Install OpenPLC Editor and create an empty project with **File → New Project**.
2. In the left panel choose **Add → Function Block**, name it `FB_Cylinder` and pick **ST** as the language.
   Paste the variables from `st/FB_Cylinder.st` into the variable table and the body (everything after the
   VAR blocks) into the code area.
3. Do the same for `FillingLine`, as a **Program**.
4. In the variable table, fill in the **Location** column for every `VAR_INPUT` / `VAR_OUTPUT`
   (like `%IX0.0`, listed in `docs/io-list.md`).
5. Under **Resource / Configuration**, set the task interval to 10 ms and attach the program to it.
6. Start the simulation and right-click variables to **Force** them, which stands in for the sensors.

## CODESYS

1. New **Standard Project**, with **CODESYS Control Win V3** as the device.
2. Instead of `PLC_PRG`, add a POU called `FillingLine` (Program, ST), and add `FB_Cylinder` as a Function Block.
3. Paste the code. Add `FillingLine` to **Task Configuration → MainTask** and set the interval to `T#10MS`.
4. Tick **Online → Simulation**, then **Login** and **Start**. Change inputs from the Watch window.

## Possible compiler differences

- If `VAR CONSTANT` isn't supported, make it a normal `VAR`.
- Some environments want a `TIME_TO_DINT` conversion instead of comparing `tStep.ET >= T#500ms` directly.
- In CODESYS the `CTU` input is called `RESET`; in some older versions it's `R`.
- Some environments don't let you address program variables declared as `VAR_INPUT` / `VAR_OUTPUT`
  directly. In that case move them into `VAR` and address them with `AT %IX0.0`:
  `BTN_START AT %IX0.0 : BOOL;`
