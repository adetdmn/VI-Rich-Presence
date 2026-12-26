<img width="278" height="164" alt="image" src="https://github.com/user-attachments/assets/c0442f62-4e0f-4440-b2ab-611d6f4c171d" /> <img width="284" height="172" alt="image" src="https://github.com/user-attachments/assets/cf855abc-e667-4f95-b0bb-2138de314184" />



# Rich Presence v1.5.2

Windows companion app that monitors a game launched through Larp More Better and publishes selected game information as Discord Rich Presence. The interface supports English and Spanish (Spain); English is selected by default.

## English

### What the program does

- Detects the active `larp.exe` or `larp-znver5.exe` game process and reads the installed Larp More Better version from its `bin/version.json` file.
- Shows whether the game is playing or paused, the wanted level as six stars, and an approximate wanted timer.
- Shows the current bank balance in the local preview and as compact K/M notation in Discord (for example, `$295k`). It reads Game Master memory directly and does not require the internal trainer.
- Provides **Calibrate bank** to enter the exact HUD balance and search the active character's components, known bank pool, and then writable Game Master memory. Calibration reads process memory only and accepts values within ±$1,000. Component pointers persist in AppData; a raw memory address is kept for the current game session.
- Provides **Advanced** to inspect matching balance candidates and select the component/index/field or session memory address manually.
- Adds a **Money** toggle to show or hide the bank amount in Discord without hiding it from the local preview. The advanced candidate window can refresh scans after the balance changes and marks candidate values that changed between scans.
- Reads live FPS from Larp More Better's `logs/play.log.err` and estimates generated FPS using the frame generation multiplier in `lmb.toml`.
- Identifies and shows the controlled protagonist. Companion proximity guesses are disabled because Game Master exposes no reliable follower flag in the data currently verified.
- Publishes the game status and FPS on the first Discord line, then the active protagonist, compact bank balance, and wanted stars on the second. The pursuit timer stays in the local preview; the session timer, artwork, and GitHub release button are separate.
- Provides a local preview, connection status, retry control, and script log.
- Uses read-only process memory access for wanted level, pause state, controlled protagonist, and bank balance. It does not inject into the game or write to game memory.

Discord's activity card provides two custom text rows (`details` and `state`). Its elapsed timer and image tooltip are separate. The local preview can therefore show more information than the Discord card. Wanted time begins when the monitor first detects stars; if the monitor starts during an existing pursuit, timing begins at detection. Generated FPS is an estimate based on Larp's reported FPS and configured frame generation multiplier.

### Run the prebuilt app

1. Install and start the Discord desktop app.
2. Download `Rich-Presence.exe` from the release's `Ejecutable` folder or archive.
3. Double-click the EXE. Start the game through `larp-launcher.exe`; the monitor detects the live Larp game process automatically.
4. Choose **English** or **Español (España)** from the selector. The choice is saved for the next launch.

The EXE is self-contained. Settings are stored under `%LOCALAPPDATA%\Scripts.d1m0nr` and remain in place when the EXE is updated. `Retry` reconnects Discord and refreshes the activity. `Terminate` clears this app's Discord activity and closes the companion app without stopping Larp More Better or the game.

### Run and build from source

Requirements: Windows 10/11 and Python 3.10 or newer. Discord desktop must be running for Rich Presence.

1. Download and extract the `CodigoSource` folder.
2. Double-click `RUN.bat`. It creates a local `.venv`, installs the packages from `requirements.txt`, and starts the app.
3. To build a single-file EXE, double-click `BUILD-EXE.bat`. PyInstaller writes `dist\Rich-Presence.exe`.

The source build and the portable EXE use the same AppData settings location. The default Discord application ID and artwork URL are in `config.example.json`; do not put private credentials in a public source release.

## Español (España)

### Qué hace el programa

- Detecta el proceso activo `larp.exe` o `larp-znver5.exe` y lee la versión instalada de Larp More Better desde `bin/version.json`.
- Muestra si el juego está activo o en pausa, el nivel de búsqueda con seis estrellas y un temporizador aproximado.
- Muestra el saldo bancario en la vista previa local y abreviado con K/M en Discord (por ejemplo, `$295k`). Lo lee de Game Master y no requiere que el trainer interno esté inyectado.
- Incluye **Calibrar saldo** para introducir el saldo exacto del HUD y buscar en los componentes activos, el pool bancario conocido y, como último recurso, la memoria escribible de Game Master. La calibración solo lee la memoria del proceso y acepta valores dentro de ±1.000 $. Los punteros a componentes se guardan en AppData; una dirección directa de memoria solo se conserva durante esa sesión del juego.
- Incluye **Avanzado** para revisar los candidatos coincidentes y elegir manualmente el componente/índice/campo o la dirección de memoria de la sesión.
- Añade un botón **Dinero** para mostrar u ocultar el saldo en Discord sin quitarlo de la vista previa local. La ventana avanzada permite actualizar la búsqueda tras cambiar el saldo y marca los candidatos cuyo valor cambió entre búsquedas.
- Lee los FPS en vivo de `logs/play.log.err` de Larp More Better y estima los FPS generados con el multiplicador configurado en `lmb.toml`.
- Identifica y muestra al protagonista controlado. Se desactiva la estimación por proximidad porque los datos verificados de Game Master no exponen un indicador fiable de seguimiento.
- Publica el estado del juego y los FPS en la primera línea de Discord; en la segunda, el protagonista activo, el saldo abreviado y las estrellas. El temporizador de persecución queda en la vista previa local; el tiempo de sesión, la imagen y el botón de GitHub son campos independientes.
- Incluye una vista previa, estado de conexión, botón de reintento y registro del script.
- Lee el nivel de búsqueda, la pausa, el protagonista controlado y el saldo bancario mediante acceso de solo lectura a la memoria del proceso. No inyecta código ni escribe en la memoria del juego.

La tarjeta de actividad de Discord ofrece dos líneas de texto personalizadas (`details` y `state`). El contador de sesión y el texto emergente de la imagen son campos separados. Por eso la vista previa local puede mostrar más datos que Discord. El tiempo de búsqueda empieza cuando el monitor detecta estrellas; si abres el monitor con una persecución ya iniciada, el contador empieza al detectarla. Los FPS generados son una estimación basada en los FPS que informa Larp y el multiplicador de generación de frames configurado.

### Ejecutar la aplicación ya compilada

1. Instala y abre la aplicación de escritorio de Discord.
2. Descarga `Rich-Presence.exe` de la carpeta o el archivo `Ejecutable` de la release.
3. Abre el EXE con doble clic. Inicia el juego desde `larp-launcher.exe`; el monitor detectará automáticamente el proceso activo de Larp.
4. Elige **English** o **Español (España)** en el selector. La selección se guarda para la próxima vez.

El EXE incluye sus dependencias. La configuración se guarda en AppData, dentro de `Scripts.d1m0nr`, y se conserva al actualizar el EXE. `Reintentar` vuelve a conectar Discord y actualiza la actividad. `Terminar` retira la actividad de Discord y cierra este programa, pero deja Larp More Better y el juego abiertos.

### Ejecutar y compilar desde el código fuente

Requisitos: Windows 10/11 y Python 3.10 o posterior. Discord de escritorio debe estar abierto para publicar Rich Presence.

1. Descarga y extrae la carpeta `CodigoSource`.
2. Haz doble clic en `RUN.bat`. Crea un entorno `.venv`, instala los paquetes de `requirements.txt` e inicia la aplicación.
3. Para compilar un EXE único, haz doble clic en `BUILD-EXE.bat`. PyInstaller guarda `dist\Rich-Presence.exe`.

La compilación desde el código y el EXE portable usan la misma carpeta de configuración de AppData. El identificador de aplicación y la URL de imagen de Discord por defecto están en `config.example.json`; no incluyas credenciales privadas en una release pública.

## Credits

Developed with ChatGPT Codex.
