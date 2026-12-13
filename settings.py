"""Portable local paths. Never discovers or launches unrelated game installs."""
from __future__ import annotations

import json
import os
from pathlib import Path


def local_path(value: str, parent: Path) -> Path:
    expanded = Path(os.path.expandvars(value.strip().strip('"'))).expanduser()
    return (expanded if expanded.is_absolute() else parent / expanded).resolve()


def resolve(package_root: Path, values: dict | None = None) -> dict:
    package_root = package_root.resolve()
    if values is None:
        path = package_root / "config.json"
        values = json.loads(path.read_text(encoding="utf-8-sig")) if path.is_file() else {}
    if not isinstance(values, dict):
        raise ValueError("config.json must contain a JSON object")
    runner_name = values.get("runner_executable", "vodka.exe")
    if not isinstance(runner_name, str) or Path(runner_name).name != runner_name or not runner_name.lower().endswith(".exe"):
        raise ValueError("runner_executable must be an executable filename, not a command")
    directory = values.get("runner_directory", "")
    title_value = values.get("title_executable", "")
    if not isinstance(directory, str) or not isinstance(title_value, str):
        raise ValueError("Configured paths must be strings")
    if directory.strip():
        runner_dir = local_path(directory, package_root)
    else:
        # Supported placement: extract the mod folder inside the runner folder.
        candidates = [package_root.parent, package_root]
        runner_dir = next((path for path in candidates if (path / runner_name).is_file()), package_root.parent)
    if title_value.strip():
        title = local_path(title_value, package_root)
    else:
        title = runner_dir / "game_scarlett_master.exe"
        launcher = runner_dir / "launcher-config.json"
        if launcher.is_file():
            try:
                game_dir = json.loads(launcher.read_text(encoding="utf-8-sig")).get("paths", {}).get("gameDir", "")
                if isinstance(game_dir, str) and game_dir.strip():
                    title = local_path(game_dir, runner_dir) / "game_scarlett_master.exe"
            except (OSError, ValueError, AttributeError):
                pass
        if not title.is_file() and (runner_dir / "game" / "game_scarlett_master.exe").is_file():
            title = runner_dir / "game" / "game_scarlett_master.exe"
    return {"runner_directory": runner_dir.resolve(), "runner_executable": (runner_dir / runner_name).resolve(),
            "title_executable": title.resolve()}
