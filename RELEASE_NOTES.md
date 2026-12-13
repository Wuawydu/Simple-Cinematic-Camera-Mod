# Simple Cinematic Camera Mod v0.3.1

**Experimental Windows x64 preview - hold fix and optional gamepad controls.**

## Fixed

- Fix missing `import capture` in `game_state.py`, which caused
  `Command unavailable: name 'capture' is not defined` and prevented the Python
  hold inspector from applying manual hold. Thanks to **Wuawydu** for the fix.
- Add functional regression tests that call the real inspector, rather than
  mocking it away.

## UI and optional controller support

- Pin **Hold camera - ON/OFF** at the top, above the scrolling plan list.
- Include Wuawydu's optional gamepad addon in `extras/gamepad`:
  - **LB + D-pad Right**: next exact plan and hold it.
  - **LB + D-pad Left**: previous exact plan and hold it.
  - **LB + D-pad Down**: toggle manual hold.
- Next/previous follow the actual active plan, including keyboard selections.
- Buttons and a 1.5-second minimum cooldown are configurable. R3 and D-pad Up
  are deliberately avoided. Input still reaches the game; wait for a camera
  change to finish before tapping again.

The addon is **opt-in**: copy `extras/gamepad/vi_cinematic_pad.luau` into the
runner's Vise `scripts` folder, beside the generated `vi_cinematic.luau`.
It is not enabled automatically. Version 0.3.1's updated main UI is required.

## Keyboard controls

| Shortcut | Action |
| --- | --- |
| Ctrl+Alt+Home | Open/close the camera panel |
| Up/Down, Enter | Choose and activate an exact plan |
| Backspace | Close the panel, preserving manual hold |
| Ctrl+Alt+Page Up | Toggle manual hold |
| Ctrl+Alt+Page Down | Next exact plan |

Insert remains reserved for Vise. Closing the panel hides all mod UI without
releasing the camera. The unfiltered 22-plan catalog is unchanged.

## Upgrade from v0.3.0

1. Stop the old backend with its `Stop-Manual.cmd`.
2. Extract the new mod folder inside the Vise-enabled runner folder.
3. Run the new `Install-Dependencies.cmd`; copy your local `config.json` from
   the old mod folder if you had custom paths, or run `Configure.cmd`.
4. Run the new `Launch-Manual.cmd`, then launch the game normally.
5. Install the optional gamepad script separately if desired.

No game files, captures, personal configuration, logs or dependency runtimes
are bundled. Verify the archive using `SHA256SUMS.txt`.

## Requirements and validation

Windows x64, **64-bit Python 3.11+**, **Vise 0.5.0**, Frida **17.31.1**, and the
supported title build **1.0.2.1** are required. The live-tested runner remains
Vodka **0.7.0 DLSS5 Ultra Lab**. This is a Python/Frida helper, not a standalone ASI.

**26 Python tests and three official Luau interpreter harnesses pass.** The
controller checks are simulated behavioral checks; this release does not claim
new hardware testing of every controller mapping. The existing 22-plan live
activation evidence still applies to the unchanged native selector.

The four original contribution commits are preserved and Wuawydu is credited.
