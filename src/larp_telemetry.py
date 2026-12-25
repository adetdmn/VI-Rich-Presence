from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


FPS_LOG_RE = re.compile(
    r"^\s*(?P<stamp>\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d(?:\.\d+)?Z).*?"
    r"larp_gpu::host:\s+(?P<fps>\d+(?:\.\d+)?)\s+fps,",
    re.IGNORECASE,
)
FRAME_GENERATION_RE = re.compile(
    r"(?im)^\s*(?:fg_multiplier|frame_generation)\s*=\s*[\"']?([^\"'#;\s]+)"
)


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
            return f"{self._format_rate(self.fps)} FPS ({self._format_rate(self.fg_fps)} FG)"
        if self.frame_generation.casefold() == "off":
            return f"{self._format_rate(self.fps)} FPS"
        if self.frame_generation.casefold() == "auto":
            return f"{self._format_rate(self.fps)} FPS (FG Auto)"
        return f"{self._format_rate(self.fps)} FPS (FG —)"


class LarpTelemetryReader:
    """Reads Larp's runtime FPS log and frame generation setting without writing."""

    def read(self, larp_root: Path, session_started_at: float) -> PerformanceSnapshot | None:
        fps = self._read_recent_fps(larp_root / "logs" / "play.log.err", session_started_at)
        if fps is None:
            return None

        mode = self._read_frame_generation(larp_root)
        multiplier_match = re.fullmatch(r"(\d+)x", mode.casefold())
        if multiplier_match:
            multiplier = max(1, int(multiplier_match.group(1)))
            fg_fps = fps * multiplier if multiplier > 1 else None
        else:
            fg_fps = None
        return PerformanceSnapshot(fps=fps, fg_fps=fg_fps, frame_generation=mode)

    @staticmethod
    def _read_recent_fps(log_path: Path, session_started_at: float) -> float | None:
        try:
            with log_path.open("rb") as log:
                log.seek(0, 2)
                end = log.tell()
                log.seek(max(0, end - 524_288))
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

    @staticmethod
    def _read_frame_generation(larp_root: Path) -> str:
        try:
            settings = (larp_root / "lmb.toml").read_text(encoding="utf-8", errors="replace")
        except OSError:
            return "unknown"
        match = FRAME_GENERATION_RE.search(settings)
        return match.group(1).strip() if match else "unknown"
