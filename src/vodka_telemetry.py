from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


FPS_LOG_RE = re.compile(
    r"^\[stderr\]\s+(?P<stamp>\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z).*?"
    r"larp_gpu::host:\s+(?P<fps>\d+(?:\.\d+)?)\s+fps,"
)
FRAME_GENERATION_RE = re.compile(r"(?im)^\s*frame_generation\s*=\s*([^#;\s]+)")


@dataclass(frozen=True)
class PerformanceSnapshot:
    fps: float
    fg_fps: float | None
    frame_generation: str

    @staticmethod
    def _format_rate(rate: float) -> str:
        return str(round(rate)) if abs(rate - round(rate)) < 0.05 else f"{rate:.1f}"

    @property
    def display_text(self) -> str:
        if self.fg_fps is not None:
            return (
                f"{self._format_rate(self.fps)} FPS "
                f"({self._format_rate(self.fg_fps)} FG)"
            )
        if self.frame_generation.casefold() == "off":
            return f"{self._format_rate(self.fps)} FPS"
        if self.frame_generation.casefold() == "auto":
            return f"{self._format_rate(self.fps)} FPS (FG Auto)"
        return f"{self._format_rate(self.fps)} FPS (FG —)"


class VodkaTelemetryReader:
    """Reads Vodka's own FPS log and the active game's FG setting, without writing."""

    def __init__(self, launcher_log: str = "") -> None:
        self.launcher_log = (
            Path(launcher_log).expanduser()
            if launcher_log
            else Path.home()
            / "AppData"
            / "Roaming"
            / "app.skuza.vodka"
            / "logs"
            / "launcher.log"
        )

    def read(self, vodka_root: Path, session_started_at: float) -> PerformanceSnapshot | None:
        fps = self._read_recent_fps(session_started_at)
        if fps is None:
            return None

        mode = self._read_frame_generation(vodka_root)
        multiplier_match = re.fullmatch(r"(\d+)x", mode.casefold())
        if multiplier_match:
            multiplier = max(1, int(multiplier_match.group(1)))
            fg_fps = fps * multiplier if multiplier > 1 else None
        else:
            fg_fps = None
        return PerformanceSnapshot(fps=fps, fg_fps=fg_fps, frame_generation=mode)

    def _read_recent_fps(self, session_started_at: float) -> float | None:
        try:
            with self.launcher_log.open("rb") as log:
                log.seek(0, 2)
                end = log.tell()
                log.seek(max(0, end - 262_144))
                text = log.read().decode("utf-8", errors="replace")
        except OSError:
            return None

        session_started = datetime.fromtimestamp(session_started_at, timezone.utc)
        now = datetime.now(timezone.utc)
        for line in reversed(text.splitlines()):
            match = FPS_LOG_RE.search(line)
            if not match:
                continue
            try:
                stamp = datetime.fromisoformat(match.group("stamp").replace("Z", "+00:00"))
                fps = float(match.group("fps"))
            except (ValueError, OverflowError):
                continue
            age_seconds = (now - stamp).total_seconds()
            if stamp >= session_started and 0 <= age_seconds <= 15 and 0 < fps <= 1000:
                return fps
        return None

    def _read_frame_generation(self, vodka_root: Path) -> str:
        data_dir = self._configured_data_dir()
        if data_dir is None:
            data_dir = vodka_root.parent / "data"
        try:
            settings_files = sorted(
                data_dir.glob("*/settings.ini"),
                key=lambda path: path.stat().st_mtime,
                reverse=True,
            )
        except OSError:
            settings_files = []

        for settings_file in settings_files:
            try:
                contents = settings_file.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            match = FRAME_GENERATION_RE.search(contents)
            if match:
                return match.group(1).strip()
        return "unknown"

    def _configured_data_dir(self) -> Path | None:
        launcher_config = self.launcher_log.parent.parent / "launcher-config.json"
        try:
            config = json.loads(launcher_config.read_text(encoding="utf-8"))
            data_dir = config.get("paths", {}).get("dataDir", "")
            if data_dir and Path(data_dir).is_dir():
                return Path(data_dir)
        except (OSError, ValueError, TypeError, AttributeError):
            pass
        return None
