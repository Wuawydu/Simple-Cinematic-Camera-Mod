# Third-party dependencies

No game files, runner binaries, Vise binaries, Python runtime or Frida runtime
are included in the release archive.

- [Vise](https://github.com/letilav0/VISE) supplies the required mod runtime and
  documented Luau input, storage, UI drawing and checked memory-read APIs.
- [Frida](https://github.com/frida/frida) supplies in-process instrumentation.
  The pinned Python package is installed separately from PyPI using
  `Install-Dependencies.cmd`. Consult its upstream distribution for its license
  and notices.
- [Luau](https://github.com/luau-lang/luau) is used for the UI and for optional
  developer tests. Its interpreter is not bundled.

These names identify dependencies; no endorsement is implied. Their upstream
licenses and notices apply to their respective distributions.
