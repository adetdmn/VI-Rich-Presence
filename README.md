# Vodka Rich Presence v1.4.5

Windows companion app that monitors a running VODKA game session and shows selected game information as Discord Rich Presence. The interface supports English and Spanish (Spain); English is selected by default.

## English

### What the program does

- Detects the running VODKA game process and reads the installed VODKA version.
- Shows whether the game is playing or paused, the wanted level as six stars, and an approximate wanted timer.
- Shows the current bank balance in the local preview and as compact K/M notation in Discord (for example, `$295k`). It reads Game Master memory directly and does not require the internal trainer.
- Reads frame rate from VODKA's launcher log and estimates generated FPS using the configured frame generation multiplier.
- Identifies and shows the controlled protagonist. Companion proximity guesses are disabled because Game Master exposes no reliable follower flag in the data currently verified.
- Publishes the game status and FPS on the first Discord line, then the active protagonist, compact bank balance, and wanted stars on the second. The pursuit timer stays in the local preview; the session timer, artwork, and GitHub release button are separate.
- Migrates the saved Discord application ID from the previous app to the current one, so Discord can use the configured application icon in the voice-channel member list.
- Provides a local preview, connection status, retry control, and script log.
- Uses read-only process memory access for wanted level, pause state, controlled protagonist, and bank balance. It does not inject into the game or write to game memory.

Discord's activity card provides two custom text rows (`details` and `state`). Its elapsed timer and image tooltip are separate. The local preview can therefore show more information than the Discord card. Wanted time begins when the monitor first detects stars; if the monitor starts during an existing pursuit, timing begins at detection. Generated FPS is an estimate based on VODKA's FPS reading and the game's frame generation setting.

### Run the prebuilt app

1. Install and start the Discord desktop app.
2. Download `Rich-Presence.exe` from the release's `Ejecutable` folder or archive.
3. Double-click the EXE. Start the game through VODKA; the monitor will detect the game process automatically.
4. Choose **English** or **Español (España)** from the selector. The choice is saved for the next launch.

The EXE is self-contained. Settings are stored at `%LOCALAPPDATA%\Scripts.d1m0nr\GTA-VI-Rich-Presence\config.json` and remain in place when the EXE is updated. `Retry` reconnects Discord and refreshes the activity. `Terminate` clears this app's Discord activity and closes the companion app without stopping VODKA or the game.

### Run and build from source

Requirements: Windows 10/11 and Python 3.10 or newer. Discord desktop must be running for Rich Presence.

1. Download and extract the `CodigoSource` folder.
2. Double-click `RUN.bat`. It creates a local `.venv`, installs the packages from `requirements.txt`, and starts the app.
3. To build a single-file EXE, double-click `BUILD-EXE.bat`. PyInstaller writes `dist\Rich-Presence.exe`.

The source build and the portable EXE use the same AppData settings location. The default Discord application ID and artwork URL are in `config.example.json`; do not put private credentials in a public source release.

## Español (España)

### Qué hace el programa

- Detecta el proceso del juego iniciado por VODKA y lee la versión instalada de VODKA.
- Muestra si el juego está activo o en pausa, el nivel de búsqueda con seis estrellas y un temporizador aproximado.
- Muestra el saldo bancario en la vista previa local y abreviado con K/M en Discord (por ejemplo, `$295k`). Lo lee de Game Master y no requiere que el trainer interno esté inyectado.
- Lee los FPS del registro del launcher de VODKA y estima los FPS generados con el multiplicador de generación de frames configurado.
- Identifica y muestra al protagonista controlado. Se desactiva la estimación por proximidad porque los datos verificados de Game Master no exponen un indicador fiable de seguimiento.
- Publica el estado del juego y los FPS en la primera línea de Discord; en la segunda, el protagonista activo, el saldo abreviado y las estrellas. El temporizador de persecución queda en la vista previa local; el tiempo de sesión, la imagen y el botón de GitHub son campos independientes.
- Migra el ID de aplicación de Discord guardado anteriormente al actual para que Discord use el icono configurado junto al usuario en la lista del canal de voz.
- Incluye una vista previa, estado de conexión, botón de reintento y registro del script.
- Lee el nivel de búsqueda, la pausa, el protagonista controlado y el saldo bancario mediante acceso de solo lectura a la memoria del proceso. No inyecta código ni escribe en la memoria del juego.

La tarjeta de actividad de Discord ofrece dos líneas de texto personalizadas (`details` y `state`). El contador de sesión y el texto emergente de la imagen son campos separados. Por eso la vista previa local puede mostrar más datos que Discord. El tiempo de búsqueda empieza cuando el monitor detecta estrellas; si abres el monitor con una persecución ya iniciada, el contador empieza al detectarla. Los FPS generados son una estimación basada en los FPS que informa VODKA y en el ajuste de generación de frames del juego.

### Ejecutar la aplicación ya compilada

1. Instala y abre la aplicación de escritorio de Discord.
2. Descarga `Rich-Presence.exe` de la carpeta o el archivo `Ejecutable` de la release.
3. Abre el EXE con doble clic. Inicia el juego desde VODKA; el monitor detectará automáticamente el proceso del juego.
4. Elige **English** o **Español (España)** en el selector. La selección se guarda para la próxima vez.

El EXE incluye sus dependencias. La configuración se guarda en `%LOCALAPPDATA%\Scripts.d1m0nr\GTA-VI-Rich-Presence\config.json` y se conserva al actualizar el EXE. `Reintentar` vuelve a conectar Discord y actualiza la actividad. `Terminar` retira la actividad de Discord y cierra este programa, pero deja VODKA y el juego abiertos.

### Ejecutar y compilar desde el código fuente

Requisitos: Windows 10/11 y Python 3.10 o posterior. Discord de escritorio debe estar abierto para publicar Rich Presence.

1. Descarga y extrae la carpeta `CodigoSource`.
2. Haz doble clic en `RUN.bat`. Crea un entorno local `.venv`, instala los paquetes de `requirements.txt` e inicia el programa.
3. Para compilar un EXE de un solo archivo, haz doble clic en `BUILD-EXE.bat`. PyInstaller genera `dist\Rich-Presence.exe`.

La compilación desde el código fuente y el EXE portable usan la misma carpeta de configuración en AppData. El identificador de Discord y la URL de imagen por defecto están en `config.example.json`; no incluyas credenciales privadas en una release pública.

## Patch notes — v1.4.5

### English

- Disabled companion guesses based on proximity. The activity now shows only the protagonist currently controlled, avoiding false “Jason & Lucía” readings.
- Kept the corrected live bank balance reader.
- Pause reporting is unchanged. The current Game Master flag is shared by the pause screen and slow-time menus (weapons, map, radio, character and camera); those states continue to appear as **Game paused**.

### Español (España)

- Desactivada la estimación del acompañante por proximidad. La actividad muestra solo al protagonista controlado y evita indicar «Jason & Lucía» por error.
- Se conserva la lectura corregida del saldo bancario en vivo.
- La detección de pausa no cambia. Game Master usa el mismo indicador para la pantalla de pausa y los menús que ralentizan el tiempo (armas, mapa, radio, personaje y cámara); seguirán apareciendo como **Juego en pausa**.

## Credits

Developed with ChatGPT Codex.
