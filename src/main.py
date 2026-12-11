from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from discord_presence import DiscordPresenceClient
from i18n import DEFAULT_LANGUAGE, normalize_language
from vodka_detector import VodkaDetector
from window import MainWindow, PresenceWorker


APP_NAME = "GTA-VI-Rich-Presence"
IS_FROZEN = getattr(sys, "frozen", False)
APP_DIR = Path(sys.executable).resolve().parent if IS_FROZEN else Path(__file__).resolve().parents[1]
RESOURCE_DIR = (
    Path(getattr(sys, "_MEIPASS", APP_DIR)).resolve()
    if IS_FROZEN
    else APP_DIR
)
LOCAL_APPDATA = Path(
    os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData" / "Local"))
)
USER_DATA_DIR = LOCAL_APPDATA / "Scripts.d1m0nr" / APP_NAME
CONFIG_PATH = USER_DATA_DIR / "config.json"
DEFAULT_CONFIG_PATH = RESOURCE_DIR / "config.example.json"
PREVIOUS_CLIENT_IDS = {"1580384513274683454"}


def _read_json(path: Path) -> dict:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"La configuración debe ser un objeto JSON: {path}")
    return value


def _write_config(config: dict) -> None:
    USER_DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary_path = CONFIG_PATH.with_suffix(".json.tmp")
    temporary_path.write_text(
        json.dumps(config, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary_path.replace(CONFIG_PATH)


def load_config() -> dict:
    try:
        defaults = _read_json(DEFAULT_CONFIG_PATH)
        legacy_paths = (
            APP_DIR / "GTA-VI-Vodka-Rich-Presence" / "config.example.json",
            APP_DIR / "dist" / "GTA-VI-Vodka-Rich-Presence" / "config.example.json",
            APP_DIR.parent / "dist" / "GTA-VI-Vodka-Rich-Presence" / "config.example.json",
            APP_DIR / "config.example.json",
            APP_DIR.parent / "config.example.json",
        )
        migrating_legacy_config = False
        if CONFIG_PATH.is_file():
            user_config = _read_json(CONFIG_PATH)
        else:
            user_config = {}
            for legacy_path in legacy_paths:
                if legacy_path.is_file() and legacy_path.resolve() != DEFAULT_CONFIG_PATH.resolve():
                    user_config = _read_json(legacy_path)
                    migrating_legacy_config = True
                    break
            if not user_config:
                user_config = defaults.copy()

        config = {**defaults, **user_config}
        config["language"] = normalize_language(config.get("language", DEFAULT_LANGUAGE))
        if migrating_legacy_config:
            config["client_id"] = defaults.get("client_id", config.get("client_id", ""))
            config["github_releases_url"] = defaults.get(
                "github_releases_url", config.get("github_releases_url", "")
            )
        elif str(config.get("client_id", "")).strip() in PREVIOUS_CLIENT_IDS:
            # Move saved installs to the Discord application whose icon is
            # configured in Developer Portal; retain all other user settings.
            config["client_id"] = defaults.get("client_id", config.get("client_id", ""))
        if not CONFIG_PATH.is_file() or config != user_config:
            _write_config(config)
        return config
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise RuntimeError(f"No se pudo leer la configuración: {exc}") from exc


def main() -> int:
    try:
        config = load_config()
    except RuntimeError as exc:
        print(exc, file=sys.stderr)
        return 1

    app = QApplication(sys.argv)
    app.setApplicationName("GTA VI Vodka Rich Presence")
    app.setQuitOnLastWindowClosed(False)

    app_icon = QIcon(str(RESOURCE_DIR / "assets" / "powersquad.ico"))
    app.setWindowIcon(app_icon)
    window = MainWindow(
        RESOURCE_DIR / "assets" / "powersquad-logo.png", config, _write_config
    )
    window.setWindowIcon(app_icon)
    detector = VodkaDetector(
        configured_root=config.get("vodka_directory", ""),
        launcher_log=config.get("launcher_log", ""),
    )
    presence = DiscordPresenceClient(config.get("client_id", ""))
    worker = PresenceWorker(
        detector=detector,
        presence=presence,
        config=config,
        poll_seconds=config.get("poll_interval_seconds", 3),
    )
    window.attach_worker(worker)

    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
