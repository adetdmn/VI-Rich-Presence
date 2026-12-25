from __future__ import annotations

import json
import re
from dataclasses import dataclass
from pathlib import Path

import psutil


VERSION_RE = re.compile(r"(?m)^\s*last_version\s*=\s*[\"']([^\"']+)")
CONSOLE_RE = re.compile(r"(?m)^\s*console\s*=\s*[\"']([^\"']+)")
LARP_PROCESS_NAMES = {"larp.exe", "larp-znver5.exe"}


@dataclass(frozen=True)
class LarpSession:
    pid: int
    root: Path
    version: str
    started_at: float
    console_profile: str = ""


class LarpDetector:
    """Detects the live Larp More Better game runtime, not its setup window."""

    def __init__(self, configured_root: str = "") -> None:
        self.configured_root = Path(configured_root).expanduser() if configured_root else None

    def detect(self) -> LarpSession | None:
        for proc in psutil.process_iter(["pid", "name", "exe", "create_time"]):
            try:
                if (proc.info.get("name") or "").casefold() not in LARP_PROCESS_NAMES:
                    continue
                executable = proc.info.get("exe")
                if not executable:
                    continue
                executable_path = Path(executable)
                if executable_path.parent.name.casefold() != "bin":
                    continue
                root = executable_path.parent.parent
                if self.configured_root and root.resolve() != self.configured_root.resolve():
                    continue
                if not (root / "bin" / "version.json").is_file():
                    continue
                return LarpSession(
                    pid=int(proc.info["pid"]),
                    root=root,
                    version=self._read_version(root) or "unknown",
                    started_at=float(proc.info.get("create_time") or 0),
                    console_profile=self._read_console_profile(root),
                )
            except (psutil.AccessDenied, psutil.NoSuchProcess, OSError, ValueError):
                continue
        return None

    @staticmethod
    def _read_version(root: Path) -> str | None:
        version_file = root / "bin" / "version.json"
        try:
            payload = json.loads(version_file.read_text(encoding="utf-8"))
            version = payload.get("version")
            if isinstance(version, str) and version.strip():
                return version.strip().removeprefix("v")
        except (OSError, ValueError, TypeError, AttributeError):
            pass

        match = VERSION_RE.search(LarpDetector._read_settings(root))
        return match.group(1).strip().removeprefix("v") if match else None

    @staticmethod
    def _read_console_profile(root: Path) -> str:
        match = CONSOLE_RE.search(LarpDetector._read_settings(root))
        if not match:
            return ""
        profile = match.group(1).strip().casefold()
        if profile == "series-s":
            return "Xbox Series S"
        if profile == "series-x":
            return "Xbox Series X"
        return profile.replace("-", " ").title()

    @staticmethod
    def _read_settings(root: Path) -> str:
        try:
            return (root / "lmb.toml").read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
