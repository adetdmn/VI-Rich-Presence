# GTA VI Vodka Rich Presence v1.0

Windows companion app for VODKA. It watches the running vodka.exe game runtime and publishes Discord Rich Presence with the character activity, wanted stars, and pursuit time.

## Presence

- Discord application name: Grand Theft Auto VI
- Presence detail: `En juego` or `Juego en pausa`, based on a state value read from Game Master
- Presence state: six filled/empty wanted-star symbols
- Discord's native elapsed timer uses the VODKA game-process start time and stays stable across presence updates
- The wanted row shows an approximate pursuit duration beside the stars (`~1 min`, `~2 min`); it resets when wanted returns to zero and continues through the police search phase
- Vodka's live `launcher.log` supplies the rendered FPS; the active `frame_generation` value in the game's `settings.ini` supplies the FG multiplier, so the preview and Discord show a calculated output estimate such as `30 FPS (90 FG)`
- Large Discord artwork from a public image URL or a Developer Portal asset
- The `Download on GitHub` button opens the latest release page

Discord's activity card provides two customizable text rows below the application name (`details` and `state`); the Discord elapsed timestamp is separate. Therefore the Discord card can show character activity and stars, with pursuit duration supplied by Discord, but it cannot show version/FPS as a third custom row at the same time. The local preview shows the requested expanded layout.

The Active indicator turns green when both Vodka and Discord are available. The CMD-style panel reports detection and connection events. Terminate clears this app's Discord presence and closes this companion app; it does not stop Vodka or GTA VI.

## Discord name and artwork

The supplied Discord Application ID is already in config.example.json. Set the application's displayed name to Grand Theft Auto VI in the Developer Portal once.

The GTA VI logo is embedded in the EXE for the app window. Discord Rich Presence uses the current application's public Discord CDN icon first, then the configured image URL, the supplied Google Drive image, the previous Discord CDN image, and the public `gta6_app_icon.png` in this GitHub repository. The `Download on GitHub` button is part of the Discord activity. The EXE and app window use the PowerSquad icon.

## Local Vodka paths

config.example.json points to:

- Vodka folder: leave `vodka_directory` empty for automatic process detection
- Launcher log: leave `launcher_log` empty to use the current user's AppData log path

The detector watches vodka.exe, not vodka-launcher.exe. The launcher is the configurator; its Play action starts the runtime. It reads the product version from the adjacent vodka-launcher.exe and falls back to the top version heading in CHANGELOG.md. These values are read from the installed folder every poll, so a Vodka release update is picked up automatically without changing this app. The console profile comes from the latest Play block's console line in launcher.log. The game's build Series X 1.0.2.1 line is not used as Vodka's version.

## Run

For the easiest first run from source, install Python 3.10 or newer and double-click RUN.bat. It creates a local .venv, installs the dependencies once, and starts the window. The app creates its editable settings at `%LOCALAPPDATA%\Scripts.d1m0nr\GTA-VI-Rich-Presence\config.json` on first launch, outside the app folder, so the settings survive EXE updates.

## Build a portable EXE

Double-click BUILD-EXE.bat. It installs PyInstaller into the local .venv if needed and builds one portable EXE:

    dist\GTA-VI-Vodka-Rich-Presence.exe

The assets and default configuration are embedded in the EXE. The first launch creates the user's configuration in `%LOCALAPPDATA%\Scripts.d1m0nr\GTA-VI-Rich-Presence\config.json`. Existing configuration from the earlier `dist\GTA-VI-Vodka-Rich-Presence\config.example.json` location is migrated on first launch. Rebuilding replaces only the EXE; the AppData configuration remains in place.

The build is a single-file app and does not need sidecar assets. Keep the EXE intact when moving or sharing it.

## Limits

The app reads wanted level, points, and pause state from the game image hosted inside Vodka using external read-only process memory access. It does not inject the trainer or write to game memory. The pause state uses RVA `0x74F7468`: value `2` was observed in the pause menu and value `0` during gameplay; the map screen has not yet been checked separately. The pursuit timer starts when this app observes wanted level rise above zero; if the app starts after a pursuit is already active, its timer begins at first detection. FPS comes from recent Vodka log entries for the current process session; the FG output is calculated from that FPS and the configured multiplier, so it is an estimate rather than an independent measurement of displayed frames. Character movement/vehicle state still need a reliable data source before they can be reported as live values.
