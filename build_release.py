"""Build the reproducible, allowlisted Windows release. No game files needed."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

from product import NAME, SLUG, VERSION

ROOT = Path(__file__).resolve().parent
RUNTIME_FILES = (
    "README.md", "CHANGELOG.md", "RELEASE_NOTES.md", "THIRD_PARTY_NOTICES.md",
    "product.py", "settings.py", "configure.py", "game_state.py", "capture.py",
    "manual_camera.py", "selection_agent.js", "camera-plans.json", "requirements.txt",
    "config.example.json", "Configure.cmd", "Install-Dependencies.cmd",
    "Launch-Manual.cmd", "Stop-Manual.cmd", "stop_manual.py",
    "scripts/vi_cinematic.luau", "docs/DEVELOPMENT.md",
    "extras/gamepad/vi_cinematic_pad.luau", "extras/gamepad/README.md",
)


def normalized_file(relative: str) -> bytes:
    path = ROOT / relative
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(ROOT):
        raise ValueError(f"Missing or non-ordinary release file: {relative}")
    text = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    if relative.endswith(".cmd"):
        text = text.replace("\n", "\r\n")
    return text.encode("utf-8")


def build(output: Path) -> Path:
    if not re.fullmatch(r"\d+\.\d+\.\d+", VERSION):
        raise ValueError("Release version must be a semantic version")
    files = {relative: normalized_file(relative) for relative in RUNTIME_FILES}
    manifest = {
        "schema": 1, "name": NAME, "version": VERSION, "platform": "windows-x64",
        "title_build": "1.0.2.1",
        "title_sha256": json.loads(files["camera-plans.json"])["build_sha256"],
        "files": {name: hashlib.sha256(data).hexdigest() for name, data in sorted(files.items())},
    }
    files["PACKAGE-MANIFEST.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    output.mkdir(parents=True, exist_ok=True)
    prefix = f"{SLUG}-v{VERSION}"
    archive = output / f"{prefix}-windows-x64.zip"
    with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as package:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(f"{prefix}/{name}", date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            package.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    with archive.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    (output / "SHA256SUMS.txt").write_text(f"{digest}  {archive.name}\n", encoding="utf-8")
    return archive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    archive = build(args.output)
    print(archive)
    print((args.output / "SHA256SUMS.txt").read_text(encoding="utf-8").strip())


if __name__ == "__main__":
    main()
