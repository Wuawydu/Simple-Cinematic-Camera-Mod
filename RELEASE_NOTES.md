# Simple Cinematic Camera Mod v0.3.0

**Experimental Windows x64 preview.**

## Included

- Direct selection of **22 individual vehicle-cinematic plans**.
- Six ordinary cinematic frame definitions and sixteen unique named clips
  previously selected internally by Camera 6.
- Cabin front/rear, seat, hood, side and wide exterior views.
- Persistent, unfiltered plan list and manual hold; no random group reroll.
- Independent English UI with no mod HUD when its panel is closed.
- Portable path configuration, installation scripts and clean shutdown.

## Controls

| Shortcut | Action |
| --- | --- |
| Ctrl+Alt+Home | Open/close the camera panel |
| Up/Down, Enter | Choose and activate an exact plan |
| Backspace | Close the panel, keeping camera hold active |
| Ctrl+Alt+Page Up | Toggle manual hold |
| Ctrl+Alt+Page Down | Next exact plan |

Insert remains reserved for Vise.

## Requirements and installation

Windows x64, **64-bit Python 3.11+**, **Vise 0.5.0**, and the supported title
build **1.0.2.1** are required. The current backend is a Python/Frida helper,
not a standalone ASI. Only the Vodka 0.7.0 DLSS5 Ultra Lab combination was
tested live. Other runner combinations are not claimed as supported.

1. Extract the mod folder inside the Vise-enabled runner folder.
2. Run `Install-Dependencies.cmd` once.
3. If paths are not detected, run `Configure.cmd`.
4. Run `Launch-Manual.cmd`, then launch the game normally.
5. In a vehicle, enter the game's cinematic mode and open the mod panel.

Use `Stop-Manual.cmd` for clean shutdown. Closing the menu does not stop hold.

## Validation and scope

All **22/22 entries** completed native activation in the tested session.
Observed clip hashes confirmed exact front-left -> front-right -> front-left
selection. This is not a claim that every shot frames every vehicle model
equally well. Missing engine objects are reported and retried; no row is hidden
by a contextual availability probe.

The archive contains only this mod's code, catalog and documentation. Dependencies
are installed separately. No game files, captures, personal paths, logs or
development runtime are bundled. Verify the ZIP with `SHA256SUMS.txt`.
