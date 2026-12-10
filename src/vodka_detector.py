from __future__ import annotations

import ctypes
import re
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path

import psutil


CHANGELOG_VERSION_RE = re.compile(r"(?m)^##\s+v?(\d+\.\d+\.\d+(?:[-+][\w.-]+)?)")
CONSOLE_RE = re.compile(r"^\[stdout\]\s+console\s+(.+?)\s*$", re.IGNORECASE)


@dataclass(frozen=True)
class VodkaSession:
    pid: int
    root: Path
    version: str
    started_at: float
    console_profile: str = ""


class VodkaDetector:
    def __init__(self, configured_root: str = "", launcher_log: str = "") -> None:
        self.configured_root = Path(configured_root).expanduser() if configured_root else None
        self.launcher_log = Path(launcher_log).expanduser() if launcher_log else None
        self._profile_log_mtime: int | None = None
        self._profile_log_value = ""

    def detect(self) -> VodkaSession | None:
        for proc in psutil.process_iter(["pid", "name", "exe", "create_time", "cmdline"]):
            try:
                if (proc.info.get("name") or "").casefold() != "vodka.exe":
                    continue
                exe = proc.info.get("exe")
                if not exe:
                    continue
                root = Path(exe).parent
                if self.configured_root and root.resolve() != self.configured_root.resolve():
                    continue

                cmdline = [str(arg).casefold() for arg in (proc.info.get("cmdline") or [])]
                console_profile = self._read_console_profile(root)
                if not console_profile:
                    if any("series-s" in arg for arg in cmdline):
                        console_profile = "Xbox Series S"
                    elif any("series-x" in arg for arg in cmdline):
                        console_profile = "Xbox Series X"

                is_game_run = any(arg == "run" for arg in cmdline[1:])
                if not is_game_run and not console_profile:
                    continue

                return VodkaSession(
                    pid=int(proc.info["pid"]),
                    root=root,
                    version=self._read_version(root) or "desconocida",
                    started_at=float(proc.info.get("create_time") or 0),
                    console_profile=console_profile,
                )
            except (psutil.AccessDenied, psutil.NoSuchProcess, OSError, ValueError):
                continue
        return None

    @staticmethod
    def _read_version(root: Path) -> str | None:
        version = VodkaDetector._read_product_version(root / "vodka-launcher.exe")
        if version:
            return version

        changelog = root / "CHANGELOG.md"
        try:
            match = CHANGELOG_VERSION_RE.search(changelog.read_text(encoding="utf-8", errors="replace"))
            if match:
                return match.group(1)
        except OSError:
            pass
        return None

    @staticmethod
    def _read_product_version(binary: Path) -> str | None:
        if not binary.is_file() or not hasattr(ctypes, "WinDLL"):
            return None
        try:
            version_api = ctypes.WinDLL("version", use_last_error=True)
            get_size = version_api.GetFileVersionInfoSizeW
            get_size.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(wintypes.DWORD)]
            get_size.restype = wintypes.DWORD
            get_info = version_api.GetFileVersionInfoW
            get_info.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p]
            get_info.restype = wintypes.BOOL
            query = version_api.VerQueryValueW
            query.argtypes = [
                ctypes.c_void_p,
                wintypes.LPCWSTR,
                ctypes.POINTER(ctypes.c_void_p),
                ctypes.POINTER(wintypes.UINT),
            ]
            query.restype = wintypes.BOOL

            ignored = wintypes.DWORD(0)
            size = get_size(str(binary), ctypes.byref(ignored))
            if not size:
                return None
            buffer = ctypes.create_string_buffer(size)
            if not get_info(str(binary), 0, size, buffer):
                return None

            value_pointer = ctypes.c_void_p()
            value_length = wintypes.UINT()
            if not query(buffer, "\\", ctypes.byref(value_pointer), ctypes.byref(value_length)):
                return None
            values = ctypes.cast(value_pointer, ctypes.POINTER(wintypes.DWORD))
            product_ms, product_ls = int(values[4]), int(values[5])
            parts = [product_ms >> 16, product_ms & 0xFFFF, product_ls >> 16, product_ls & 0xFFFF]
            while len(parts) > 3 and parts[-1] == 0:
                parts.pop()
            return ".".join(str(part) for part in parts)
        except (AttributeError, OSError, TypeError, ValueError):
            return None

    def _read_console_profile(self, root: Path) -> str:
        log_path = self.launcher_log or (
            Path.home() / "AppData" / "Roaming" / "app.skuza.vodka" / "logs" / "launcher.log"
        )
        try:
            stat = log_path.stat()
            if self._profile_log_mtime == stat.st_mtime_ns:
                return self._profile_log_value
            lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            return ""

        self._profile_log_mtime = stat.st_mtime_ns
        self._profile_log_value = ""
        action_index = -1
        action = ""
        for index, line in enumerate(lines):
            if line.startswith("[launcher]"):
                action_index, action = index, line

        if action_index < 0 or "play" not in action.casefold():
            return ""
        if str(root / "vodka.exe").casefold() not in action.casefold():
            return ""

        for line in lines[action_index + 1:]:
            if line.startswith("[launcher]"):
                break
            match = CONSOLE_RE.match(line)
            if match:
                self._profile_log_value = match.group(1).strip()
                break
        return self._profile_log_value
