# Development

## Components

- `manual_camera.py`: local backend, checked attachment, session-bound commands.
- `game_state.py`: read-only inspection of the current cinematic node.
- `capture.py`: checked process/memory helpers; optional developer recorder.
- `selection_agent.js`: scoped native selection and manual-hold interception.
- `scripts/vi_cinematic.luau`: independent screen-space UI template.
- `camera-plans.json`: build-bound authored shot hashes and names.
- `settings.py`: portable local configuration, no game-directory scanning.

Internal script/store identifiers retain their original `vi_cinematic` stem
for compatibility. They are not another mod or a second visible menu.

## Checks

No game files or Frida installation are required for the Python unit tests.

```powershell
python tests/run_tests.py
node --check selection_agent.js
```

To also execute both UI harnesses with the official Luau interpreter:

```powershell
python tests/run_tests.py --luau C:/Tools/Luau/luau.exe
```

The harnesses cover explicit catalog rows, unfiltered selection, transient empty
snapshots, keyboard navigation, clean hidden UI, reload behavior and context
exit. Native runtime validation must be repeated when changing engine RVAs,
node layouts, constructors or target build identity.

## Build a release

```powershell
python build_release.py
```

The archive is built from an explicit runtime allowlist, with normalized text,
fixed ZIP timestamps and a per-file manifest. Repeated builds from the same
source produce the same archive. The builder also writes `SHA256SUMS.txt`.
Raw analysis, captures, local configuration, dependencies and logs are excluded.

`config.json` is local-only. Configure a test installation with `Configure.cmd`
or validate an existing configuration without attaching to a process:

```powershell
python configure.py --check
```

The optional recorder and probe are development instrumentation, not part of
the user-facing release workflow. The runtime package does not include bounded
memory experiments or raw investigation output.
