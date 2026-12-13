# Changelog

## Unreleased

## 0.3.1 - Hold Fix and Optional Gamepad Shortcuts

- Integrate Wuawydu's optional gamepad shortcuts with an LB modifier, a 1.5-second cooldown and next/previous relative to the actual active plan.
- Fix `NameError: name 'capture' is not defined` in `game_state.py` (missing `import capture`), which stopped the manual hold from being applied; add a regression test.
- Pin the Hold camera ON/OFF switch above the scrolling camera list.

## 0.3.0 - Experimental Preview

- Named the project **Simple Cinematic Camera Mod**.
- Added direct selection of 22 vehicle-cinematic plans: six frame definitions
  and sixteen unique authored clips formerly chosen inside Camera 6.
- Removed contextual availability filtering and transient disappearing rows.
- Added explicit front/rear cabin, seat, hood, side and wide exterior views.
- Resolved the live character's seat attachment separately from shot identity.
- Made Next follow the explicit catalog rather than a random camera group.
- Added an independent English screen panel; Insert remains reserved for Vise.
- Closing the panel hides all mod UI without releasing manual hold.
- Added portable installation/configuration and a reproducible release archive.

### Validation

All 22 entries activated through the live Vise command/native-camera path on
the tested build. Actual clip lookup confirmed front-left -> front-right ->
front-left selection. Python and Luau regression checks are provided in source.
