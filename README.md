# Vodka Rich Presence v1.4.13

Windows companion app that monitors a running VODKA game session and shows selected game information as Discord Rich Presence. The interface supports English and Spanish (Spain); English is selected by default.

## English

### What the program does

- Detects the running VODKA game process and reads the installed VODKA version.
- Shows whether the game is playing or paused, the wanted level as six stars, and an approximate wanted timer.
- Shows the current bank balance in the local preview and as compact K/M notation in Discord (for example, `$295k`). It reads Game Master memory directly and does not require the internal trainer.
- Provides **Calibrate bank** to enter the exact HUD balance and search the active character's components, known bank pool, and then writable Game Master memory. Calibration reads process memory only and accepts values within ±$1,000. Component pointers persist in AppData; a raw memory address is kept for the current game session.
- Provides **Advanced** to inspect matching balance candidates and select the component/index/field or session memory address manually.
- Adds a **Money** toggle to show or hide the bank amount in Discord without hiding it from the local preview. The advanced candidate window can refresh scans after the balance changes and marks candidate values that changed between scans.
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
- Incluye **Calibrar saldo** para introducir el saldo exacto del HUD y buscar en los componentes activos, el pool bancario conocido y, como último recurso, la memoria escribible de Game Master. La calibración solo lee la memoria del proceso y acepta valores dentro de ±1.000 $. Los punteros a componentes se guardan en AppData; una dirección directa de memoria solo se conserva durante esa sesión del juego.
- Incluye **Avanzado** para revisar los candidatos coincidentes y elegir manualmente el componente/índice/campo o la dirección de memoria de la sesión.
- Añade un botón **Dinero** para mostrar u ocultar el saldo en Discord sin quitarlo de la vista previa local. La ventana avanzada permite actualizar la búsqueda tras cambiar el saldo y marca los candidatos cuyo valor cambió entre búsquedas.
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

## Patch notes — v1.4.13

### English

- Reworked the advanced bank selector into a persistent window with an editable HUD amount and a **Refresh scan** button.
- Keeps the prior scan for comparison and shows old → new values when a candidate changes after a bank transaction.
- Added a saved **Money: ON/OFF** control to include or remove the bank balance from Discord activity; the local preview remains visible.
- Logs the Discord money toggle and sends a fresh presence update whenever it changes.

### Español (España)

- Cambiada la selección avanzada por una ventana fija con el importe editable del HUD y un botón **Actualizar búsqueda**.
- Conserva la búsqueda anterior y muestra valor anterior → nuevo cuando un candidato cambia después de una operación bancaria.
- Añadido el control persistente **Dinero: SÍ/NO** para incluir o quitar el saldo de la actividad de Discord; la vista previa local sigue mostrándolo.
- Envía una actualización nueva de Rich Presence cada vez que cambia el botón del saldo.

---

## Patch notes — v1.4.12

### English

- Added an **Advanced** bank calibration button that lists matching pointers with their component/address, value, and difference from the entered HUD balance.
- Lets the user choose a candidate; the app rereads it before saving so a stale value cannot be selected accidentally.
- Keeps the automatic **Calibrate bank** flow and rejects implausible jumps from stale memory addresses.
- Includes the protagonist and compact amount in the local log for each Discord activity update.

### Español (España)

- Añadido el botón **Avanzado** para listar punteros coincidentes con su componente/dirección, valor y diferencia respecto al saldo introducido.
- Permite elegir un candidato y vuelve a leerlo antes de guardarlo para evitar seleccionar un valor que haya quedado obsoleto.
- Mantiene la calibración automática de **Calibrar saldo** y descarta saltos desproporcionados de direcciones obsoletas.
- El registro local incluye el protagonista y el saldo abreviado enviado en cada actualización de Discord.

---

## Patch notes — v1.4.11

### English

- Rejects stable bank-pointer readings that jump implausibly far from the last verified balance, preventing stale heap addresses from publishing unrelated values.
- Logs the protagonist and compact bank amount included in each Discord presence update, making it easier to confirm the published payload.
- Keeps the last verified balance when a candidate is rejected; recalibrate after a legitimate balance change beyond the safety threshold.

### Español (España)

- Descarta lecturas estables que salten demasiado respecto al último saldo verificado, para evitar que una dirección de heap obsoleta publique valores ajenos.
- El registro de cada actualización de Discord ahora incluye el protagonista y el saldo abreviado enviado.
- Conserva el último saldo verificado si descarta una lectura; calibra de nuevo si el saldo cambia legítimamente por encima del límite de seguridad.

---

## Patch notes — v1.4.10

### English

- Added a final read-only scan of writable Game Master memory when the entered bank amount is absent from the known component pools.
- Reports the selected memory address. Direct addresses are kept only for the current game session because heap addresses can change after restarting the game.
- Keeps the strict ±$1,000 calibration tolerance and leaves the existing pointer untouched if no candidate is found.

### Español (España)

- Añadida una búsqueda final de solo lectura en la memoria escribible de Game Master si el saldo introducido no aparece en los pools de componentes conocidos.
- Muestra la dirección seleccionada. Las direcciones directas solo se usan durante la sesión actual, ya que las direcciones del heap pueden cambiar al reiniciar el juego.
- Mantiene el margen estricto de ±1.000 $ y conserva el puntero existente si no encuentra coincidencias.

---

## Patch notes — v1.4.9

### English

- Expanded manual bank calibration beyond one component field: it scans aligned 32-bit fields in the active character's component instances and active entries in the known bank pool.
- Keeps the strict ±$1,000 match limit, reports the selected component/index/field offset, and leaves the saved pointer unchanged if no candidate matches.
- Stores the full pointer description in a versioned AppData cache so the selected field can be read after restarting the app.

### Español (España)

- Amplía la calibración manual del saldo: busca en campos de 32 bits alineados de los componentes activos del personaje y en entradas activas del pool bancario conocido.
- Mantiene el límite estricto de ±1.000 $, informa del componente/índice/campo seleccionado y conserva el puntero guardado si no encuentra coincidencias.
- Guarda la descripción completa del puntero en una caché versionada de AppData para poder leer el campo tras reiniciar la aplicación.

---

## Patch notes — v1.4.8

### English

- Bank calibration now scans the component 26 pool through the highest live index and accepts only an exact match or a value within ±$1,000 of the amount entered.
- If no close match exists, calibration leaves the current pointer and balance untouched instead of selecting a value tens of thousands away.
- Keeps the wider ±$100,000 tolerance for normal bank updates and mission payouts; that range is no longer used to calibrate a pointer.
- Invalidates older bank-cache formats so a loose v1.4.7 calibration cannot be reused.

### Español (España)

- La calibración busca en el pool del componente 26 hasta el índice activo más alto y solo acepta una coincidencia exacta o dentro de ±1.000 $ del valor introducido.
- Si no encuentra una coincidencia cercana, conserva el puntero y el saldo actuales en vez de seleccionar un valor que difiera en decenas de miles.
- Mantiene la tolerancia más amplia de ±100.000 $ para las actualizaciones normales del saldo y pagos de misiones; ese rango ya no se usa para calibrar el puntero.
- Invalida los formatos de caché anteriores para no reutilizar una calibración demasiado amplia de la v1.4.7.

## Patch notes — v1.4.7

### English

- Added a bank calibration button. Enter the exact bank balance displayed on the HUD; the app scans active bank component entries within ±$100,000 and selects the closest match.
- The selected component index is saved in AppData and used as the preferred bank pointer.
- Prefers the previously verified bank entry over the active character's unrelated component value. Invalid/zero reads retain the last verified balance.
- Discards old v1.4.6 cache files that do not record a verified component index.

### Español (España)

- Añadido un botón para calibrar el saldo. Introduce el valor exacto del HUD; el programa busca entradas bancarias activas dentro de ±100.000 $ y selecciona la coincidencia más cercana.
- El índice seleccionado se guarda en AppData y se usa como puntero bancario preferido.
- Prioriza la entrada bancaria ya verificada frente a valores de otro componente del personaje. Las lecturas no válidas o a cero conservan el último saldo verificado.
- Ignora las cachés antiguas de v1.4.6 que no guardan un índice de componente verificado.

## Patch notes — v1.4.6

### English

- Resolves the bank component index from the active player entity instead of assuming a fixed pool entry.
- Tries the previously verified fallback pointer when the current candidate reads zero or is unavailable; retains the last valid balance rather than reporting a false `$0`.
- Accepts changes within ±$100,000 immediately. Larger changes are accepted after the active pointer reports the same new value on consecutive reads, allowing mission payouts without trusting a transient bad pointer.
- Saves the last valid bank balance in the existing AppData folder so an app restart can retain it while the game data settles.

### Español (España)

- Resuelve el índice del componente bancario desde la entidad activa del jugador, sin asumir una posición fija en el pool.
- Prueba el puntero alternativo verificado si el candidato actual devuelve cero o no está disponible; conserva el último saldo válido en vez de mostrar un `$0` falso.
- Acepta directamente cambios dentro de ±100.000 $. Los cambios mayores se aceptan cuando el puntero activo repite el nuevo saldo en lecturas consecutivas, para admitir pagos de misiones sin confiar en una lectura transitoria incorrecta.
- Guarda el último saldo válido en la carpeta AppData existente para conservarlo al reiniciar la aplicación mientras se estabilizan los datos del juego.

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
