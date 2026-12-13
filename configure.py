"""Configure a local install or check paths without attaching to the game."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

from product import NAME, VERSION
from settings import local_path, resolve

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Read and validate the current configuration; do not write files")
    parser.add_argument("--runner-directory")
    parser.add_argument("--title-executable")
    args = parser.parse_args()
    if sys.version_info < (3, 11) or struct.calcsize("P") != 8:
        parser.error("64-bit Python 3.11 or newer is required")
    print(f"{NAME} v{VERSION}")
    if args.check:
        paths = resolve(ROOT)
    else:
        old = resolve(ROOT)
        runner = args.runner_directory or input(f"Runner directory [{old['runner_directory']}]: ").strip() or str(old["runner_directory"])
        runner_dir = local_path(runner, ROOT)
        inferred = resolve(ROOT, {"runner_directory": str(runner_dir)})
        title = args.title_executable or input(f"Game executable [{inferred['title_executable']}]: ").strip() or str(inferred["title_executable"])
        values = {"runner_directory": str(runner_dir), "runner_executable": "vodka.exe", "title_executable": str(local_path(title, ROOT))}
        paths = resolve(ROOT, values)
        for key in ("runner_executable", "title_executable"):
            if not paths[key].is_file():
                parser.error(f"File not found: {paths[key]}")
        (ROOT / "config.json").write_text(json.dumps(values, indent=2), encoding="utf-8")
        print("Saved config.json. This file is local and is not included in releases.")
    for key, path in paths.items():
        print(f"{key}: {path}")
    if not paths["runner_executable"].is_file() or not (paths["runner_directory"] / "vise_core.dll").is_file():
        parser.error("Runner or Vise not found. Run Configure.cmd and select your Vise-enabled runner.")
    if not paths["title_executable"].is_file():
        parser.error("Title executable not found. Run Configure.cmd.")
    from capture import TITLE_SHA256
    with paths["title_executable"].open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest != TITLE_SHA256:
        parser.error("Unsupported title build: SHA-256 does not match 1.0.2.1")
    print("Configuration and title build verified. No process was modified.")


if __name__ == "__main__":
    main()
