from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

import build_report


EXPORT_NAMES = {
    "markdown": "AI_Development_Status_latest.md",
    "json": "AI_Development_Status_latest.json",
    "manifest": "AI_Development_Status_sync_manifest.json",
}


def detect_drive_desktop() -> list[str]:
    candidates: list[Path] = []
    configured = os.environ.get("GOOGLE_DRIVE_SYNC_DIR")
    if configured:
        candidates.append(Path(configured))
    candidates.extend(
        [
            Path.home() / "Google Drive",
            Path.home() / "My Drive",
            Path.home() / "マイドライブ",
        ]
    )
    if os.name == "nt":
        for letter in "DEFGHIJKLMNOPQRSTUVWXYZ":
            root = Path(f"{letter}:\\")
            if root.exists():
                candidates.extend(root / name for name in ("My Drive", "マイドライブ"))
    unique: list[str] = []
    for candidate in candidates:
        if candidate.is_dir():
            resolved = str(candidate.resolve())
            if resolved not in unique:
                unique.append(resolved)
    return unique


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def assert_text_sanitized(text: str) -> None:
    findings = [name for name, pattern in build_report.SECRET_PATTERNS.items() if pattern.search(text)]
    if findings:
        raise ValueError(f"Potential secrets detected in generated report: {', '.join(findings)}")


def verify_semantic_match(snapshot: dict[str, Any], markdown: str, exported_json: dict[str, Any]) -> None:
    if exported_json != snapshot:
        raise ValueError("JSON export differs from the canonical sanitized snapshot")
    required = [snapshot["updated_at"]]
    for system in snapshot["systems"]:
        required.extend(
            [
                system["name"],
                system["phase"],
                system["savepoint"],
                system["gate"],
                *system["hold"],
            ]
        )
    missing = [value for value in required if value not in markdown]
    if missing:
        raise ValueError(f"Markdown is missing {len(missing)} snapshot values")


def prepare_export(output: Path) -> dict[str, Any]:
    snapshot = json.loads(build_report.SNAPSHOT.read_text(encoding="utf-8"))
    build_report.assert_sanitized(snapshot)
    markdown = build_report.build(snapshot)
    json_text = json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n"
    assert_text_sanitized(markdown)
    assert_text_sanitized(json_text)
    verify_semantic_match(snapshot, markdown, json.loads(json_text))

    output.mkdir(parents=True, exist_ok=True)
    payloads = {
        EXPORT_NAMES["markdown"]: markdown.encode("utf-8"),
        EXPORT_NAMES["json"]: json_text.encode("utf-8"),
    }
    for name, payload in payloads.items():
        (output / name).write_bytes(payload)

    manifest = {
        "schema_version": "1.0",
        "report_updated_at": snapshot["updated_at"],
        "exported_at": datetime.now().astimezone().isoformat(timespec="seconds"),
        "source": "status_snapshot.json",
        "semantic_match": True,
        "sanitized": True,
        "files": {name: {"sha256": sha256(payload), "bytes": len(payload)} for name, payload in payloads.items()},
    }
    manifest_text = json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    assert_text_sanitized(manifest_text)
    (output / EXPORT_NAMES["manifest"]).write_text(manifest_text, encoding="utf-8", newline="\n")
    return manifest


def verify_local(target: Path, manifest: dict[str, Any]) -> None:
    for name, expected in manifest["files"].items():
        actual = (target / name).read_bytes()
        if sha256(actual) != expected["sha256"]:
            raise RuntimeError(f"Local sync verification failed: {name}")


def sync_local(staging: Path, target: Path, manifest: dict[str, Any]) -> dict[str, Any]:
    target.mkdir(parents=True, exist_ok=True)
    for name in (*manifest["files"], EXPORT_NAMES["manifest"]):
        shutil.copy2(staging / name, target / name)
    verify_local(target, manifest)
    return {"backend": "directory", "target": str(target.resolve()), "verified": True, "links": {}}


def rclone_executable() -> str:
    executable = shutil.which("rclone")
    if executable:
        return executable
    winget = Path.home() / "AppData/Local/Microsoft/WinGet/Packages"
    matches = sorted(winget.glob("Rclone.Rclone_*/rclone-*-windows-amd64/rclone.exe"), reverse=True)
    if matches:
        return str(matches[0])
    raise RuntimeError("rclone is not installed")


def rclone(*arguments: str, capture: bool = True) -> str:
    executable = rclone_executable()
    result = subprocess.run(
        [executable, *arguments],
        check=True,
        text=True,
        encoding="utf-8",
        capture_output=capture,
    )
    return result.stdout.strip()


def sync_rclone(
    staging: Path, remote: str, manifest: dict[str, Any], create_links: bool
) -> dict[str, Any]:
    for name in (*manifest["files"], EXPORT_NAMES["manifest"]):
        rclone("copyto", str(staging / name), f"{remote}/{name}")
    for name, expected in manifest["files"].items():
        remote_bytes = subprocess.run(
            [rclone_executable(), "cat", f"{remote}/{name}"],
            check=True,
            capture_output=True,
        ).stdout
        if sha256(remote_bytes) != expected["sha256"]:
            raise RuntimeError(f"Google Drive sync verification failed: {name}")
    links: dict[str, str] = {}
    if create_links:
        links["folder"] = rclone("link", remote)
        for key in ("markdown", "json"):
            name = EXPORT_NAMES[key]
            links[key] = rclone("link", f"{remote}/{name}")
    return {"backend": "rclone", "target": remote, "verified": True, "links": links}


def main() -> None:
    parser = argparse.ArgumentParser(description="Publish the sanitized AI status report without an AI API")
    target = parser.add_mutually_exclusive_group()
    target.add_argument("--target-dir", type=Path)
    target.add_argument("--rclone-remote", help="For example: gdrive:AI_Development_Status")
    target.add_argument("--detect-drive", action="store_true")
    parser.add_argument("--create-links", action="store_true", help="Create public Drive links after upload")
    parser.add_argument("--result", type=Path, default=Path("sync_result.json"))
    args = parser.parse_args()

    if args.detect_drive:
        print(json.dumps({"drive_sync_directories": detect_drive_desktop()}, ensure_ascii=False, indent=2))
        return
    if not args.target_dir and not args.rclone_remote:
        parser.error("one of --target-dir, --rclone-remote, or --detect-drive is required")

    with tempfile.TemporaryDirectory() as directory:
        staging = Path(directory)
        manifest = prepare_export(staging)
        if args.target_dir:
            result = sync_local(staging, args.target_dir, manifest)
        else:
            result = sync_rclone(staging, args.rclone_remote.rstrip("/"), manifest, args.create_links)
    result.update(
        {
            "report_updated_at": manifest["report_updated_at"],
            "exported_at": manifest["exported_at"],
            "files": list(manifest["files"]),
            "semantic_match": True,
            "sanitized": True,
        }
    )
    args.result.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
