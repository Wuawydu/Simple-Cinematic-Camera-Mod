# Simple Cinematic Camera Mod

> **About this fork.** This is a community fork of
> [embrayage/Simple-Cinematic-Camera-Mod](https://github.com/embrayage/Simple-Cinematic-Camera-Mod).
> **All credit for the mod belongs to its author, embrayage**, who kindly agreed
> to this fork. Thank you for making the mod and for sharing it!
>
> What this fork changes, and nothing else:
> 1. **Bug fix:** `game_state.py` was missing `import capture`, which made the
>    backend print `name 'capture' is not defined` and skip the manual-hold step.
> 2. **Optional extra:** [extras/gamepad](./extras/gamepad/vi_cinematic_pad.luau),
>    a separate gamepad-shortcut script. The mod's own files are not modified by it.
>
> Both changes are small and are offered back to the original project. If the
> author prefers a different approach, the fork will follow it. The upstream
> project currently ships no license file, so this fork adds none and grants no
> extra rights; please follow the author's wishes for any reuse.

**v0.3.0 - Experimental Preview**

Manual control of GTA VI vehicle-cinematic shots using Vise and a local
Python/Frida backend. Keep the game's real camera motion, choose an exact shot,
and decide when to change it. This is **not** a freecam replacement.

## Features

- **22 directly selectable plans**: six cinematic frame definitions and sixteen
  unique authored clips formerly chosen internally by Camera 6.
- Named cabin front/rear, seat, hood, side and wide exterior views.
- Fixed, unfiltered catalog: entries do not disappear after availability checks.
- Exact selection instead of rerolling a camera group. Next follows this list.
- Independent English screen panel. Insert remains reserved for Vise.
- Closing the panel hides **all** mod UI without releasing manual hold.
- Checked build identity and clean shutdown of the runtime hooks.

## Requirements

| Component | Requirement |
| --- | --- |
| OS | Windows x64 |
| Python | **64-bit Python 3.11 or newer** |
| Vise | **0.5.0** in the runner installation |
| Title | Xbox Series build **1.0.2.1**, exact supported SHA-256 |
| Python dependency | Frida **17.31.1**, installed separately |
| Live-tested runner | Vodka **0.7.0 DLSS5 Ultra Lab** |

Only that runner/title combination has been tested live. This release is a
Python/Frida helper with a Vise Luau UI, **not a standalone ASI**. Other title
builds are rejected. The supported title fingerprint is:

```text
e95020b2fa4a721db3df59fdecf75621730ac559d8835252f6c3b658d5a08993
```

## Installation

1. Extract the release ZIP's mod folder **inside your Vise-enabled runner folder**:

   ```text
   Runner/
     vodka.exe
     vise_core.dll
     launcher-config.json
     Simple-Cinematic-Camera-Mod-v0.3.0/
       Launch-Manual.cmd
       Install-Dependencies.cmd
       ...
   ```

2. Run [Install-Dependencies.cmd](./Install-Dependencies.cmd) once. It downloads
   the pinned Frida package into the mod's own `.runtime` folder.
3. Paths are detected from the parent runner folder and its launcher config.
   If detection fails, run [Configure.cmd](./Configure.cmd) to choose the runner
   directory and `game_scarlett_master.exe`. You may instead copy
   [config.example.json](./config.example.json) to `config.json` and fill it in.
4. Run [Launch-Manual.cmd](./Launch-Manual.cmd), then launch the game normally.
   Starting the mod after the game is already open also works.
5. Enter the game's cinematic mode in a vehicle, then open the camera panel.

The mod starts with manual hold **off**. Select a plan to activate and hold it.
Do not launch a second backend while one is already running.

If `python` is not your preferred interpreter, set `SCCM_PYTHON` to the full path
of your 64-bit Python executable before running the launchers.

## Controls

| Shortcut | Action |
| --- | --- |
| **Ctrl+Alt+Home** | Open/close the camera panel |
| **Up / Down** | Navigate the exact plan list |
| **Enter** | Select and hold the highlighted plan |
| **Backspace** | Close the panel, preserving manual hold |
| **Ctrl+Alt+Page Up** | Toggle manual hold / automatic behavior |
| **Ctrl+Alt+Page Down** | Next exact plan |
| **Insert** | Vise only |

The panel uses keyboard navigation, not mouse clicks. The runner's F5-F10
shortcuts are deliberately not used. There is no mod HUD when the panel closes.
The **Hold camera** ON/OFF switch is pinned at the top, above the scrolling plans.

## Optional gamepad shortcuts

[extras/gamepad/vi_cinematic_pad.luau](./extras/gamepad/vi_cinematic_pad.luau) is a
small, separate Vise script (not in the release archive) that lets a gamepad
drive the mod: hold the modifier (default **R3**) and tap **D-pad Right** (next
plan), **D-pad Left** (previous plan) or **D-pad Down** (toggle manual hold).
Copy it into the same Vise `scripts` folder as the generated
`vi_cinematic.luau`; delete it to remove it. Buttons are configurable at the top
of the file. Vise scripts cannot consume input, so the buttons still reach the
game; pick ones that do nothing in vehicle-cinematic mode. Note that the game
itself switches cinematic cameras when R3 is pressed, so it may change the
camera when R3 is released; set `MODIFIER_BUTTON` to another button if that
bothers you (the shoulder buttons are avoided because they open game menus).
Wait about a second between taps: a new request replaces one still being prepared.

## Stop and uninstall

Run [Stop-Manual.cmd](./Stop-Manual.cmd) for a clean shutdown. Closing the game
also ends the backend. Do not terminate Python directly if you want its normal
cleanup to run.

To uninstall, stop the mod, close the game, and remove the mod folder plus its
generated `scripts/vi_cinematic.luau` and `scripts/.data/vi_cinematic.json` from
the runner folder. Do not remove any Vise or other-mod files.

## How selection works

The catalog in [camera-plans.json](./camera-plans.json) identifies individual
frame definitions and named clips, not random camera groups. The actor's seat
attachment is resolved separately, allowing passenger-side camera plans to be
requested even while the player occupies the driver's seat.

A Vise UI sends session-bound commands to the backend. A scoped in-process
Frida agent invokes the engine's own camera-node lifecycle on its camera update
thread. It temporarily intercepts engine code in memory and removes those
interceptions on clean shutdown. No executable files, shared camera definitions,
saves, graphics settings or other mods are replaced.

Contextual availability is not a menu filter or selection veto. The engine must
still construct a real, correctly typed camera object; transient construction
failures are retried and reported without hiding the entry. Framing depends on
the current vehicle and character. This is the decoded vehicle-cinematic
catalog, not a catalog of unrelated mission or cutscene cameras.

## Validation

All **22/22 plans** completed the live Vise-command/native-activation path on
the tested build. An independent clip observer confirmed front-left ->
front-right -> front-left lookup of the exact requested assets. This does not
assert identical framing on every vehicle model.

See [development and tests](./docs/DEVELOPMENT.md),
[release notes](./RELEASE_NOTES.md) and [third-party notices](./THIRD_PARTY_NOTICES.md).
The release ZIP contains no game files, personal configuration, captures, logs,
Frida runtime, Vise binaries or Python runtime.
